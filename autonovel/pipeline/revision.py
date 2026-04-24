"""Revision phase runner."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .common import (
    BASE_DIR,
    BRIEFS_DIR,
    CHAPTERS_DIR,
    EDIT_LOGS_DIR,
    count_words_in_chapters,
    git_add_commit,
    git_reset_hard,
    log_result,
    parse_score,
    require_success,
    run_tool,
    save_state,
    step,
    uv_run,
    banner,
)
from .constants import MAX_REVISION_CYCLES, MIN_REVISION_CYCLES, PLATEAU_DELTA


def parse_panel_consensus(panel_path: Path) -> list[dict]:
    """Find consensus problem chapters from reader panel output."""
    if not panel_path.exists():
        return []
    with open(panel_path) as f:
        data = json.load(f)

    items: list[dict] = []
    for disagreement in data.get("disagreements", []):
        items.append(
            {
                "chapter": disagreement.get("chapter", 0),
                "question": disagreement.get("question", ""),
                "flagged_by": disagreement.get("flagged_by", []),
                "count": len(disagreement.get("flagged_by", [])),
            }
        )

    readers = data.get("readers", {})
    chapter_mentions: dict[tuple[int, str], dict] = {}
    for reader_key, answers in readers.items():
        for question in [
            "momentum_loss",
            "cut_candidate",
            "worst_scene",
            "thinnest_character",
            "missing_scene",
        ]:
            answer = answers.get(question, "")
            if not isinstance(answer, str):
                continue
            for ch_str in re.findall(r"Ch(?:apter)?\s*(\d+)", answer, re.IGNORECASE):
                ch_num = int(ch_str)
                key = (ch_num, question)
                chapter_mentions.setdefault(
                    key,
                    {"chapter": ch_num, "question": question, "flagged_by": [], "count": 0},
                )
                chapter_mentions[key]["flagged_by"].append(reader_key)
                chapter_mentions[key]["count"] += 1

    seen = {(item["chapter"], item["question"]) for item in items}
    for key, item in chapter_mentions.items():
        if key not in seen:
            items.append(item)

    items.sort(key=lambda item: -item["count"])

    unique = []
    seen_chapters = set()
    for item in items:
        if item["chapter"] > 0 and item["chapter"] not in seen_chapters:
            seen_chapters.add(item["chapter"])
            unique.append(item)
    return unique[:5]


def run_revision(state: dict, max_cycles: int = MAX_REVISION_CYCLES) -> dict:
    """Run revision cycles plus the optional deeper review loop."""
    banner("PHASE 3: REVISION", "=")

    BRIEFS_DIR.mkdir(parents=True, exist_ok=True)
    EDIT_LOGS_DIR.mkdir(parents=True, exist_ok=True)

    prev_score = state.get("novel_score", 0.0)
    start_cycle = state.get("revision_cycle", 0) + 1
    max_cycles = min(max_cycles, MAX_REVISION_CYCLES)

    for cycle in range(start_cycle, max_cycles + 1):
        banner(f"Revision Cycle {cycle}/{max_cycles}", "-")

        step("Running adversarial editing on all chapters...")
        require_success(uv_run("adversarial_edit.py all", timeout=1800), "adversarial_edit")

        apply_cuts = BASE_DIR / "apply_cuts.py"
        if apply_cuts.exists():
            step("Applying mechanical cuts (OVER-EXPLAIN, REDUNDANT)...")
            require_success(
                run_tool(
                    "uv run python apply_cuts.py all --types OVER-EXPLAIN REDUNDANT --min-fat 15",
                    timeout=1800,
                ),
                "apply_cuts",
            )
        else:
            step("apply_cuts.py not found, skipping mechanical cuts")

        step("Building arc summary for reader panel...")
        require_success(uv_run("build_arc_summary.py", timeout=1800), "build_arc_summary")

        step("Running reader panel evaluation...")
        require_success(uv_run("reader_panel.py", timeout=1800), "reader_panel")

        panel_path = EDIT_LOGS_DIR / "reader_panel.json"
        consensus_items = parse_panel_consensus(panel_path)

        if consensus_items:
            step(f"Found {len(consensus_items)} consensus items:")
            for item in consensus_items:
                print(
                    f"    Ch {item['chapter']}: {item['question']} "
                    f"(flagged by {item['count']} readers)"
                )
        else:
            step("No strong consensus items found from panel")

        for idx, item in enumerate(consensus_items):
            ch_num = item["chapter"]
            question = item["question"]
            banner(f"  Revising Ch {ch_num} ({question}) [{idx + 1}/{len(consensus_items)}]", ".")

            pre_eval = uv_run(f"evaluate.py --chapter={ch_num}", timeout=1800)
            require_success(pre_eval, f"revision_pre_eval:{ch_num}")
            pre_score = parse_score(pre_eval.stdout, "overall_score")
            if pre_score < 0:
                raise RuntimeError(f"Pre-revision evaluation did not produce score for Ch {ch_num}")

            brief_file = BRIEFS_DIR / f"ch{ch_num:02d}_cycle{cycle}_{question}.md"
            gen_brief = BASE_DIR / "gen_brief.py"
            if gen_brief.exists():
                step(f"Generating brief for Ch {ch_num}...")
                require_success(
                    run_tool(f"uv run python gen_brief.py --panel {ch_num}", timeout=1800),
                    f"gen_brief_panel:{ch_num}",
                )
                brief_candidates = sorted(
                    BRIEFS_DIR.glob(f"ch{ch_num:02d}*.md"),
                    key=lambda path: path.stat().st_mtime,
                    reverse=True,
                )
                if brief_candidates:
                    brief_file = brief_candidates[0]
            else:
                step(f"gen_brief.py not found, creating minimal brief for Ch {ch_num}...")
                brief_content = (
                    f"# Revision Brief: Chapter {ch_num}\n\n"
                    f"## Issue: {question}\n\n"
                    "Panel consensus identified this chapter for revision.\n"
                    f"Focus: address the {question.replace('_', ' ')} issue.\n"
                    "Preserve existing voice, character work, and essential beats.\n"
                )
                brief_file.write_text(brief_content)

            if not brief_file.exists():
                step(f"No brief file found for Ch {ch_num}, skipping")
                continue

            step(f"Revising Ch {ch_num} with brief {brief_file.name}...")
            require_success(
                uv_run(f"gen_revision.py {ch_num} {brief_file}", timeout=1800),
                f"gen_revision:{ch_num}",
            )

            post_eval = uv_run(f"evaluate.py --chapter={ch_num}", timeout=1800)
            require_success(post_eval, f"revision_post_eval:{ch_num}")
            post_score = parse_score(post_eval.stdout, "overall_score")
            if post_score < 0:
                raise RuntimeError(f"Post-revision evaluation did not produce score for Ch {ch_num}")

            ch_file = CHAPTERS_DIR / f"ch_{ch_num:02d}.md"
            word_count = len(ch_file.read_text().split()) if ch_file.exists() else 0

            step(f"Ch {ch_num}: {pre_score} -> {post_score}")
            if post_score >= pre_score:
                commit_hash = git_add_commit(
                    f"revision cycle {cycle}: ch{ch_num:02d} {question} {pre_score}->{post_score}"
                )
                log_result(
                    commit_hash,
                    f"rev-ch{ch_num:02d}",
                    post_score,
                    word_count,
                    "keep",
                    f"Cycle {cycle}: {question} improved {pre_score}->{post_score}",
                )
            else:
                step(f"Revision made it worse ({post_score} < {pre_score}), reverting")
                git_reset_hard("HEAD")
                log_result(
                    "reverted",
                    f"rev-ch{ch_num:02d}",
                    post_score,
                    word_count,
                    "discard",
                    f"Cycle {cycle}: {question} regressed {pre_score}->{post_score}",
                )

        step("Running full novel evaluation...")
        full_eval = uv_run("evaluate.py --full", timeout=1800)
        require_success(full_eval, "evaluate_full")
        novel_score = parse_score(full_eval.stdout, "novel_score")
        if novel_score < 0:
            novel_score = parse_score(full_eval.stdout, "overall_score")
        if novel_score < 0:
            raise RuntimeError("Full novel evaluation did not produce novel_score or overall_score")

        total_words = count_words_in_chapters()
        step(f"Novel score: {novel_score}  (prev: {prev_score}, words: {total_words})")

        commit_hash = git_add_commit(f"revision cycle {cycle} complete: novel_score {novel_score}")
        log_result(
            commit_hash,
            f"revision-cycle-{cycle}",
            novel_score,
            total_words,
            "cycle",
            f"Cycle {cycle}: novel_score {prev_score}->{novel_score}",
        )

        state["novel_score"] = novel_score
        state["revision_cycle"] = cycle
        save_state(state)

        if cycle >= MIN_REVISION_CYCLES and abs(novel_score - prev_score) < PLATEAU_DELTA:
            step(
                f"Plateau detected (delta {abs(novel_score - prev_score):.2f} "
                f"< {PLATEAU_DELTA}) after {cycle} cycles — stopping"
            )
            break

        prev_score = novel_score

    review_py = BASE_DIR / "review.py"
    if review_py.exists():
        banner("PHASE 3b: OPUS REVIEW LOOP", "=")
        max_review_rounds = 4
        for round_num in range(1, max_review_rounds + 1):
            banner(f"Opus Review Round {round_num}/{max_review_rounds}", "-")

            step("Sending manuscript to Opus for review...")
            require_success(uv_run("review.py --output reviews.md", timeout=1800), "review_generate")

            step("Parsing review...")
            parse_result = run_tool("uv run python review.py --parse", timeout=60)
            require_success(parse_result, "review_parse")
            print(parse_result.stdout if parse_result else "")

            review_logs = sorted(EDIT_LOGS_DIR.glob("*_review.json"), reverse=True)
            if review_logs:
                review_data = json.loads(review_logs[0].read_text())
                stars = review_data.get("stars", 0) or 0
                total_items = review_data.get("total_items", 0)
                major_items = review_data.get("major_items", 0)
                qualified = review_data.get("qualified_items", 0)

                step(
                    f"Stars: {stars}, Items: {total_items} "
                    f"({major_items} major, {qualified} qualified)"
                )

                if stars >= 4.5 and major_items == 0:
                    step("★★★★½ with no major items — novel is ready.")
                    break
                if stars >= 4 and total_items > 0 and qualified / total_items > 0.5:
                    step(f"★{'★' * int(stars)} with majority qualified items — novel is ready.")
                    break

            step("Generating revision briefs from review...")
            gen_brief_py = BASE_DIR / "gen_brief.py"
            if gen_brief_py.exists():
                require_success(
                    run_tool("uv run python gen_brief.py --auto", timeout=1800),
                    "gen_brief_auto",
                )
                recent_briefs = sorted(
                    BRIEFS_DIR.glob("*_auto.md"),
                    key=lambda path: path.stat().st_mtime,
                    reverse=True,
                )
                if recent_briefs:
                    brief = recent_briefs[0]
                    ch_match = re.search(r"ch(\d+)", brief.name)
                    if ch_match:
                        ch_num = int(ch_match.group(1))
                        step(f"Revising Ch {ch_num} from review brief...")
                        require_success(
                            uv_run(f"gen_revision.py {ch_num} {brief}", timeout=1800),
                            f"review_gen_revision:{ch_num}",
                        )
                        git_add_commit(
                            f"review round {round_num}: revise ch{ch_num:02d} from Opus feedback"
                        )

            step("Running mechanical cleanup pass...")
            apply_cuts_py = BASE_DIR / "apply_cuts.py"
            if apply_cuts_py.exists():
                require_success(
                    run_tool(
                        "uv run python apply_cuts.py all --types OVER-EXPLAIN REDUNDANT --min-fat 15",
                        timeout=1800,
                    ),
                    "review_apply_cuts",
                )
                git_add_commit(f"review round {round_num}: mechanical cleanup")

            step(f"Review round {round_num} complete.")

        banner("OPUS REVIEW LOOP COMPLETE")

    state["phase"] = "export"
    state["current_focus"] = "export"
    save_state(state)

    banner(
        f"REVISION COMPLETE — {state.get('revision_cycle', 0)} cycles, "
        f"novel_score {state.get('novel_score', 0)}"
    )
    return state

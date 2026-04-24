"""Drafting phase runner."""

from __future__ import annotations

from .common import (
    CHAPTERS_DIR,
    count_words_in_chapters,
    get_total_chapters,
    git_add_commit,
    log_result,
    parse_score,
    require_success,
    save_state,
    step,
    uv_run,
    banner,
)
from .constants import CHAPTER_THRESHOLD, MAX_CHAPTER_ATTEMPTS


def run_drafting(state: dict, *, start_chapter: int | None = None, end_chapter: int | None = None) -> dict:
    """Draft each chapter sequentially, evaluating and retrying as needed."""
    banner("PHASE 2: DRAFTING", "=")

    total = get_total_chapters(state)
    requested_start = start_chapter
    requested_end = end_chapter
    start_chapter = requested_start if requested_start is not None else state.get("chapters_drafted", 0) + 1
    end_chapter = requested_end if requested_end is not None else total

    if start_chapter < 1:
        raise ValueError("--start-chapter must be >= 1")
    if end_chapter < start_chapter:
        raise ValueError("--end-chapter must be >= --start-chapter")
    if end_chapter > total:
        raise ValueError(f"--end-chapter cannot exceed planned total chapters ({total})")

    CHAPTERS_DIR.mkdir(parents=True, exist_ok=True)

    for ch_num in range(start_chapter, end_chapter + 1):
        banner(f"Drafting Chapter {ch_num}/{total}", "-")
        drafted = False

        for attempt in range(1, MAX_CHAPTER_ATTEMPTS + 1):
            step(f"Attempt {attempt}/{MAX_CHAPTER_ATTEMPTS}")

            draft_result = uv_run(f"draft_chapter.py {ch_num}", timeout=1800)
            require_success(draft_result, f"draft_chapter:{ch_num}")

            ch_file = CHAPTERS_DIR / f"ch_{ch_num:02d}.md"
            if not ch_file.exists() or ch_file.stat().st_size < 100:
                step("Chapter file missing or too short, retrying...")
                continue

            word_count = len(ch_file.read_text().split())
            step(f"Drafted {word_count} words")

            eval_result = uv_run(f"evaluate.py --chapter={ch_num}", timeout=1800)
            require_success(eval_result, f"evaluate_chapter:{ch_num}")
            score = parse_score(eval_result.stdout, "overall_score")
            if score < 0:
                raise RuntimeError(f"Chapter {ch_num} evaluation did not produce overall_score")
            step(f"Chapter {ch_num} score: {score}")

            if score >= CHAPTER_THRESHOLD:
                step(f"Updating memory based on Chapter {ch_num}...")
                require_success(
                    uv_run(f"update_memory.py {ch_num}", timeout=1800),
                    f"update_memory:{ch_num}",
                )
                continuity = uv_run("continuity_check.py", timeout=120)
                require_success(continuity, "continuity_check")

                commit_hash = git_add_commit(
                    f"ch{ch_num:02d}: score {score}, {word_count}w, memory updated"
                )
                log_result(
                    commit_hash,
                    f"ch{ch_num:02d}",
                    score,
                    word_count,
                    "keep",
                    f"Chapter {ch_num} (attempt {attempt})",
                )
                state["chapters_drafted"] = max(state.get("chapters_drafted", 0), ch_num)
                save_state(state)
                drafted = True
                break

            step(f"Score {score} < {CHAPTER_THRESHOLD}, discarding attempt")
            log_result(
                "discarded",
                f"ch{ch_num:02d}",
                score,
                word_count,
                "discard",
                f"Chapter {ch_num} attempt {attempt}",
            )

        if drafted:
            continue

        step(f"WARNING: Chapter {ch_num} failed all {MAX_CHAPTER_ATTEMPTS} attempts.")
        ch_file = CHAPTERS_DIR / f"ch_{ch_num:02d}.md"
        if ch_file.exists() and ch_file.stat().st_size > 100:
            step("Keeping last attempt and moving on...")
            word_count = len(ch_file.read_text().split())
            commit_hash = git_add_commit(
                f"ch{ch_num:02d}: best-effort after {MAX_CHAPTER_ATTEMPTS} attempts"
            )
            log_result(
                commit_hash,
                f"ch{ch_num:02d}",
                "?",
                word_count,
                "forced",
                f"Chapter {ch_num}: kept after max attempts",
            )
            state["chapters_drafted"] = max(state.get("chapters_drafted", 0), ch_num)
            save_state(state)
            continue

        step(f"ERROR: No valid chapter file produced for Chapter {ch_num}. Halting pipeline.")
        raise RuntimeError(f"No valid chapter file produced for Chapter {ch_num}")

    if state.get("chapters_drafted", 0) == total and end_chapter == total:
        state["phase"] = "revision"
        state["current_focus"] = "full_novel"
        state["revision_cycle"] = 0
        save_state(state)

    total_words = count_words_in_chapters()
    banner(f"DRAFTING COMPLETE — {total} chapters, {total_words} words")
    return state

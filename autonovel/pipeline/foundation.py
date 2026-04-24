"""Foundation phase runner."""

from __future__ import annotations

from .common import (
    SETTINGS,
    banner,
    get_total_chapters,
    git_add_commit,
    log_result,
    parse_lore_score,
    parse_score,
    require_success,
    save_state,
    step,
    uv_run,
)
from .constants import FOUNDATION_THRESHOLD, MAX_FOUNDATION_ITERS

FOUNDATION_STEPS = {
    1: "voice",
    2: "world",
    3: "characters",
    4: "outline",
    5: "canon",
    6: "evaluate",
}


def run_foundation(
    state: dict,
    *,
    start_step: int = 1,
    single_pass: bool = False,
) -> dict:
    """Build planning docs and keep the best scoring foundation set."""
    banner("PHASE 1: FOUNDATION", "=")
    if start_step not in FOUNDATION_STEPS:
        raise ValueError(f"start_step must be one of {sorted(FOUNDATION_STEPS)}")

    best_score = state.get("foundation_score", 0.0)
    iteration = state.get("iteration", 0)
    end_iteration = iteration + 1 if single_pass else MAX_FOUNDATION_ITERS

    for idx in range(iteration + 1, end_iteration + 1):
        banner(f"Foundation Iteration {idx}", "-")
        state["iteration"] = idx
        active_start_step = start_step if idx == iteration + 1 else 1

        if active_start_step <= 1:
            step("Generating voice identity...")
            voice_res = uv_run("gen_voice.py", timeout=1800)
            require_success(voice_res, "foundation:voice")
        else:
            step("Skipping voice identity generation")

        if active_start_step <= 2:
            step("Generating world bible...")
            world_res = uv_run("gen_world.py", timeout=1800)
            require_success(world_res, "foundation:world")
            SETTINGS.world_path.parent.mkdir(parents=True, exist_ok=True)
            SETTINGS.world_path.write_text(world_res.stdout)
        else:
            step("Skipping world bible generation")

        if active_start_step <= 3:
            step("Generating characters...")
            char_res = uv_run("gen_characters.py", timeout=1800)
            require_success(char_res, "foundation:characters")
            SETTINGS.characters_path.parent.mkdir(parents=True, exist_ok=True)
            SETTINGS.characters_path.write_text(char_res.stdout)
        else:
            step("Skipping characters generation")

        if active_start_step <= 4:
            step("Generating outline...")
            outline_res = uv_run("gen_outline.py --clear-chunks", timeout=1800)
            require_success(outline_res, "foundation:outline")
            SETTINGS.outline_path.parent.mkdir(parents=True, exist_ok=True)
            SETTINGS.outline_path.write_text(outline_res.stdout)
        else:
            step("Skipping outline generation")

        if active_start_step <= 5:
            step("Generating canon...")
            canon_res = uv_run("gen_canon.py", timeout=1800)
            require_success(canon_res, "foundation:canon")
            SETTINGS.canon_path.parent.mkdir(parents=True, exist_ok=True)
            SETTINGS.canon_path.write_text(canon_res.stdout)
        else:
            step("Skipping canon generation")

        step("Evaluating foundation...")
        eval_result = uv_run("evaluate.py --phase=foundation", timeout=1800)
        require_success(eval_result, "foundation:evaluate")
        score = parse_score(eval_result.stdout, "overall_score")
        lore = parse_lore_score(eval_result.stdout)
        if score < 0:
            raise RuntimeError("Foundation evaluation did not produce overall_score")

        step(f"Foundation score: {score}  (lore: {lore}, prev best: {best_score})")

        if score > best_score:
            commit_hash = git_add_commit(f"foundation iter {idx}: score {score} (lore {lore})")
            log_result(
                commit_hash,
                "foundation",
                score,
                0,
                "keep",
                f"Iteration {idx}: score improved {best_score} -> {score}",
            )
            best_score = score
            state["foundation_score"] = score
            state["lore_score"] = lore
            save_state(state)
        else:
            step(f"Score did not improve ({score} <= {best_score}), discarding")
            log_result(
                "discarded",
                "foundation",
                score,
                0,
                "discard",
                f"Iteration {idx}: no improvement ({score} <= {best_score})",
            )

        if best_score >= FOUNDATION_THRESHOLD:
            step(f"Foundation score {best_score} >= {FOUNDATION_THRESHOLD} — PASSED")
            break
        if single_pass:
            step("Single foundation pass complete; not starting another iteration.")
            break
    else:
        step(f"WARNING: max iterations ({MAX_FOUNDATION_ITERS}) reached with score {best_score}")

    total = get_total_chapters(state)
    state["chapters_total"] = total
    if best_score >= FOUNDATION_THRESHOLD:
        state["phase"] = "drafting"
        state["current_focus"] = "chapter_drafting"
    else:
        state["phase"] = "foundation"
        state["current_focus"] = f"foundation:{FOUNDATION_STEPS.get(start_step, 'unknown')}"
    save_state(state)

    banner(f"FOUNDATION COMPLETE — score {best_score}, {total} chapters planned")
    return state

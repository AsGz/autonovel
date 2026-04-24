"""Export phase runner."""

from __future__ import annotations

from .common import (
    BASE_DIR,
    CHAPTERS_DIR,
    SETTINGS,
    count_words_in_chapters,
    git_add_commit,
    log_result,
    require_success,
    run_tool,
    save_state,
    step,
    uv_run,
    banner,
)


def run_export(state: dict) -> dict:
    """Build final deliverables: outline, arc summary, manuscript, PDF."""
    banner("PHASE 4: EXPORT", "=")

    build_outline = BASE_DIR / "build_outline.py"
    if build_outline.exists():
        step("Rebuilding outline from chapters...")
        require_success(uv_run("build_outline.py", timeout=1800), "export:build_outline")

    build_arc = BASE_DIR / "build_arc_summary.py"
    if build_arc.exists():
        step("Building arc summary...")
        require_success(uv_run("build_arc_summary.py", timeout=1800), "export:build_arc_summary")

    clean_script = BASE_DIR / "clean_chapters.py"
    if clean_script.exists():
        step("Cleaning chapter formatting tags...")
        require_success(uv_run("clean_chapters.py", timeout=120), "export:clean_chapters")

    step("Building manuscript.md...")
    chapter_files = sorted(CHAPTERS_DIR.glob("ch_*.md"))

    parts = []
    for ch_file in chapter_files:
        text = ch_file.read_text().strip()
        if text:
            parts.append(text)

    if parts:
        SETTINGS.manuscript_path.parent.mkdir(parents=True, exist_ok=True)
        SETTINGS.manuscript_path.write_text("\n\n---\n\n".join(parts) + "\n")
        word_count = sum(len(part.split()) for part in parts)
        step(f"Manuscript: {len(parts)} chapters, {word_count} words")
    else:
        step("WARNING: no chapter files found for manuscript")

    build_tex = BASE_DIR / "typeset" / "build_tex.py"
    if build_tex.exists():
        step("Building LaTeX content...")
        require_success(run_tool("uv run python typeset/build_tex.py", timeout=120), "export:build_tex")

        novel_tex = BASE_DIR / "typeset" / "novel.tex"
        if novel_tex.exists():
            tectonic_check = run_tool("which tectonic", timeout=10)
            if tectonic_check.returncode == 0:
                step("Typesetting PDF with tectonic...")
                result = run_tool("tectonic typeset/novel.tex", timeout=1800)
                require_success(result, "export:tectonic")
                step("PDF generated: typeset/novel.pdf")
            else:
                step("tectonic not found, skipping PDF generation")
    else:
        step("typeset/build_tex.py not found, skipping LaTeX")

    commit_hash = git_add_commit("export: manuscript, outline, arc summary, PDF")
    total_words = count_words_in_chapters()
    log_result(
        commit_hash,
        "export",
        state.get("novel_score", "?"),
        total_words,
        "export",
        "Final export",
    )

    state["phase"] = "complete"
    state["current_focus"] = "done"
    save_state(state)

    banner(f"EXPORT COMPLETE — {len(chapter_files)} chapters, {total_words} words")
    return state

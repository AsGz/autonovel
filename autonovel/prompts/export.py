"""Prompts for export and rebuild tasks."""

BUILD_OUTLINE_SYSTEM_PROMPT = (
    "你负责为小说章节生成结构化大纲条目。"
    "请准确说明这一章发生了什么、改变了什么、埋下了哪些线、回收了哪些线。"
    "只输出合法 JSON。"
)

BUILD_ARC_SUMMARY_SYSTEM_PROMPT = (
    "你负责精确概括小说章节。只说发生了什么、变化了什么、留下了什么问题。"
    "不要评价，不要赞美，不要发挥。"
)


def build_build_outline_prompt(*, ch: int, title_line: str, wc: int, text: str) -> str:
    return f"""请分析这一章，并生成一个结构化大纲条目。

第 {ch} 章：《{title_line}》 （{wc} 词）

{text}
"""


def build_arc_summary_prompt(*, ch: int, text: str) -> str:
    return (
        "请用恰好 3 句话概括这一章：发生了什么、发生了什么变化、留下了什么问题。"
        "输出必须完全使用简体中文。\n\n"
        f"第 {ch} 章：\n{text}"
    )

"""Prompts for audio generation."""

import json

AUDIOBOOK_SCRIPT_SYSTEM_PROMPT = (
    "你是一名有声书脚本提取器。只输出合法的 JSON 数组，"
    "不要 Markdown 代码块，不要任何额外文字。输出内容必须全部使用简体中文。"
)


def build_audiobook_script_prompt(*, characters: dict, audio_tag_guide: str, ch_num: int, title: str, wc: int, text: str) -> str:
    return f"""你正在把一章小说解析成有声书脚本。

本书中的角色：
{json.dumps(characters, indent=2, ensure_ascii=False)}

音频标签说明：
{audio_tag_guide}

第 {ch_num} 章：《{title}》 （{wc} 词）

{text}
"""

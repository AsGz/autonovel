"""Prompts for evaluation phase."""

JUDGE_SYSTEM_PROMPT = (
    "你是一位文学评论者兼小说编辑。"
    "你要以精确、克制、严格但公平的方式评估小说文本。"
    "始终输出合法 JSON，不要 Markdown 代码块，不要前言，只输出 JSON 本体。"
)

FOUNDATION_PROMPT = """请评估以下奇幻小说策划文档。

请只输出合法 JSON。所有文字说明使用简体中文，不要 Markdown 代码块，不要前言。

评分校准：
- 9-10：几乎可以直接进入起草，缺口极少且具体。
- 7-8：结构清楚，少量问题可修。
- 5-6：可用但偏薄，起草时仍需大量补设定。
- 3-4：草图状态，关键规则或人物动机不足。
- 0-2：缺失、占位或不可用。

必须输出以下 JSON 字段：
{{
  "world_depth": {{"score": 数字, "gap": "最大缺口", "fix": "具体改进"}},
  "magic_rules": {{"score": 数字, "gap": "最大缺口", "fix": "具体改进"}},
  "character_depth": {{"score": 数字, "gap": "最大缺口", "fix": "具体改进"}},
  "outline_completeness": {{"score": 数字, "gap": "最大缺口", "fix": "具体改进"}},
  "foreshadowing_balance": {{"score": 数字, "gap": "最大缺口", "fix": "具体改进"}},
  "internal_consistency": {{"score": 数字, "gap": "最大缺口", "fix": "具体改进"}},
  "lore_score": 数字,
  "overall_score": 数字,
  "weakest_dimension": "最弱维度",
  "top_3_revisions": ["具体建议1", "具体建议2", "具体建议3"]
}}

文风定义：
{voice}

世界设定：
{world}

人物档案：
{characters}

大纲：
{outline}

设定真相库：
{canon}
"""

CHAPTER_PROMPT = """请将这一章与整套策划文档对照后进行评估。

请只输出合法 JSON。所有文字说明使用简体中文，不要 Markdown 代码块，不要前言。

必须输出以下 JSON 字段：
{{
  "voice_adherence": {{"score": 数字, "note": "说明"}},
  "beat_coverage": {{"score": 数字, "note": "说明"}},
  "character_voice": {{"score": 数字, "note": "说明"}},
  "plants_seeded": {{"score": 数字, "note": "说明"}},
  "prose_quality": {{"score": 数字, "note": "说明"}},
  "continuity": {{"score": 数字, "note": "说明"}},
  "canon_compliance": {{"score": 数字, "violations": [], "note": "说明"}},
  "lore_integration": {{"score": 数字, "note": "说明"}},
  "engagement": {{"score": 数字, "note": "说明"}},
  "overall_score": 数字,
  "weakest_dimension": "最弱维度",
  "top_3_revisions": ["具体建议1", "具体建议2", "具体建议3"],
  "new_canon_entries": []
}}

文风定义：
{voice}

世界设定（摘要）：
{world}

人物档案：
{characters}

设定真相库：
{canon}

本章大纲条目：
{chapter_outline}

上一章末尾：
{prev_chapter_tail}

待评估章节：
{chapter_text}
"""

FULL_NOVEL_PROMPT = """请从整体层面评估这部完整的奇幻小说。

请只输出合法 JSON。所有文字说明使用简体中文，不要 Markdown 代码块，不要前言。

必须输出以下 JSON 字段：
{{
  "arc_completion": {{"score": 数字, "note": "说明"}},
  "pacing_curve": {{"score": 数字, "note": "说明"}},
  "theme_coherence": {{"score": 数字, "note": "说明"}},
  "foreshadowing_resolution": {{"score": 数字, "note": "说明"}},
  "world_consistency": {{"score": 数字, "note": "说明"}},
  "voice_consistency": {{"score": 数字, "note": "说明"}},
  "overall_engagement": {{"score": 数字, "note": "说明"}},
  "novel_score": 数字,
  "weakest_dimension": "最弱维度",
  "weakest_chapter": 数字,
  "top_suggestion": "最重要的修改建议"
}}

文风定义：
{voice}

世界设定：
{world_summary}

人物档案：
{characters}

大纲与伏笔账本：
{outline}

章节摘要与分数：
{chapter_summaries}
"""

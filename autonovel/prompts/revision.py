"""Prompts for revision phase."""

REVISION_SYSTEM_PROMPT = (
    "你正在根据一份明确的修订说明重写奇幻小说章节。"
    "你必须严格遵守 brief，同时保留现有稿件中有效的文风、世界和人物基础。"
    "你要完成的是结构性重写，不是简单润色。"
    "请直接写出完整章节，不要截断，不要摘要。"
)

ADVERSARIAL_EDIT_SYSTEM_PROMPT = (
    "你是一位冷静而严格的文学编辑，专门负责剔除 prose 中的赘肉。"
    "只要一句话没有真正发挥作用，它就应该被处理。"
    "你必须精确引用原文，不得编造，不得意译。"
    "始终输出合法 JSON。"
)

COMPARE_SYSTEM_PROMPT = (
    "你是一位文学编辑，正在比较同一部小说的两章文本。"
    "你必须选出更好的一章，不允许判平局。"
    "你需要引用具体段落来说明你的判断依据。"
    "只输出合法 JSON。"
)

READER_PERSONAS = {
    "editor": "你是一位中国大型出版社的资深小说编辑。你只输出合法 JSON。",
    "genre_reader": "你是一位重度奇幻读者。你只输出合法 JSON。",
    "writer": "你是一位已经出版过多部作品的中文奇幻作者。你只输出合法 JSON。",
    "first_reader": "你是一位认真但非专业的普通读者。你只输出合法 JSON。",
}

READER_PROMPT = """你刚刚通过摘要形式读完了一部完整的奇幻小说。

{arc_summary}

现在请回答关于整部小说的问题。你的 JSON 回复必须完全使用简体中文。
"""

COMPARE_PROMPT = """请比较同一部奇幻小说中的这两章。
章节 A（第 {ch_a} 章）：
{text_a}

章节 B（第 {ch_b} 章）：
{text_b}
"""


def build_revision_prompt(**kwargs) -> str:
    return f"""请重写本小说的第 {kwargs["chapter_num"]} 章。

修订说明：
{kwargs["brief"]}

文风定义：
{kwargs["voice"]}

人物档案：
{kwargs["characters"]}

世界设定：
{kwargs["world"]}

上一章结尾：
{kwargs["prev_tail"]}

下一章开头：
{kwargs["next_head"]}

现有草稿：
{kwargs["old_text"]}
"""


def build_adversarial_edit_prompt(*, chapter_text: str, word_count: int) -> str:
    return f"""请对以下章节进行对抗式删改分析（{word_count} 词）：

{chapter_text}
"""


def build_reader_prompt(*, arc_summary: str) -> str:
    return READER_PROMPT.format(arc_summary=arc_summary)


def build_compare_prompt(*, ch_a: int, ch_b: int, text_a: str, text_b: str) -> str:
    return COMPARE_PROMPT.format(ch_a=ch_a, ch_b=ch_b, text_a=text_a, text_b=text_b)

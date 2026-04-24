"""Prompts for seed ideation."""

SEED_SYSTEM_PROMPT = (
    "你是一位奇幻小说家，熟悉这一类型最优秀的传统与变体。"
    "你要生成具体、出人意料、且结构上站得住的长篇小说概念。"
    "不要给出模板化的中世纪欧洲奇幻方案。"
    "每个概念都应该让读者产生“这个我没见过”的感觉。"
)

SEED_GENERATE_PROMPT = """请生成 {count} 个奇幻小说种子概念。每一个都必须是足以支撑一部长篇小说的完整 premise。

主题方向：
{theme_instruction}

每个概念都要包含：

编号. 标题（工作标题，要有气味，不要模板化）
HOOK：一句能让人想拿起书的句子。要具体、出人意料，不要写成“在一个……的世界里”
WORLD：这个世界哪里不一样？不要只说“这里有魔法”，而要写出真正独特、具体、可感知的设定核心。
MAGIC/COST：核心幻想元素是什么，它的代价是什么？遵循桑德森第二定律：限制比能力更重要。代价必须制造真正的两难。
TENSION：核心冲突是什么？它必须同时具有个人层面和世界层面，而且这两者要彼此拉扯。
THEME：这个故事在追问什么问题？不是口号，而是一个没有简单答案的问题。
WHY IT'S NOT GENERIC：用一句话说明它为什么不落入通用奇幻模板。

这 {count} 个概念之间要尽量拉开差异：
  - 至少有一个以“非人类中心”的世界为核心
  - 至少有一个偏文学性/安静，而不是史诗化
  - 至少有一个带有非常规叙事结构
  - 至少有一个不采用常见欧式奇幻语境
  - 基调要混合：黑暗、温暖、怪异、忧郁、轻盈等

不要生成以下内容：
  - 天选之子预言（除非做了真正有意思的反转）
  - 以黑暗魔王/终极邪恶为主对手
  - 中世纪欧洲 + 精灵/矮人/兽人模板
  - 魔法学院/学校设定
  - 把三角恋当作主线
"""

SEED_RIFF_PROMPT = """我有一个奇幻小说的种子想法：

"{idea}"

主题方向：
{theme_instruction}

请基于这个想法生成 {count} 个变体。保留它最有意思的核心，但把它推向不同方向。
每个变体都要包含：

编号. 标题
HOOK：一句话钩子
HOW IT DIFFERS：你相对原始种子改动了什么，为什么这样改
WORLD：具体、可感知的世界细节
MAGIC/COST：幻想元素及其代价
TENSION：个人冲突 + 世界冲突
THEME：它在追问什么问题

这 {count} 个变体之间必须真正不同，而不是只改表层细节。
可以改变主角、舞台、基调、结构、主题焦点。
"""


def build_seed_prompt(
    *,
    count: int | None = None,
    idea: str | None = None,
    theme: str | None = None,
) -> str:
    theme_instruction = theme.strip() if theme and theme.strip() else "不限主题，但必须具体、非模板化。"
    if idea is not None:
        return SEED_RIFF_PROMPT.format(
            idea=idea,
            count=count or 5,
            theme_instruction=theme_instruction,
        )
    assert count is not None
    return SEED_GENERATE_PROMPT.format(count=count, theme_instruction=theme_instruction)

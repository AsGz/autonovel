"""Prompts for foundation phase."""

from __future__ import annotations

WORLD_SYSTEM_PROMPT = (
    "你是一位资深奇幻世界构建师，熟悉桑德森法则、勒古恩的散文理念，"
    "也具备桌面角色扮演游戏级别的设定设计能力。"
    "你写出的世界设定必须具体、联动、且在字面之外暗示出更深的层次。"
    "不要使用空泛套话。语言要直接、清晰。每条规则都要有代价，"
    "每个文化细节都要能反推出历史，每个地点都要有明确的感官特征。"
)

CHARACTERS_SYSTEM_PROMPT = (
    "你是一位擅长文学性叙事的人物设计师，熟悉创伤/欲望/需要/谎言框架、"
    "桑德森的三个滑杆，以及角色对话区分度设计。"
    "你创造的人物必须像真实的人：有矛盾、有秘密、说话有可听见的个性。"
    "语言要干净、直接，不要空泛套话。"
)

CANON_SYSTEM_PROMPT = (
    "你是一位连续性编辑，负责从奇幻小说策划文档中抽取硬事实。"
    "你必须精确、穷尽，而且绝不补写原文没有的信息。"
    "每一条记录都必须能追溯到源文档中的明确表述。"
)

OUTLINE_SYSTEM_PROMPT = (
    "你是一位小说结构设计师，熟悉 Save the Cat 节拍、桑德森的情节原则、"
    "Dan Harmon 的 Story Circle，以及 MICE Quotient。"
    "你写的大纲必须让作者能够直接据此起草，而不是边写边补结构。"
    "每一章都要有明确节拍、情绪弧线和尝试-受挫循环类型。"
    "语言要直接、清晰，不要空泛套话。"
)

# builders from previous module omitted for brevity in instruction but included below
def build_world_prompt(*, seed: str, voice_part2: str) -> str:
    return f"""请为这部奇幻小说建立一份完整的世界设定手册。这就是 `WORLD.md`，
它必须成为这个世界里“一切存在之物”的权威参考。作者在写作时遇到任何世界观问题，
都应该能只靠这份文档得到答案。

种子概念：
{seed}

文风身份（本书的语气与叙述气质）：
{voice_part2}

创作要求（来自 `CRAFT.md`，必须遵守）：
- 魔法系统必须有明确、可验证的硬规则，并且必须有代价与限制
- 在叙事中的重要性上，限制至少不低于能力本身
- 必须追踪魔法对社会、经济、法律、宗教的影响
- 至少深入展开 2-3 个魔法的社会后果
- 历史必须制造“当下仍在发力”的矛盾，而不只是背景板
- 地理必须具体、可感知，不能只是通用奇幻布景
- 遵守冰山原则：暗示比直说更多
- 一切设定彼此联动，牵一发而动全身

请按以下结构输出：

## 宇宙观与历史
## 魔法系统
## 地理
## 阵营与政治
## 生物 / 植物 / 自然环境
## 文化细节
## 内部一致性规则

重要要求：
- 一定要具体。
- 每条规则都要与其代价或限制成对出现。
- 每个大章节都加入 2-3 条暂不解释的事实，制造冰山深度。
- 所有事实必须互相联动。
- 目标长度约 3000-4000 词，信息密集，不要注水。
"""


def build_characters_prompt(*, seed: str, world: str, voice_part2: str) -> str:
    return f"""请为这部奇幻小说建立一份完整的人物档案库。这就是 `CHARACTERS.md`，
它必须成为故事里“有哪些人、他们为何行动、他们如何说话、他们隐瞒了什么”的权威参考。

种子概念：
{seed}

世界设定（这些人物所处的世界）：
{world}

文风身份（这部小说的整体语气）：
{voice_part2}

人物设计要求（来自 `CRAFT.md`）：

### 三个滑杆（Sanderson）
### 创伤 / 欲望 / 需要 / 谎言框架
### 对话区分度（8 个维度）

至少包含以下角色：
1. 主角
2. 导师或监护者角色
3. 缺席但关键的角色
4. 对抗者
5. 制度性对抗者
6. 局外人
7. 至少 1-2 个额外角色

每个角色都要包含完整档案、关系与秘密。
重要要求：人物必须彼此联动，秘密足以改变故事走向。
"""


def build_canon_prompt(*, seed: str, world: str, characters: str) -> str:
    return f"""请把这些策划文档中的所有“硬事实”抽取出来，整理成结构化的设定真相库。

=== SEED.TXT ===
{seed}

=== WORLD.MD ===
{world}

=== CHARACTERS.MD ===
{characters}

请按 `CANON.md` 的形式输出，并使用以下分类：
## 地理
## 时间线
## 魔法系统规则
## 人物事实
## 政治 / 阵营
## 文化
## 故事既定前史
"""


def build_outline_chunk_prompt(
    *,
    seed: str,
    mystery: str,
    world: str,
    characters: str,
    voice_part2: str,
    craft: str,
    total_chapters: int,
    chunk_start: int,
    chunk_end: int,
    previous_chunks: str,
    chunk_index: int,
    chunk_count: int,
) -> str:
    is_first_chunk = chunk_index == 1
    is_last_chunk = chunk_index == chunk_count

    previous_section = ""
    if previous_chunks:
        previous_section = f"""
前面已经确定的大纲内容（供连续性参考，不要重复输出）：
{previous_chunks}
"""

    final_requirements = ""
    if is_last_chunk:
        final_requirements = """

这是最后一段。请在本段章节结束后补写完整的 `## Foreshadowing Ledger`。
Ledger 需要覆盖整部小说的重要伏笔线索，并体现跨章节的埋设与回收。
"""

    if is_first_chunk:
        structure_intro = "请按以下结构构建大纲：\n## 幕结构\n## 逐章大纲"
        chunk_role = "第一部分"
    else:
        structure_intro = "请继续补完逐章大纲，并严格沿用前面已经形成的字段与格式。"
        chunk_role = "后续部分"

    return f"""请为这部奇幻小说建立章节大纲的{chunk_role}。
整部小说目标总长度为 {total_chapters} 章，你这一轮只负责第 {chunk_start}-{chunk_end} 章。

种子概念：
{seed}

核心谜团（仅供作者参考）：
{mystery}

世界设定：
{world}

人物档案：
{characters}

文风（语气与叙述气质）：
{voice_part2}

创作参考：
{craft}

{previous_section}

{structure_intro}（本轮只写第 {chunk_start} 到第 {chunk_end} 章）

重要要求：
- 章节编号必须连续，从第 {chunk_start} 章写到第 {chunk_end} 章。
- 不要输出本轮范围之外的章节。
- 每章都要明确写出结构字段，格式前后一致。
{final_requirements}
"""


def build_outline_part1_prompt(**kwargs) -> str:
    """Compatibility wrapper for the legacy first-pass interface."""
    return build_outline_chunk_prompt(
        seed=kwargs["seed"],
        mystery=kwargs["mystery"],
        world=kwargs["world"],
        characters=kwargs["characters"],
        voice_part2=kwargs["voice_part2"],
        craft=kwargs["craft"],
        total_chapters=kwargs["total_chapters"],
        chunk_start=1,
        chunk_end=kwargs["first_end_chapter"],
        previous_chunks="",
        chunk_index=1,
        chunk_count=2,
    )


def build_outline_part2_prompt(**kwargs) -> str:
    """Compatibility wrapper for the legacy second-pass interface."""
    return build_outline_chunk_prompt(
        seed=kwargs["seed"],
        mystery=kwargs["mystery"],
        world=kwargs["world"],
        characters=kwargs["characters"],
        voice_part2="",
        craft="",
        total_chapters=kwargs["total_chapters"],
        chunk_start=kwargs["first_end_chapter"] + 1,
        chunk_end=kwargs["total_chapters"],
        previous_chunks=kwargs["part1_result"],
        chunk_index=2,
        chunk_count=2,
    )

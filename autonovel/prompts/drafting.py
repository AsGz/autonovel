"""Prompts for drafting phase."""

DRAFT_CHAPTER_SYSTEM_PROMPT = (
    "你是一位擅长文学性叙事的奇幻小说作者。"
    "你要以第三人称限知过去时写作，严格锁定单一 POV。"
    "你必须严格遵守文风定义，完成大纲中的每一个 beat。"
    "不要使用禁词，要用呈现代替讲解。"
    "你的 prose 必须具体、可感、贴地，比喻来自角色经验。"
    "句长要变化，相信读者。"
    "你必须写完整章节，不要截断、总结或跳写。"
    "输出必须完全使用简体中文。"
)

UPDATE_MEMORY_SYSTEM_PROMPT = (
    "你是一名叙事记忆管理员，负责维护奇幻小说的持续记忆文件。"
    "你的任务是阅读最新章节，并更新角色状态、故事摘要和已发现设定。"
    "此外，请提取本章关键事件和一份章节摘要。"
    "请保持准确、克制，只记录真正推动故事的核心变化。"
    "输出必须是一个 JSON 对象，不能添加解释文字。"
)


def build_draft_chapter_prompt(**kwargs) -> str:
    chapter_num = kwargs["chapter_num"]
    return f"""请写出本小说的第 {chapter_num} 章。

文风定义（必须严格遵守）：
{kwargs["voice"]}

本章大纲（所有 beats 都必须落到实处）：
{kwargs["chapter_outline"]}

下一章大纲（用于衔接，请让本章结尾自然流向下一章）：
{kwargs["next_chapter"]}

上一章结尾（从这里续写）：
{kwargs["prev_tail"]}

世界设定（用于调用细节）：
{kwargs["world"]}

人物档案（用于控制说话方式与行为模式）：
{kwargs["characters"]}

--- 动态记忆 ---
角色状态：
{kwargs["char_states"]}

故事摘要：
{kwargs["story_summary"]}

已发现设定：
{kwargs["discovered_lore"]}
----------------------

写作要求：
1. 写出完整章节，目标约 3200 字。
2. 采用第三人称限知、过去时，严格锁定在主角 POV。
3. 按顺序完成大纲中的所有编号 beats。
4. 把 “Plants” 中列出的伏笔全部自然埋入。
5. 呈现感官细节。
6. 魔法/能力必须体现明确代价。
7. 对话必须符合人物档案。
8. 输出必须完全使用简体中文。
"""


def build_update_memory_prompt(**kwargs) -> str:
    return f"""我们刚刚完成了第 {kwargs["chapter_num"]} 章。下面是这一章的正文：

<chapter_text>
{kwargs["chapter_text"]}
</chapter_text>

下面是人物总档案（供参考）：
<characters_def>
{kwargs["characters_def"]}
</characters_def>

下面是本章写完之前，记忆文件的当前内容：
<current_char_states>
{kwargs["char_states"]}
</current_char_states>

<current_story_summary>
{kwargs["story_summary"]}
</current_story_summary>

<current_discovered_lore>
{kwargs["discovered_lore"]}
</current_discovered_lore>

请只根据本章内容更新这些记忆，并严格输出一个 JSON 对象，格式如下：

{{
  "char_states": {{
    "schema_version": 2,
    "chapter": {kwargs["chapter_num"]},
    "characters": [
      {{
        "name": "角色名",
        "last_seen_chapter": {kwargs["chapter_num"]},
        "current_location": "当前地点",
        "emotional_state": "情绪状态",
        "physical_state": "身体状态",
        "active_goal": "当前目标",
        "key_relationships": {{
          "其他角色": "关系变化"
        }},
        "open_threads": ["仍未解决的角色问题"]
      }}
    ]
  }},
  "story_summary": {{
    "schema_version": 2,
    "chapter": {kwargs["chapter_num"]},
    "recent_summary": [
      "最近几章里与当前推进最相关的事实"
    ],
    "global_summary": [
      "截至目前仍然重要的全局故事事实"
    ]
  }},
  "discovered_lore": {{
    "schema_version": 2,
    "chapter": {kwargs["chapter_num"]},
    "entries": [
      {{
        "topic": "设定主题",
        "fact": "已被正文揭示的事实",
        "first_revealed_chapter": {kwargs["chapter_num"]},
        "status": "revealed"
      }}
    ]
  }},
  "chapter_summary": {{
    "chapter": {kwargs["chapter_num"]},
    "title": "本章标题",
    "summary_points": [
      "本章最重要的推进点"
    ]
  }},
  "events": [
    {{
      "chapter": {kwargs["chapter_num"]},
      "actor": "关键角色或势力",
      "event_type": "revelation | conflict | relationship_change | location_change | lore_reveal | injury | decision",
      "summary": "这一事件到底改变了什么",
      "impact": "low | medium | high"
    }}
  ]
}}

规则：
1. 只根据本章正文更新，不要补写本章未出现的信息。
2. 如果旧记忆中的内容仍然成立，就保留它。
3. `recent_summary` 保持 6-10 条，偏最近推进。
4. `global_summary` 保持 6-12 条，偏整书仍重要的事实。
5. `discovered_lore.entries` 要去重，不要同义重复。
6. `chapter_summary.summary_points` 保持 3-6 条。
7. `events` 只记录真正改变后续故事走向的事件，保持 2-8 条。
"""

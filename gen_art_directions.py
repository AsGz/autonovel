#!/usr/bin/env python3
"""
Generate diverse art direction concepts from a novel's visual style.
Called by gen_art.py curate to produce genuinely different variants.
"""
import os
import json
import re
from pathlib import Path
from dotenv import load_dotenv

from autonovel.config import get_settings

SETTINGS = get_settings()
BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env", override=True)

WRITER_MODEL = os.environ.get("AUTONOVEL_WRITER_MODEL", "claude-sonnet-4-6")
ANTHROPIC_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
ANTHROPIC_BASE = os.environ.get("AUTONOVEL_API_BASE_URL", "https://api.anthropic.com")


def call_claude(prompt, max_tokens=3000):
    import httpx
    resp = httpx.post(
        f"{ANTHROPIC_BASE}/v1/messages",
        headers={
            "x-api-key": ANTHROPIC_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json={
            "model": WRITER_MODEL,
            "max_tokens": max_tokens,
            "temperature": 0.9,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=1800,
    )
    resp.raise_for_status()
    return resp.json()["content"][0]["text"]


def generate_directions(art_type, style, n=6, world_excerpt=""):
    """Generate N fundamentally different art direction prompts."""

    if art_type == "cover":
        task = f"""你是一位艺术总监，要为一部奇幻小说生成 {n} 个**彼此彻底不同**的封面方向。

这部小说的视觉风格简报：
  风格：{style.get('art_style', '')}
  配色：{style.get('color_palette', '')}
  气质：{style.get('mood', '')}
  参考艺术家：{style.get('reference_artists', '')}
  原始封面概念：{style.get('cover_concept', '')}

请生成 {n} 个在根本上彼此不同的封面提示词。它们应当探索不同的：
  - 抽象程度（写实 → 纯抽象）
  - 构图方式（单人物 → 风景 → 近景细节 → 文字图形化 → 象征）
  - 媒介（油画 → 木刻 → 水墨 → 数字绘画 → 拼贴 → 套色版画）
  - 主体（人物 → 物件 → 地点 → 概念 → 质感）
  - 色彩策略（全色谱 → 单色 → 限定配色 → 高反差）

不要只是在同一个概念上做表面变化。每一个方向都应该像出自不同设计师之手。

请输出一个长度为 {n} 的 JSON 数组，每个对象包含：
  "direction"：一个一词标签（如 "abstract"、"figurative"、"atmospheric"）
  "concept"：一句话描述图像概念
  "medium"：所用艺术媒介/技法
  "prompt"：完整图像生成提示词（详细、具体、2-3 句）

只输出 JSON 数组。"""

    elif art_type == "ornament":
        task = f"""你是一位书籍设计师，要为这部奇幻小说生成 {n} 个**彼此彻底不同**的章节装饰风格方向。

小说当前视觉风格：
  风格：{style.get('art_style', '')}
  章节装饰概念：{style.get('ornament_concept', '')}

请生成 {n} 个根本不同的装饰方向：
  - 从抽象几何，到具象象征，到极简线条，到细密雕刻
  - 从全书单一母题，到每章变化母题
  - 从单色，到有限色彩
  - 从写实，到纯黑白，到点刻，到木刻效果

每个 prompt 都要描述一个适合作为白页章节题头的小型居中装饰图，宽度不超过 2 英寸。

请输出一个 JSON 数组，每个对象包含：direction、concept、medium、prompt。
只输出 JSON 数组。"""

    elif art_type == "map":
        task = f"""你是一位制图师，要生成 {n} 个**彼此彻底不同**的奇幻地图风格方向。

世界地理信息：
{world_excerpt[:2000]}

视觉风格：{style.get('art_style', '')}
地图概念：{style.get('map_concept', '')}

请生成 {n} 个根本不同的地图 prompt：
  - 传统羊皮纸奇幻地图 vs 声学/科学图解 vs 鸟瞰插画
  - 带标签 vs 不带标签 vs 符号化编码
  - 全彩 vs 棕褐色 vs 黑白
  - 细节密集 vs 示意性强 vs 印象式

关键要求：每个 prompt 都必须引用以下这些具体地点：
{world_excerpt[:500]}

请输出一个 JSON 数组，每个对象包含：direction、concept、medium、prompt。
只输出 JSON 数组。"""

    elif art_type == "scene-break":
        task = f"""你是一位字体与版面设计师，要为一本书生成 {n} 个**彼此彻底不同**的场景分隔装饰方向。

视觉风格：{style.get('art_style', '')}
场景分隔概念：{style.get('scene_break_concept', '')}

每个方向都应该是一个小型横向装饰元素，可以参考印刷装饰、花饰、符号件。
有的可以抽象，有的可以象征，有的极简，有的繁复。

请输出一个 JSON 数组，每个对象包含：direction、concept、medium、prompt。
只输出 JSON 数组。"""

    else:
        raise ValueError(f"Unknown art type: {art_type}")

    result = call_claude(task)
    text = result.strip()
    if text.startswith("```"):
        text = re.sub(r'^```\w*\n?', '', text)
        text = re.sub(r'\n?```$', '', text)

    return json.loads(text)


if __name__ == "__main__":
    import sys
    style_file = BASE_DIR / "art" / "visual_style.json"
    if not style_file.exists():
        print("Run gen_art.py style first")
        sys.exit(1)
    style = json.loads(style_file.read_text())
    
    art_type = sys.argv[1] if len(sys.argv) > 1 else "cover"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    
    world = ""
    if SETTINGS.world_path.exists():
        world = SETTINGS.world_path.read_text()[:3000]
    
    directions = generate_directions(art_type, style, n, world)
    for i, d in enumerate(directions, 1):
        print(f"\n--- Direction {i}: {d['direction'].upper()} ---")
        print(f"  Concept: {d['concept']}")
        print(f"  Medium:  {d['medium']}")
        print(f"  Prompt:  {d['prompt'][:150]}...")

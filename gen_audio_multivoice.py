#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多角色有声书自动生成脚本
1. 使用大模型将章节 Markdown 提取为多角色对话剧本 (JSON)
2. 使用 edge-tts 根据剧本角色分配不同的音色生成音频
"""

import os
import sys
import json
import asyncio
import time
import argparse
import re
import httpx
from dotenv import load_dotenv

from autonovel.config import get_settings

def check_installation():
    try:
        import edge_tts
        return True
    except ImportError:
        print("❌ edge-tts 未安装，请运行: uv pip install edge-tts")
        return False

if not check_installation():
    sys.exit(1)

import edge_tts

SETTINGS = get_settings()
load_dotenv()

API_KEY = os.getenv("ANTHROPIC_API_KEY")
API_BASE = os.getenv("AUTONOVEL_API_BASE_URL", "https://api.anthropic.com")
MODEL = os.getenv("AUTONOVEL_WRITER_MODEL", "claude-3-5-sonnet-20241022")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHAPTERS_DIR = str(SETTINGS.chapters_dir)
OUTPUT_DIR = str(SETTINGS.audiobook_dir)
SCRIPTS_DIR = os.path.join(OUTPUT_DIR, "scripts")

# ===================== 角色音色 & 基础语气 =====================
VOICES = {
    "旁白": "zh-CN-YunyangNeural",      # 稳重男声旁白
    "林小舟": "zh-CN-YunxiNeural",       # 活泼男孩
    "大宇": "zh-CN-YunjianNeural",       # 清朗男孩
    "林佳佳": "zh-CN-XiaoxuanNeural",    # 活泼女孩
    "奶奶": "zh-CN-XiaomoNeural",        # 温柔/成熟女性
    "帝江": "zh-CN-XiaoyiNeural",        # 可爱童声/小精灵
    "驳": "zh-CN-YunzeNeural",           # 稳重低沉男声 (神兽)
    "旋龟": "zh-CN-YunjianNeural",       # 憨厚男声
    "夫诸": "zh-CN-XiaozhenNeural",      # 温柔女声/中性 (神兽)
    "魏董": "zh-CN-YunfengNeural",       # 冷酷/低沉反派男声
    "王队": "zh-CN-YunfengNeural",       # 保安队长
    "默认": "zh-CN-YunyangNeural"        # 兜底声音
}

ROLE_CONFIG = {
    "旁白":    {"rate": "-5%",  "pitch": "+0Hz",  "volume": "+0%"},
    "林小舟":  {"rate": "+5%",  "pitch": "+5Hz",  "volume": "+5%"},
    "大宇":    {"rate": "+10%", "pitch": "+5Hz",  "volume": "+5%"},
    "林佳佳":  {"rate": "+10%", "pitch": "+10Hz", "volume": "+5%"},
    "奶奶":    {"rate": "-10%", "pitch": "-10Hz", "volume": "+0%"},
    "默认":    {"rate": "+0%",  "pitch": "+0Hz",  "volume": "+0%"},
}

MAX_RETRY = 3
REQUEST_INTERVAL = 1.5

# ===================== LLM 解析提取剧本 =====================
def call_llm(prompt, max_tokens=8000):
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    # 兼容 LiteLLM / OpenAI 的接口格式
    payload = {
        "model": MODEL,
        "max_tokens": max_tokens,
        "temperature": 0.1,
        "messages": [
            {"role": "system", "content": "你是一名有声书脚本提取器。只输出合法的 JSON 数组，不要 Markdown 代码块，不要任何额外文字。输出内容必须全部使用简体中文。"},
            {"role": "user", "content": prompt}
        ]
    }
    
    resp = httpx.post(
        f"{API_BASE}/chat/completions",
        headers=headers,
        json=payload,
        timeout=1800
    )
    
    if resp.status_code == 404:
        # Fallback to anthropic endpoint if using Anthropic directly
        headers = {
            "x-api-key": API_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": MODEL,
            "max_tokens": max_tokens,
            "temperature": 0.1,
            "system": "你是一名有声书脚本提取器。只输出合法的 JSON 数组，不要任何额外文字。",
            "messages": [
                {"role": "user", "content": prompt}
            ]
        }
        resp = httpx.post(
            f"{API_BASE}/v1/messages",
            headers=headers,
            json=payload,
            timeout=1800
        )
        
    resp.raise_for_status()
    data = resp.json()
    if "choices" in data:
        return data["choices"][0]["message"]["content"]
    elif "content" in data:
        return data["content"][0]["text"]
    else:
        raise ValueError(f"Unknown API response format: {data}")

def extract_script_from_chapter(chapter_text):
    prompt = f"""
请将以下小说章节文本转换为有声书的多角色剧本格式。
你需要逐句或逐段分析，区分“旁白”和“具体角色”的台词。

【规则要求】：
1. 如果是人物说话的对话，请将 "role" 设置为说话人的名字（如 "林小舟", "奶奶", "大宇", "帝江", "驳", "魏董" 等）。将说话内容放在 "text" 中（注意：**一定要去掉双引号/单引号**）。
2. 如果是动作描写、环境描写或心理活动，请将 "role" 设置为 "旁白"。
3. 请为每段推断一个情感 "emotion"，可选项为："neutral" (中性), "cheerful" (欢快), "sad" (悲伤), "angry" (愤怒), "fearful" (恐惧), "disgusted" (厌恶), "friendly" (友好)。
4. 提取的内容必须完整覆盖原文本，不要删减或篡改任何情节。如果一段话既有旁白又有对话，请拆分成两个 JSON 对象。

返回格式必须是纯净的 JSON 数组，例如：
[
  {{"role": "旁白", "text": "林小舟的手指紧紧攥着裤缝，掌心已经被汗浸湿。", "emotion": "fearful"}},
  {{"role": "班主任", "text": "小舟，你来试试吧。", "emotion": "friendly"}},
  {{"role": "旁白", "text": "他站起来的时候，椅子腿刮过地板发出刺耳的声音。", "emotion": "neutral"}}
]

以下是小说文本：
{chapter_text}
"""
    print("⏳ 正在请求大模型提取多角色剧本（这可能需要几分钟，请耐心等待）...")
    response_text = call_llm(prompt)
    
    response_text = response_text.strip()
    if response_text.startswith("```"):
        response_text = re.sub(r'^```(?:json)?\n?', '', response_text)
        response_text = re.sub(r'\n?```$', '', response_text)
    
    try:
        # 清理常见的 JSON 语法错误，特别是多出/缺失逗号、引号问题
        # 1. 移除最后一行大括号后的尾随逗号 (如果有)
        response_text = re.sub(r'\},[\s\n]*\]', '}]', response_text)
        # 2. 尝试修复带引号的尾随问题，比如 `"text": "...", "emotion": "..."` 结构里多了额外的双引号
        response_text = response_text.replace('", "emotion":', '", "emotion":')
        
        script_data = json.loads(response_text)
        return script_data
    except json.JSONDecodeError as e:
        print("❌ 大模型返回的 JSON 解析失败，尝试强制修复...")
        
        # 使用正则表达式强制提取所有的 role, text, emotion，忽略外层的格式错误
        pattern = r'"role"\s*:\s*"([^"]+)"\s*,\s*"text"\s*:\s*"([^"]+)"\s*,\s*"emotion"\s*:\s*"([^"]+)"'
        matches = re.findall(pattern, response_text.replace('\n', ' '))
        
        if matches:
            script_data = [{"role": r, "text": t, "emotion": e} for r, t, e in matches]
            print(f"✅ 强制修复成功，提取了 {len(script_data)} 句台词。")
            return script_data
        else:
            print("❌ 强制修复也失败了，原文如下：")
            print(response_text)
            raise e

# ===================== TTS 语音生成 =====================
async def generate_with_retry(text, voice, rate, pitch, volume, emotion):
    for attempt in range(MAX_RETRY):
        try:
            # 简单的情感参数模拟
            def parse_val(v, unit):
                v = v.strip()
                return int(v.replace('+', '').replace(unit, '')) if v.replace('+', '').replace('-', '').replace(unit, '').isdigit() else 0
                
            hz_val = parse_val(pitch, 'Hz') if 'Hz' in pitch else 0
            rate_val = parse_val(rate, '%') if '%' in rate else 0
            
            # 降低音调和语速的调节幅度，避免电音和机械感过重
            if emotion == "cheerful":
                hz_val += 8; rate_val += 8
            elif emotion == "sad":
                hz_val -= 8; rate_val -= 12
            elif emotion == "fearful":
                hz_val += 10; rate_val += 12
            elif emotion == "angry":
                # 愤怒时音调稍微压低（更有压迫感），语速加快
                hz_val -= 5; rate_val += 15
            elif emotion == "friendly":
                hz_val += 3; rate_val += 0
                
            adjusted_pitch = f"{'+' if hz_val >= 0 else ''}{hz_val}Hz"
            adjusted_rate = f"{'+' if rate_val >= 0 else ''}{rate_val}%"
            
            tts = edge_tts.Communicate(
                text=text,
                voice=voice,
                rate=adjusted_rate,
                pitch=adjusted_pitch,
                volume=volume
            )
            temp_file = f"tmp_{int(time.time()*1000)}.mp3"
            await tts.save(temp_file)
            return temp_file
        except Exception as e:
            if attempt == MAX_RETRY - 1:
                raise e
            print(f"⚠️ 生成失败，第{attempt+1}次重试... ({e})")
            await asyncio.sleep(2)

async def process_script_to_audio(script_data, output_file):
    audio_parts = []
    print(f"▶️ 开始多角色语音合成，共 {len(script_data)} 句台词")

    for idx, line in enumerate(script_data):
        role = line.get("role", "旁白")
        text = line.get("text", "").strip()
        emotion = line.get("emotion", "neutral")
        
        # 旁白始终保持沉稳客观的语气，不受大模型提取的 emotion 干扰
        if role == "旁白":
            emotion = "neutral"
            
        if not text:
            continue
            
        voice = VOICES.get(role, VOICES["默认"])
        cfg = ROLE_CONFIG.get(role, ROLE_CONFIG["默认"])
        
        print(f"  [{idx+1}/{len(script_data)}] 🎭 {emotion} | [{role}]：{text[:30]}...")
        
        tmp_file = await generate_with_retry(
            text=text,
            voice=voice,
            rate=cfg["rate"],
            pitch=cfg["pitch"],
            volume=cfg["volume"],
            emotion=emotion
        )
        
        with open(tmp_file, "rb") as f:
            audio_parts.append(f.read())
        os.remove(tmp_file)
        
        if idx < len(script_data) - 1:
            await asyncio.sleep(REQUEST_INTERVAL)

    with open(output_file, "wb") as f:
        for part in audio_parts:
            f.write(part)
            
    print(f"✅ 多角色语音合成完成！保存至: {output_file}\n")

# ===================== 主流程 =====================
async def run_chapter(chapter_num):
    filename = f"ch_{chapter_num:02d}.md"
    filepath = os.path.join(CHAPTERS_DIR, filename)
    if not os.path.exists(filepath):
        print(f"❌ 找不到章节文件: {filepath}")
        return

    script_filename = f"ch_{chapter_num:02d}_script.json"
    script_filepath = os.path.join(SCRIPTS_DIR, script_filename)
    
    out_filename = f"ch_{chapter_num:02d}_multivoice.mp3"
    out_filepath = os.path.join(OUTPUT_DIR, out_filename)
    
    if os.path.exists(out_filepath):
        print(f"⏭️ {out_filename} 已存在，跳过。")
        return

    # 1. 获取剧本 (优先从本地读取，如果没有则调用 LLM 提取)
    if os.path.exists(script_filepath):
        print(f"📖 找到本地剧本缓存: {script_filename}")
        with open(script_filepath, "r", encoding="utf-8") as f:
            script_data = json.load(f)
    else:
        with open(filepath, "r", encoding="utf-8") as f:
            text = f.read().strip()
        if not text:
            print(f"⚠️ {filename} 内容为空，跳过。")
            return
            
        # 提取并移除原文章节标题，避免大模型混淆
        first_line = text.split('\n')[0].strip()
        chapter_title = "未知章节"
        if first_line.startswith("### "):
            chapter_title = first_line.replace("### ", "")
            # 从正文中移除这行标题
            text = "\n".join(text.split('\n')[1:]).strip()
            
        print(f"🧠 开始为 {filename} 提取多角色剧本...")
        script_data = extract_script_from_chapter(text)
        
        # 强行在剧本最前面插入“书名+章节名”的播报
        intro_script = {
            "role": "旁白",
            "text": f"《听懂神兽语言的那个夏天》，{chapter_title}。",
            "emotion": "friendly"
        }
        script_data.insert(0, intro_script)
        
        # 保存剧本以备后续重试或手动调整
        with open(script_filepath, "w", encoding="utf-8") as f:
            json.dump(script_data, f, ensure_ascii=False, indent=2)
        print(f"💾 剧本已保存至: {script_filepath}")

    # 2. 生成音频
    await process_script_to_audio(script_data, out_filepath)

async def main():
    parser = argparse.ArgumentParser(description="多角色有声书生成器")
    parser.add_argument("--chapter", type=str, default="all", help="指定章节号(例如 1), 或 'all' 生成全部")
    args = parser.parse_args()

    print("🚀 启动《听懂神兽语言的那个夏天》多角色有声书生成...")
    print("==========================================")
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(SCRIPTS_DIR, exist_ok=True)
    
    if args.chapter.lower() == "all":
        for i in range(1, 100):
            filepath = os.path.join(CHAPTERS_DIR, f"ch_{i:02d}.md")
            if os.path.exists(filepath):
                await run_chapter(i)
    else:
        try:
            c = int(args.chapter)
            await run_chapter(c)
        except ValueError:
            print("❌ --chapter 参数必须是数字或 'all'")

    print("==========================================")
    print("🎉 任务执行完毕！")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⚠️ 用户中断，停止生成...")
    except Exception as e:
        print(f"\n❌ 生成过程中出现错误: {e}")

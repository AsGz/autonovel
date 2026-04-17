#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成小说各章节的单人演播语音文件 (MP3)
使用 edge-tts，支持防限流和重试机制，并通过标点符号和参数微调来增强代入感。
"""

import os
import asyncio
import time
import sys
import re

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

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHAPTERS_DIR = os.path.join(BASE_DIR, "chapters")
OUTPUT_DIR = os.path.join(BASE_DIR, "audiobook")

# === 演播级语音配置 ===
# 推荐男声演播：zh-CN-YunyangNeural (沉稳大叔), zh-CN-YunxiNeural (清朗阳光)
# 推荐女声演播：zh-CN-XiaoyiNeural (温柔讲故事), zh-CN-XiaoxuanNeural (活泼生动)
VOICE = "zh-CN-YunyangNeural"  
RATE = "-5%"      # 稍微放慢语速，适合娓娓道来讲故事
PITCH = "+0Hz"    # 保持原声沉稳度
VOLUME = "-10%"   # 稍微降低全局音量，防止大声嘶喊或情绪激动时产生“炸音/破音”

MAX_RETRY = 3
REQUEST_INTERVAL = 1.5

async def generate_with_retry(text, voice, rate, pitch, volume):
    for attempt in range(MAX_RETRY):
        try:
            tts = edge_tts.Communicate(
                text=text,
                voice=voice,
                rate=rate,
                pitch=pitch,
                volume=volume
            )
            temp_file = f"tmp_audio_{int(time.time()*1000)}.mp3"
            await tts.save(temp_file)
            return temp_file
        except Exception as e:
            if attempt == MAX_RETRY - 1:
                raise e
            print(f"⚠️ 生成失败，第{attempt+1}次重试... 错误: {e}")
            await asyncio.sleep(2)

def enhance_text_for_audio(text):
    """
    通过调整标点符号和格式，引导 TTS 引擎产生更有代入感的情绪和停顿。
    同时避免过度生硬的标点组合导致“炸音”或电音。
    """
    # 1. 将英文标点替换为中文标点，确保 TTS 正确断句
    text = text.replace(',', '，').replace('!', '！').replace('?', '？')
    
    # 2. 避免之前强行插入的破折号（——“ 或 ，——“）导致机器解析混乱产生电流声/炸音
    
    # 3. 把过长的省略号规范化，防止引擎拖长音过度导致失真或破音
    text = text.replace('。。。', '……')
    text = re.sub(r'……+', '……', text)
    
    return text

async def process_chapter(chapter_file, output_file, chapter_num):
    with open(chapter_file, 'r', encoding='utf-8') as f:
        text = f.read().strip()
        
    if not text:
        print(f"⚠️ {os.path.basename(chapter_file)} 内容为空，跳过。")
        return

    audio_parts = []
    
    # 提取并重构章节标题为适合播报的格式
    first_line = text.split('\n')[0].strip()
    chapter_title = "未知章节"
    if first_line.startswith("### "):
        chapter_title = first_line.replace("### ", "")
        # 从正文中移除这行 Markdown 标题
        text = "\n".join(text.split('\n')[1:]).strip()
        
    # 为了防止文件名中含有非法英文字符（如英文冒号），只替换英文冒号，保留中文冒号“：”
    safe_title = chapter_title.replace(":", "-").replace(" ", "")
    
    # 重新组装输出文件名为 `第一章：xxx.mp3` 的格式
    output_dir = os.path.dirname(output_file)
    output_file = os.path.join(output_dir, f"{safe_title}.mp3")
    
    if os.path.exists(output_file):
        print(f"⏭️ {os.path.basename(output_file)} 已存在，跳过。")
        return
    
    print(f"▶️ 开始生成: {chapter_title} (从 {os.path.basename(chapter_file)})")

    # 1. 强行插入带停顿的开场播报 (省略号能制造出完美的开场留白感)
    slogan = "倾听万物之声，探寻山海之秘。欢迎收听，懒爸爸，出品的有声小说"
    intro_text = f"{slogan}………… 《听懂神兽语言的那个夏天》………… {chapter_title}。"
    print(f"  [0/X] 🎙️ 录制开场白: {intro_text}")
    
    tmp_intro = await generate_with_retry(
        text=intro_text,
        voice=VOICE,
        rate="-10%",  # 开场白用极慢的语速
        pitch=PITCH,
        volume=VOLUME
    )
    with open(tmp_intro, "rb") as f:
        audio_parts.append(f.read())
    os.remove(tmp_intro)
    
    # 按段落拆分正文
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip() and p.strip() != '---']

    for idx, para in enumerate(paragraphs):
        # 清理 Markdown 标记，避免读出星号或井号
        clean_para = para.replace('#', '').replace('*', '').replace('_', '').strip()
        
        # 避免传入纯空白或只包含引号、标点等无效内容导致 edge-tts 报错
        if not clean_para or not re.search(r'[a-zA-Z0-9\u4e00-\u9fa5]', clean_para):
            continue
            
        # 调用文本情感与停顿增强函数
        enhanced_para = enhance_text_for_audio(clean_para)
            
        print(f"  [{idx+1}/{len(paragraphs)}] 🎙️ 录制中: {enhanced_para[:25]}...")
        
        tmp_file = await generate_with_retry(
            text=enhanced_para,
            voice=VOICE,
            rate=RATE,
            pitch=PITCH,
            volume=VOLUME
        )
        
        with open(tmp_file, "rb") as f:
            audio_parts.append(f.read())
        os.remove(tmp_file)
        
        # 段落与段落之间增加一个防限流的睡眠时间，这不仅是防限流，
        # 在实际合成音频时，这并没有增加音频的空白，
        # 要想增加段落间的音频空白，可以在每次生成完毕后，混入一段静音，
        # 或者最简单的方法：在段落末尾强制加一个“……”。
        if idx < len(paragraphs) - 1:
            await asyncio.sleep(REQUEST_INTERVAL)

    # 判断是否为最后一章
    next_chapter_file = os.path.join(CHAPTERS_DIR, f"ch_{chapter_num+1:02d}.md")
    is_last_chapter = not os.path.exists(next_chapter_file)

    if not is_last_chapter:
        # 在所有段落录制完毕后，加上一个结束语/钩子
        # 替换掉传统的“且听下回分解”，改为更契合《山海经》都市奇幻氛围的悬念钩子
        outro_text = "这一个夏天的秘密还未讲完。神兽的低语，我们下集……接着倾听…………"
        print(f"  [结尾] 🎙️ 录制结束语: {outro_text}")
        tmp_outro = await generate_with_retry(
            text=outro_text,
            voice=VOICE,
            rate="-10%",  # 结尾稍微放慢，增加悬念感
            pitch=PITCH,
            volume=VOLUME
        )
        with open(tmp_outro, "rb") as f:
            audio_parts.append(f.read())
        os.remove(tmp_outro)
    else:
        # 最后一章的大结局谢幕
        outro_text = "这个夏天的故事，就讲到这里。感谢你的倾听，我们有缘再见。"
        print(f"  [结尾] 🎙️ 录制全书结束语: {outro_text}")
        tmp_outro = await generate_with_retry(
            text=outro_text,
            voice=VOICE,
            rate="-15%",  # 大结局放得更慢
            pitch=PITCH,
            volume=VOLUME
        )
        with open(tmp_outro, "rb") as f:
            audio_parts.append(f.read())
        os.remove(tmp_outro)

    # 合并成一章的音频
    with open(output_file, "wb") as f:
        for part in audio_parts:
            f.write(part)
            
    print(f"✅ {os.path.basename(chapter_file)} 语音生成完成！保存至: {output_file}\n")

async def main():
    import argparse
    parser = argparse.ArgumentParser(description="单人演播有声书生成器")
    parser.add_argument("--chapter", type=str, default="all", help="指定章节号(例如 1), 或 'all' 生成全部")
    args = parser.parse_args()

    print("🚀 启动《听懂神兽语言的那个夏天》单人演播有声书全自动生成...")
    print("==========================================")
    
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        print(f"📁 创建有声书目录: {OUTPUT_DIR}")
        
    if args.chapter.lower() == "all":
        for i in range(1, 100):
            filename = f"ch_{i:02d}.md"
            filepath = os.path.join(CHAPTERS_DIR, filename)
            if not os.path.exists(filepath):
                continue
                
            # output_file 这里先随便传一个作为占位符，真正的命名在 process_chapter 里面基于标题重置
            out_filepath = os.path.join(OUTPUT_DIR, f"ch_{i:02d}_temp.mp3")
                
            await process_chapter(filepath, out_filepath, i)
    else:
        try:
            c = int(args.chapter)
            filename = f"ch_{c:02d}.md"
            filepath = os.path.join(CHAPTERS_DIR, filename)
            if os.path.exists(filepath):
                out_filepath = os.path.join(OUTPUT_DIR, f"ch_{c:02d}_temp.mp3")
                await process_chapter(filepath, out_filepath, c)
            else:
                 print(f"❌ 找不到章节文件: {filepath}")
        except ValueError:
            print("❌ --chapter 参数必须是数字或 'all'")
        
    print("==========================================")
    print("🎉 所有任务执行完毕！")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⚠️ 用户中断，停止生成...")
    except Exception as e:
        print(f"\n❌ 生成过程中出现错误: {e}")

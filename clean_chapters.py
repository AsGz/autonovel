import os
import re

BASE_DIR = "/Users/qingping.zhang/AIDemo/autonovel"
chapters_dir = os.path.join(BASE_DIR, "chapters")
manuscript_path = os.path.join(BASE_DIR, "manuscript.md")

all_chapters = []

for i in range(1, 100):
    filename = f"ch_{i:02d}.md"
    filepath = os.path.join(chapters_dir, filename)
    if not os.path.exists(filepath):
        continue
        
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    
    # 1. Truncate at "#### 植入元素"
    idx = content.find("#### 植入元素")
    if idx != -1:
        content = content[:idx]
        
    # 2. Truncate at "#### 结尾" or "#### 结尾衔接"
    match = re.search(r'^####\s+结尾.*$', content, flags=re.MULTILINE)
    if match:
        content = content[:match.start()]
        
    # 3. Strip all remaining `#### ` headers (like 场景一, 植入：驳的恢复, 反击正式开始)
    content = re.sub(r'^####\s+.*$\n?', '', content, flags=re.MULTILINE)
    
    # 4. Clean up multiple blank lines and hanging `---` at the end
    content = re.sub(r'\n{3,}', '\n\n', content)
    content = re.sub(r'\n*---\s*\n*$', '\n', content)
    content = content.strip() + '\n'
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
        
    all_chapters.append(content)

# Rebuild manuscript.md
with open(manuscript_path, "w", encoding="utf-8") as f:
    f.write("\n\n".join(all_chapters))

print("Cleanup and manuscript rebuild complete.")

import re

with open("run_pipeline.py", "r") as f:
    content = f.read()

new_section = """        # 1. Generate planning documents
        step("Generating world bible...")
        res_world = uv_run("gen_world.py", timeout=1800)
        if res_world.returncode == 0: (BASE_DIR / "world.md").write_text(res_world.stdout)

        step("Generating characters...")
        res_char = uv_run("gen_characters.py", timeout=1800)
        if res_char.returncode == 0: (BASE_DIR / "characters.md").write_text(res_char.stdout)

        step("Generating outline...")
        res_out = uv_run("gen_outline.py", timeout=1800)
        if res_out.returncode == 0: (BASE_DIR / "outline.md").write_text(res_out.stdout)

        step("Generating canon...")
        res_can = uv_run("gen_canon.py", timeout=1800)
        if res_can.returncode == 0: (BASE_DIR / "canon.md").write_text(res_can.stdout)

        step("Running voice fingerprint...")
        uv_run("voice_fingerprint.py", timeout=1800)"""

old_section = """        # 1. Generate planning documents
        step("Generating world bible...")
        uv_run("gen_world.py", timeout=1800)

        step("Generating characters...")
        uv_run("gen_characters.py", timeout=1800)

        step("Generating outline (part 1)...")
        uv_run("gen_outline.py", timeout=1800)

        step("Generating outline (part 2 \u2014 foreshadowing)...")
        uv_run("gen_outline_part2.py", timeout=1800)

        step("Generating canon...")
        uv_run("gen_canon.py", timeout=1800)

        step("Running voice fingerprint...")
        uv_run("voice_fingerprint.py", timeout=1800)"""

content = content.replace(old_section, new_section)
with open("run_pipeline.py", "w") as f:
    f.write(content)

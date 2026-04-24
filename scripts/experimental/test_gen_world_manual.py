import subprocess
try:
    result = subprocess.run(
        "uv run python gen_world.py", 
        shell=True, capture_output=True, text=True, timeout=60
    )
    print("STDOUT:", result.stdout)
    print("STDERR:", result.stderr)
except Exception as e:
    print("ERROR:", e)

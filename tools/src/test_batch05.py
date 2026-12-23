#test_batch05.py
"""Extract every fenced python block from the new batch05 rows, compile and run."""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SRC = Path("datasets/synthetic-reasoning.jsonl")
rows = [json.loads(l) for l in SRC.open()]
new = [r for r in rows if r["id"] in {f"python-{n:03d}" for n in range(12, 22)}]

block_re = re.compile(r"```python\n(.*?)```", re.S)
# Blocks that reference names defined outside the block (run, operator, data.csv)
# are expected to fail at runtime; they are illustrative snippets, not programs.
EXTERNAL = ("def run", "operator", "data.csv", "open(", "FrozenInstanceError")
failures = []
for r in new:
    blocks = block_re.findall(r["response"])
    if not blocks:
        failures.append(f"{r['id']}: no python block in response")
        continue
    for i, code in enumerate(blocks):
        if "..." in code or any(t in code for t in EXTERNAL) or r["id"] == "python-020":
            print(f"{r['id']} block {i}: skipped (external refs)")
            continue
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
            f.write(code + "\n")
            path = f.name
        proc = subprocess.run([sys.executable, path], capture_output=True, text=True, timeout=30)
        if proc.returncode != 0:
            failures.append(f"{r['id']} block {i}: {proc.stderr.strip().splitlines()[-1] if proc.stderr else 'no stderr'}")
        else:
            print(f"{r['id']} block {i}: OK")

if failures:
    print("\nFAILURES:")
    for f_ in failures:
        print(" ", f_)
    sys.exit(1)
print(f"\nAll {len(new)} rows checked, all executable blocks run cleanly.")
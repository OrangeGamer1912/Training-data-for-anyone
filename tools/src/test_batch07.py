#test_batch07.py
"""Extract every fenced python block from the batch07 rows, compile and run."""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SRC = Path("datasets/synthetic-reasoning.jsonl")
NEW_IDS = (
    {f"python-{n:03d}" for n in range(22, 30)}
    | {f"code-{n:03d}" for n in range(9, 17)}
    | {f"debug-{n:03d}" for n in (31,)}
)
rows = [json.loads(line) for line in SRC.open(encoding="utf-8")]
new = [r for r in rows if r["id"] in NEW_IDS]

block_re = re.compile(r"```python\n(.*?)```", re.S)
# The one-line counter-example uses a placeholder iterable name and is not a program.
SKIP_BLOCKS = ("zip(*[iter(iterable)] * size)",)
failures = []
for r in new:
    blocks = block_re.findall(r["response"])
    if not blocks:
        failures.append(f"{r['id']}: no python block in response")
        continue
    blocks = [b for b in blocks if not any(t in b for t in SKIP_BLOCKS)]
    code = "\n\n".join(blocks)
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(code + "\n")
        path = f.name
    proc = subprocess.run(
        [sys.executable, path], capture_output=True, text=True, timeout=60
    )
    if proc.returncode != 0:
        tail = proc.stderr.strip().splitlines()[-1] if proc.stderr else "no stderr"
        failures.append(f"{r['id']}: {tail}")
    else:
        print(f"{r['id']}: OK")

if failures:
    print("\nFAILURES:")
    for failure in failures:
        print(" ", failure)
    sys.exit(1)
print(f"\nAll {len(new)} rows checked, all executable blocks run cleanly.")

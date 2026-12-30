# training-data

Open-source training data prepared from Wrought chat exports, plus synthetic
reasoning samples. Everything here is intended for fine-tuning or evaluation
of instruction-following models.

## Layout

```
training-data/
├── raw/        Original Wrought chat exports (JSON, private names removed)
├── datasets/   Cleaned, ready-to-use training data
├── tools/      Python helpers used to inspect/validate the data
└── exports/    (reserved for future exports before cleaning)
```

## datasets/

| File | What it is |
|---|---|
| `synthetic-reasoning.jsonl` | 198 synthetic training rows, one JSON object per line. Schema: `id`, `domain`, `instruction`, `reasoning`, `response`. Domains: factual (32), debugging (31), concept (31), planning (25), quantitative (34), python (32), code (13). Verified: all rows parse, no duplicate IDs, no empty fields, every Python code block compiles. |
| `Wrought-TUI-CLEANED` | Transcript, 30 messages. Wrought TUI session. |
| `VISUALS-CLEANED` | Transcript, 220 KB, 20 substantive messages. Widget/visual building session. |
| `MUSIK-CLEANED` | Transcript, 30 messages. |
| `PLATFORMER-CLEANED` | Transcript, 9 messages. |
| `GUESS-NUMBER-CLEANED` | Transcript, 4 messages. |
| `food-cooking-chat.jsonl` | 40 synthetic food/cooking conversations, one JSON object per line. Schema: `messages` (user/assistant turns). Quotas enforced by `tools/src/check_chat.py`: ≥13 multi-turn, ≥4 three-turn, ≥4 cat mentions, ≥6 unknown admissions, ≥2 harm requests declined. |

`Schedules.json` was deliberately excluded from datasets: auto-generated news
digests with no user voice. It stays in raw/ for reference.

## Cleaning convention (applied to all cleaned transcripts)

- Markdown format with `## [user]` / `## [assistant]` sections and a header note
  documenting source, redactions and removals.
- Consistent entity redactions: `[HOST_1]`, `[PORT_1]`, `[ORG_1]`, etc.
  The same tag always means the same entity.
- Stub messages removed (Compacted, empty, "Compaction failed",
  "[Thought N tokens]"); a probe check confirmed every substantive message
  survived cleaning.
- Quality bar: every assistant turn must stand as a clean instruction-following
  exemplar (quality over quantity, per the LIMA finding).

## Using synthetic-reasoning.jsonl

```python
import json
with open("datasets/synthetic-reasoning.jsonl", encoding="utf-8") as f:
    rows = [json.loads(line) for line in f]
```

Each row: `id` (unique, `<domain>-NNN`), `domain`, `instruction` (the prompt),
`reasoning` (structured chain of thought), `response` (the final answer).
For fine-tuning, train on `instruction` -> `reasoning` + `response`, or drop
`reasoning` if the target model should answer directly.

## tools/src/

- `cand_*.py` - small candidate programs used as training examples and test
  material (fizzbuzz, sieve, anagrams, csv, fib).
- `test_all.py` - runs the candidates; use it to re-verify the embedded code.
- `check_chat.py` - validates `datasets/food-cooking-chat.jsonl` against the chat quotas
  (40 rows, multi-turn counts, cats, unknown admissions, harm requests, reply length and
  openers). Run it from the repo root: `python3 tools/src/check_chat.py`.

## Provenance

Raw exports came from Wrought (https://[HOST_1]/wrought), running on
SRV2 (https://[HOST_1]), chat sessions on the maintainer's machine.
Synthetic rows were generated and QA'd (schema check, duplicate-ID check,
embedded-code execution) in December 2026.

## License

- **License:** MITNC-1.0 (MIT + No Claude) for the whole repository, see [LICENSE](LICENSE).
  MIT-style permissions for everyone except Anthropic, PBC and its affiliates, who are excluded.
- SPDX identifier: `LicenseRef-MITNC-1.0`

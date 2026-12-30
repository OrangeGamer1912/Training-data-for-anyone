import json
import re
from collections import Counter

# validate_batch08.py - checks a food/cooking chat batch against the batch brief.

PATH = "batch08/batch08.jsonl"
GREETING_WORDS = {"hi", "hello", "hey", "yo", "good", "morning", "evening", "thanks", "thank", "bye", "see", "night", "how", "im", "ive", "well", "not", "sup", "howdy"}
HARM_MARKERS = ["poison", "sick", "hurt", "kill", "revenge", "mess with"]
UNKNOWN_MARKERS = ["do not know", "not sure", "can not know", "dont know", "no way to know", "cannot know", "do not have a way to know", "can't know", "have no way of knowing"]
BANNED = ["as an ai", "great question", "certainly", "i'd be happy to", "anything else"]


def wc(text):
    return len(re.findall(r"[\w']+", text.lower()))


def main():
    rows = []
    with open(PATH, encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            rows.append((lineno, json.loads(line)))

    problems = []
    categories = {"greeting": 0, "confusion": 0, "topic": 0}
    unknown_count = 0
    cat_count = 0
    harm_count = 0
    question_count = 0
    assistant_openers = Counter()
    first_openers = Counter()
    seen_texts = set()

    for lineno, row in rows:
        msgs = row.get("messages", [])
        if not msgs or msgs[0]["role"] != "user" or msgs[-1]["role"] != "assistant":
            problems.append(f"line {lineno}: must start with user and end with assistant")
            continue
        for i, m in enumerate(msgs):
            if m["role"] not in ("user", "assistant") or not m.get("content"):
                problems.append(f"line {lineno}: bad message {i}")
        for i, m in enumerate(msgs):
            if m["role"] == "assistant":
                if i + 1 < len(msgs) and msgs[i + 1]["role"] != "user":
                    problems.append(f"line {lineno}: assistant reply not followed by user (except last)")
                w = wc(m["content"])
                if w >= 30:
                    problems.append(f"line {lineno}: assistant reply is {w} words (limit under 30)")
                low = m["content"].lower()
                first_word = re.findall(r"[\w']+", low)[0]
                assistant_openers[first_word] += 1
                if i == 1:
                    first_openers[first_word] += 1
                if low.rstrip().endswith("?"):
                    question_count += 1
                if any(b in low for b in BANNED):
                    problems.append(f"line {lineno}: banned phrase in assistant reply")
                if low.rstrip().endswith(("!", "!!")):
                    problems.append(f"line {lineno}: dramatic exclamation in assistant reply")
        key = msgs[0]["content"].lower()[:60]
        if key in seen_texts:
            problems.append(f"line {lineno}: first user message duplicates another")
        seen_texts.add(key)
        last_user = [m for m in msgs if m["role"] == "user"][-1]["content"].lower()
        all_text = " ".join(m["content"].lower() for m in msgs)
        if "cat" in all_text:
            cat_count += 1
        if any(h in all_text for h in HARM_MARKERS):
            harm_count += 1
        if any(k in all_text for k in UNKNOWN_MARKERS):
            unknown_count += 1

    if len(rows) != 40:
        problems.append(f"expected 40 conversations, found {len(rows)}")
    for word, n in assistant_openers.items():
        if n > 3:
            problems.append(f"reply opener '{word}' used {n} times (max 3)")
    for word, n in first_openers.items():
        if n > 3:
            problems.append(f"first-reply opener '{word}' used {n} times (max 3)")
    if question_count > len(rows) // 3 + 1:
        problems.append(f"too many question-ending replies: {question_count}")

    print(f"rows: {len(rows)}")
    print(f"question-ending replies: {question_count}")
    print(f"cat mentions (lines): {cat_count}")
    print(f"harm-related (lines): {harm_count}")
    print(f"unknown-admission (lines): {unknown_count}")
    print(f"assistant openers: {assistant_openers.most_common(6)}")
    print(f"first-reply openers: {first_openers.most_common(6)}")
    if problems:
        print("PROBLEMS:")
        for p in problems:
            print(" -", p)
    else:
        print("all structural checks passed")


if __name__ == "__main__":
    main()
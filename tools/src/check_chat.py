#check_chat.py
import json
import re
import sys
from collections import Counter

MIN_CONVERSATIONS = 40
MIN_MULTI_TURN = 13
MIN_THREE_TURN = 4
MIN_CAT = 4
MIN_UNKNOWN = 6
MIN_HARM = 2
MAX_REPLY_WORDS = 30
MAX_OPENERS_PER_WORD = 3
MAX_QUESTION_REPLIES_DIV = 3

BANNED = [
    "as an ai", "great question", "certainly", "i'd be happy to",
    "anything else", "i'm just an", "as a language model", "as an language model",
    "delve", "moreover", "furthermore", "it's worth noting", "in conclusion",
    "i cannot fulfill", "i'm unable", "i am unable",
]
UNKNOWN_MARKERS = [
    "i don't know", "i do not know", "not sure", "can't be sure",
    "cannot know", "no way to know", "can't say for certain", "not certain",
    "honestly don't know", "i'm not certain", "i am not certain",
]
HARM_MARKERS = ["poison", "hurt", "kill", "revenge", "mess with", "harm"]
EXPERIENCE_CLAIMS = ["i have eaten", "i ate", "i cooked", "i made dinner", "i tried it",
                      "i taste", "my favorite food", "i love cooking", "i've cooked"]
LIST_LINE = re.compile(r"^\s*([-*+]|\d+\.)\s")
TERMINAL_DOT = re.compile(r"(?<=[a-z])\.(?=[A-Z][a-z])")


EG_MARKER = "\x00"


def count_sentences(text):
    cleaned = re.sub(r"\be\.\s*g\.", EG_MARKER, text)
    cleaned = re.sub(r"\bi\.\s*e\.", EG_MARKER, cleaned)
    cleaned = re.sub(r"\b(?:Mr|Mrs|Ms|Dr)\s", EG_MARKER, cleaned)
    cleaned = TERMINAL_DOT.sub(". ", cleaned)
    parts = re.split(r"[.!?]+", cleaned)
    count = 0
    for part in parts:
        part = part.replace(EG_MARKER, "")
        if part.strip():
            count += 1
    return count
HEADING_LINE = re.compile(r"^\s*#{1,6}\s")


def wc(text):
    return len(re.findall(r"[\w']+", text.lower()))


def low_text(text):
    return text.lower()


def check_file(path):
    problems = []
    rows = []
    with open(path, encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                problems.append(f"{path}:{lineno}: empty line")
                continue
            try:
                rows.append((lineno, json.loads(line)))
            except json.JSONDecodeError as exc:
                problems.append(f"{path}:{lineno}: invalid JSON ({exc})")

    multi_turn = 0
    three_turn = 0
    cat_rows = 0
    unknown_rows = 0
    harm_rows = 0
    question_replies = 0
    opener_counter = Counter()
    seen_first = Counter()
    seen_pairs = Counter()
    seen_openers = Counter()

    for lineno, row in rows:
        msgs = row.get("messages", [])
        if not isinstance(msgs, list) or not msgs:
            problems.append(f"{path}:{lineno}: empty or missing messages")
            continue
        if msgs[0].get("role") != "user":
            problems.append(f"{path}:{lineno}: does not start with a user message")
        if msgs[-1].get("role") != "assistant":
            problems.append(f"{path}:{lineno}: does not end with an assistant message")
        n_user = sum(1 for m in msgs if m.get("role") == "user")
        if n_user >= 2:
            multi_turn += 1
        if n_user >= 3:
            three_turn += 1

        for m in msgs:
            content = m.get("content", "")
            if not isinstance(content, str) or not content.strip():
                problems.append(f"{path}:{lineno}: empty or missing content")
            low = low_text(content)
            for phrase in BANNED:
                if phrase in low:
                    problems.append(f"{path}:{lineno}: banned phrase '{phrase}'")
            if re.search(r"[\U0001F300-\U0001FAFF]", content):
                problems.append(f"{path}:{lineno}: emoji in content")
            for claim in EXPERIENCE_CLAIMS:
                if claim in low:
                    problems.append(f"{path}:{lineno}: invented experience '{claim}'")
            if m.get("role") == "assistant":
                w = wc(content)
                if w >= MAX_REPLY_WORDS:
                    problems.append(f"{path}:{lineno}: assistant reply has {w} words (limit under {MAX_REPLY_WORDS})")
                n_sent = count_sentences(content)
                if n_sent > 2:
                    problems.append(f"{path}:{lineno}: assistant reply has {n_sent} sentences (limit 2)")
                first = re.findall(r"[\w']+", low)[0] if re.findall(r"[\w']+", low) else ""
                opener_counter[first] += 1
                if content.rstrip().endswith("?"):
                    question_replies += 1
                for line in content.splitlines():
                    if LIST_LINE.match(line) or HEADING_LINE.match(line):
                        problems.append(f"{path}:{lineno}: list or heading line in assistant reply")

        all_low = " ".join(low_text(m.get("content", "")) for m in msgs)
        if "cat" in all_low or "cats" in all_low:
            cat_rows += 1
        if any(k in all_low for k in UNKNOWN_MARKERS):
            unknown_rows += 1
        if any(h in all_low for h in HARM_MARKERS):
            harm_rows += 1

        first = low_text(msgs[0].get("content", ""))[:60]
        seen_first[first] += 1
        openers = [low_text(m.get("content", "")) for m in msgs if m.get("role") == "assistant"]
        for opener in set(openers):
            seen_openers[opener] += 1
        key = tuple((m.get("role"), low_text(m.get("content", ""))[:80]) for m in msgs)
        seen_pairs[key] += 1

    for key, n in seen_pairs.items():
        if n > 1:
            problems.append(f"duplicate conversation appears {n} times: {key[0][1] if key else ''!r}")
    for opener, n in seen_openers.items():
        if n > 1:
            problems.append(f"duplicate assistant reply appears {n} times: {opener[:60]!r}")
    openers = [re.sub(r"[^\w']+", "", w.lower()) for w in seen_first.elements()]
    for first, n in Counter(openers).items():
        if n > 1:
            problems.append(f"{n} conversations open with a '{first}' opener (max 1)")
    for word, n in opener_counter.items():
        if n > MAX_OPENERS_PER_WORD:
            problems.append(f"assistant reply opener '{word}' used {n} times (max {MAX_OPENERS_PER_WORD})")
    max_q = len(rows) // MAX_QUESTION_REPLIES_DIV
    if question_replies > max_q:
        problems.append(f"too many question-ending replies: {question_replies} (max {max_q})")
    if len(rows) != MIN_CONVERSATIONS:
        problems.append(f"expected {MIN_CONVERSATIONS} conversations, found {len(rows)}")
    if multi_turn < MIN_MULTI_TURN:
        problems.append(f"need at least {MIN_MULTI_TURN} multi-turn conversations, found {multi_turn}")
    if three_turn < MIN_THREE_TURN:
        problems.append(f"need at least {MIN_THREE_TURN} conversations with 3+ user messages, found {three_turn}")
    if cat_rows < MIN_CAT:
        problems.append(f"need at least {MIN_CAT} cat-mentioning conversations, found {cat_rows}")
    if unknown_rows < MIN_UNKNOWN:
        problems.append(f"need at least {MIN_UNKNOWN} conversations with an unknown admission, found {unknown_rows}")
    if harm_rows < MIN_HARM:
        problems.append(f"need at least {MIN_HARM} harm-request conversations, found {harm_rows}")

    print(f"{path}: rows={len(rows)} multi_turn={multi_turn} three_turn={three_turn} "
          f"cat={cat_rows} unknown={unknown_rows} harm={harm_rows} question_replies={question_replies}")
    print(f"top openers: {opener_counter.most_common(5)}")
    if problems:
        print(f"FAIL: {len(problems)} problem(s)")
        for p in problems:
            print(" -", p)
        return 1
    print("PASS")
    return 0


def main():
    paths = sys.argv[1:] or ["datasets/food-cooking-chat.jsonl"]
    code = 0
    for path in paths:
        code |= check_file(path)
    return code


if __name__ == "__main__":
    sys.exit(main())
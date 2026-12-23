#gen_batch03.py
import json
from pathlib import Path

OUT = Path("datasets/synthetic-reasoning.jsonl")

TRACE_STEPS = (
    ("Understand the problem", 2),
    ("Break it down", 3),
    ("Explore options", 4),
    ("Form a plan", 5),
    ("Execute the plan", 6),
    ("Verify the answer", 7),
    ("Reflect", 8),
)

NEW_ROWS = [
    {
        "id": "quant-021",
        "domain": "quantitative",
        "instruction": "Two pipes fill a tank. Pipe A fills it in 3 hours, pipe B in 6 hours. Both run for the first hour, then pipe A breaks. How long from the start until the tank is full?",
        "reasoning": """goal: combined work-rate problem with a mid-problem change in rate.
Understand the problem: tank capacity is 1 full unit. Rates are additive in units of tank per hour. Pipe A fills 1/3 per hour, pipe B fills 1/6 per hour.
Break it down: the timeline has two phases. Phase 1: both pipes for 1 hour. Phase 2: pipe B only until full. I need the total time from the start, not just phase 2.
Explore options: I could track fractions of the tank remaining hour by hour, or compute rates and divide. The rate approach is cleaner and generalises.
Form a plan: phase 1 rate = 1/3 + 1/6 = 1/2 tank per hour, so after 1 hour half the tank is full. Phase 2 rate = 1/6 per hour, and 1/2 tank remains, so time = (1/2) / (1/6) = 3 hours. Total = 1 + 3 = 4 hours.
Execute the plan: check the arithmetic by converting to a common unit. Pipe A alone takes 3h, pipe B 6h; together they would finish in 1/(1/3+1/6) = 2h if both ran the whole time. Here A stops after 1h, which is consistent: A contributes 1/3 of the tank, B must contribute the other 2/3, and B at 1/6 per hour needs 4h total, which matches 1 + 3 = 4.
Verify the answer: after 4 hours, A has filled 4/3 of a tank (more than full, but it stops at hour 1 with 1/3 done), B has filled 4/6 = 2/3. Total contributions: 1/3 + 2/3 = 1 full tank. Consistent.
Reflect: the trap here is answering '3 hours' (phase 2 only) instead of total elapsed time. The second method (per-pipe contribution) is a good independent check of the rate method.""",
        "response": "4 hours from the start. In the first hour the two pipes together fill 1/3 + 1/6 = 1/2 of the tank. With pipe A broken, pipe B fills at 1/6 per hour, so the remaining half takes (1/2)/(1/6) = 3 more hours. Total: 1 + 3 = 4 hours. Cross-check: pipe A contributes 1/3 of a tank in its hour, pipe B contributes 2/3 over 4 hours; 1/3 + 2/3 = 1 full tank.",
    },
    {
        "id": "quant-022",
        "domain": "quantitative",
        "instruction": "A server's p50 latency is 20ms and p99 is 400ms. Your team wants to 'improve average latency by 50%'. A new cache drops p50 to 10ms but leaves the tail untouched. Does this achieve the goal? What does it do to p99 as a share of p50?",
        "reasoning": """goal: evaluate whether a change to median latency achieves a stated 'average latency' goal, and quantify the tail/median ratio.
Understand the problem: 'average latency' is ambiguous. The instruction gives percentiles, not a mean. With a heavy-tailed distribution the mean can be far above the median, so a p50 improvement does not guarantee an 'average' improvement.
Break it down: two questions. (1) Does halving p50 halve the mean? Unknown without the full distribution. (2) How does the p99/p50 ratio change: before 400/20 = 20x, after 400/10 = 40x.
Explore options: I can answer conservatively (the goal is not met in a measurable way) or assume the mean tracks the median. Assuming is wrong here because the problem explicitly gives a 20x tail spread, which signals a skewed distribution.
Form a plan: state the ambiguity, answer both readings, and quantify the ratio change. The ratio doubling from 20x to 40x is itself a useful finding: the cache improves the median experience while the tail dominates more.
Execute the plan: p99 share of p50: before = 400/20 = 20; after = 400/10 = 40. The tail ratio doubles. If the mean is, say, dominated by the tail (common in latency work), halving p50 changes the mean by much less than 50%.
Verify the answer: the ratio math is exact given the numbers. The mean claim is deliberately hedged: I cannot compute a 50% mean reduction from percentiles alone, and pretending I can would be the wrong lesson.
Reflect: the general lesson is to define the metric before optimising it. 'Improve average latency' with percentile data is a spec gap, and the right answer calls it out instead of silently picking one reading.""",
        "response": "It depends on what 'average' means, and that ambiguity is the real issue. If 'average' tracks the median, halving p50 from 20ms to 10ms hits the goal. If 'average' means the arithmetic mean, you cannot tell from percentiles alone: with a 20x p99/p50 spread the mean is likely dominated by the tail, and halving p50 may barely move it. What is certain: the p99-to-p50 ratio doubles, from 20x to 40x. The cache improves the median experience while the tail becomes relatively worse, so if the goal was user-facing latency, the untouched tail is now the dominant term.",
    },
    {
        "id": "quant-023",
        "domain": "quantitative",
        "instruction": "A retry client retries failed requests 3 times with exponential backoff starting at 100ms and doubling each time. If every attempt fails, how long elapses from the first request to the final failure, counting only backoff sleeps (not request time)?",
        "reasoning": """goal: sum a geometric backoff sequence with the right number of terms.
Understand the problem: 3 retries means 4 total requests (1 initial + 3 retries). Backoff sleeps occur between attempts, so there are 3 sleeps, not 4. Counting sleeps is the classic off-by-one trap here.
Break it down: sleeps are 100ms, 200ms, 400ms (doubling). Total sleep = 100 + 200 + 400 = 700ms.
Explore options: sum by hand (fine for 3 terms) or via the geometric series formula S = a(2^n - 1)/1 = 100 * (2^3 - 1) = 700ms. Both agree.
Form a plan: state the term count explicitly, sum, then sanity check with the formula.
Execute the plan: 100 + 200 + 400 = 700ms. Formula check: a(2^n - 1) with a=100, n=3 gives 100 * 7 = 700.
Verify the answer: if '3 retries' were read as 3 total attempts, there would be 2 sleeps: 100 + 200 = 300ms. The instruction says 'retries failed requests 3 times', so 4 attempts, 3 sleeps, 700ms.
Reflect: backoff questions are almost entirely about term counting. Pinning down 'how many sleeps' before summing prevents the 300 vs 700 mistake.""",
        "response": "700ms. Three retries means four total attempts, so there are three backoff sleeps: 100 + 200 + 400 = 700ms. If someone reads '3 retries' as 3 total attempts, they get 2 sleeps and 300ms, which is the off-by-one to watch for.",
    },
    {
        "id": "quant-024",
        "domain": "quantitative",
        "instruction": "An image is 1920x1080 RGB. It is resized to 50% and saved as JPEG with quality such that it compresses to 1/20 of its raw size. How many raw pixels' worth of data does the JPEG contain, and why does the 4:1 pixel reduction not give a 4x total size reduction before JPEG?",
        "reasoning": """goal: separate the two reductions (spatial resize vs JPEG compression) and quantify each.
Understand the problem: raw size = 1920 * 1080 * 3 bytes = 6,220,800 bytes. Resizing to 50% gives 960x540 = 518,400 pixels, which is 1/4 of 2,073,600 pixels. JPEG then compresses to 1/20 of the resized raw size.
Break it down: the question asks for raw-pixel equivalence of the final file, and why a 2D halving gives 4x fewer pixels rather than 2x. Halving each dimension quarters the area.
Explore options: compute everything in bytes or in pixel counts; pixel counts answer the first half directly.
Form a plan: pixels before = 2,073,600; after resize = 518,400 (1/4). JPEG size = 518,400 * 3 / 20 = 77,760 bytes = 1/20 of resized raw = 1/80 of original raw. Expressed in raw pixels: 77,760 bytes / 3 bytes per pixel = 25,920 pixel-equivalents.
Execute the plan: 1920*1080 = 2,073,600. Half each side: 960*540 = 518,400, exactly 1/4. JPEG: 518,400*3/20 = 77,760 bytes. In pixel-equivalents: 77,760/3 = 25,920.
Verify the answer: total reduction from original = 1/4 (resize) * 1/20 (JPEG) = 1/80, and 2,073,600 / 25,920 = 80. Consistent.
Reflect: the 'why 4x not 2x' half of the question is the area argument: each dimension halves, so pixels scale as the square of the linear factor. That is the general rule for any 2D resample.""",
        "response": "The JPEG contains 25,920 raw-pixel-equivalents of data (77,760 bytes at 3 bytes per pixel). The 4:1 pixel reduction is not a surprise: halving each linear dimension of a 2D image quarters the area, since 1920x1080 = 2,073,600 pixels becomes 960x540 = 518,400. The JPEG then compresses that to 1/20 of the resized raw size, so the final file is 1/80 of the original raw data: 2,073,600 / 25,920 = 80.",
    },
    {
        "id": "python-006",
        "domain": "python",
        "instruction": "Write a function that takes a list of (key, value) pairs and returns a dict mapping each key to a list of its values, preserving first-seen order of keys. Handle duplicate keys by appending.",
        "reasoning": """goal: group pairs by key into an order-preserving dict of lists.
Understand the problem: input is an iterable of 2-tuples; output is a dict whose values are lists; duplicate keys append rather than overwrite; Python 3.7+ dicts preserve insertion order, which handles the ordering requirement for free.
Break it down: two requirements pull in different directions for a naive `d[key] = value`: duplicates must append, and first-seen key order must hold. Both are handled by defaultdict(list) with append.
Explore options: (1) defaultdict(list) + append, (2) manual setdefault, (3) itertools.groupby (needs sorting, breaks first-seen order). Option 1 is simplest and correct; option 3 is a trap here.
Form a plan: write with defaultdict, type-hint it, then test empty input, duplicates, and ordering.
Execute the plan:
```python
from collections import defaultdict

def group_values(pairs: list[tuple[str, int]]) -> dict[str, list[int]]:
    out: dict[str, list[int]] = defaultdict(list)
    for key, value in pairs:
        out[key].append(value)
    return dict(out)
```
Verify the answer: group_values([("a", 1), ("b", 2), ("a", 3)]) gives {"a": [1, 3], "b": [2]}; list(out) gives ["a", "b"] in first-seen order; group_values([]) gives {}. All hold. Converting to a plain dict at the end avoids surprising the caller with a defaultdict subclass.
Reflect: the interesting part is that the ordering requirement, which looks like extra work, is free with Python dicts, and the wrong tool (groupby) would silently break it by sorting.""",
        "response": "```python\nfrom collections import defaultdict\n\ndef group_values(pairs: list[tuple[str, int]]) -> dict[str, list[int]]:\n    out: dict[str, list[int]] = defaultdict(list)\n    for key, value in pairs:\n        out[key].append(value)\n    return dict(out)\n```\n`defaultdict(list)` handles duplicates by appending, and Python 3.7+ dicts preserve first-seen insertion order, so both requirements come from the same structure. Converting to a plain `dict` on the way out keeps the return type honest.",
    },
    {
        "id": "python-007",
        "domain": "python",
        "instruction": "My program prints output in a different order depending on whether I run it with python or python -O, and the order changes between runs on the same machine. I have a dict of tasks and I process them in a loop. What is the likely cause and fix?",
        "reasoning": """goal: explain nondeterministic ordering and separate the -O red herring from the real cause.
Understand the problem: the symptom is order varying between runs. Python dicts are insertion-ordered since 3.7, so a dict built literally iterates deterministically. The variation must come from somewhere else: a set, the environment (PYTHONHASHSEED affects str hashing order in sets, not dicts), or multiprocessing.
Break it down: -O only strips assert and docstrings; it does not change dict or set ordering guarantees. Set iteration order for strings does depend on the hash seed, which varies per process unless PYTHONHASHSEED is fixed. That is the classic cause of 'order changes between runs'.
Explore options: fix by removing the set from the ordering path, or fix the seed. Removing is the real fix; seeding is a workaround.
Form a plan: reproduce the reasoning, name the two candidate causes (set iteration, worker concurrency), give the fix.
Execute the plan: if the loop iterates `for task in task_set:` where task_set is a set of strings, CPython's hash randomisation makes per-process order differ. Fix: iterate a list or dict keys, or sort: `for task in sorted(task_set):`.
Verify the answer: with PYTHONHASHSEED=0 the set order would be stable across runs, which confirms the diagnosis; sorted() gives a stable, meaningful order in all cases.
Reflect: -O is a distraction the user introduced; naming it explicitly prevents them chasing the wrong cause.""",
        "response": "The -O flag is not the cause; it only strips asserts and docstrings. The likely cause is that your loop iterates a set: sets of strings iterate in hash order, and CPython randomises the hash seed per process, so order differs between runs. Fix by not relying on set order: iterate a list or dict keys instead, or pin the order with `sorted(task_set)`. If you want to confirm the diagnosis, run with PYTHONHASHSEED=0 and the order will become stable across runs.",
    },
    {
        "id": "debug-023",
        "domain": "debugging",
        "instruction": "My API endpoint works with curl but returns 415 Unsupported Media Type from the Python client. I am POSTing JSON. The curl command is: curl -X POST -d '{\"a\": 1}' http://host/api. What is different?",
        "reasoning": """goal: find the client difference that triggers a 415.
Understand the problem: 415 means the server does not accept the request's Content-Type. curl -d sends application/x-www-form-urlencoded by default; the Python client (requests with json=, or urllib) may send no Content-Type or a different one. The server evidently requires application/json.
Break it down: curl without -H sends form encoding, and the endpoint still accepted it, so the server tolerates form or the route differs. The Python client's 415 suggests it sends a Content-Type the server rejects, or sends none where curl's default worked. Either way the mismatch is the Content-Type header.
Explore options: fix client-side by setting the header explicitly. requests: `requests.post(url, json=data)` sets application/json automatically; data= with a dict sends form encoding, which is the classic mixup.
Form a plan: name the requests data= vs json= distinction, give the fix, and a diagnostic step.
Execute the plan: `requests.post(url, json={\"a\": 1})` sets Content-Type: application/json. Passing data={...} sends form encoding and can trigger exactly this 415 depending on server config.
Verify the answer: check what is actually sent with `-v` on curl or `print(r.request.headers)` in Python; the Content-Type line will show the difference.
Reflect: the general lesson is that 415 is almost always a header mismatch, and the fastest diagnostic is to compare the actual request headers, not the code that built them.""",
        "response": "415 means the server rejects the request's Content-Type. curl -d sends `application/x-www-form-urlencoded` by default, while your Python client is likely sending something the server refuses. If you use requests, `requests.post(url, json=data)` sets `Content-Type: application/json` correctly; passing `data={...}` sends form encoding instead, which is the classic mixup. Diagnose by printing the real request: `print(r.request.headers)` in Python, or `curl -v`, and compare the Content-Type line against what the server accepts.",
    },
    {
        "id": "debug-024",
        "domain": "debugging",
        "instruction": "My React component shows stale data: I call setState inside useEffect with an empty dependency array, but the effect seems to run once with the initial state and never again, even when the data source updates. Why?",
        "reasoning": """goal: explain why empty deps freeze the effect and what the correct dependency is.
Understand the problem: useEffect with [] runs once after mount. If the effect reads a prop or state that changes later, the effect never re-runs because the dependency array says it has nothing to watch. The 'stale data' is the effect closure capturing the initial values.
Break it down: two fixes exist: add the changing value to the deps array, or restructure so the effect subscribes to the source (event, store) rather than polling a value. Which is right depends on where the update comes from.
Explore options: (1) add dep, (2) subscribe pattern, (3) remove the array (runs every render, usually wrong).
Form a plan: explain the closure capture, give both correct fixes, warn about the [] trap being intentional but misused.
Execute the plan: with `useEffect(() => { setData(transform(props.items)) }, [])`, transform sees mount-time props. Fix: `}, [props.items])`. If the source pushes updates, subscribe inside the effect and return the cleanup.
Verify the answer: the React docs call this the 'empty dependency array' behaviour; the stale-closure explanation matches the symptom exactly (works initially, never updates).
Reflect: [] is not a bug by itself, it is a promise that the effect does not depend on anything; the bug is making that promise while reading changing values.""",
        "response": "The empty dependency array is a promise that the effect depends on nothing, so it runs once after mount and the effect closure keeps the mount-time values forever. If the data comes from props or state that changes, you must list it: `useEffect(() => { ... }, [props.items])`. If the source pushes updates (websocket, store), subscribe inside the effect and return a cleanup function instead of re-running it. Remove the array only if you genuinely want the effect on every render, which is rarely right.",
    },
    {
        "id": "debug-025",
        "domain": "debugging",
        "instruction": "My Git repo has a file I deleted locally, but `git checkout -- .` brought it back, and now I want it gone again. Also, my last commit message is wrong. Give me the exact commands.",
        "reasoning": """goal: two separate Git operations: undo a checkout restore, and amend the last commit message.
Understand the problem: `git checkout -- .` restored deleted tracked files from the index/HEAD. Deleting them again is just deleting them (working tree change), and the message fix is `git commit --amend` before any push.
Break it down: if not yet pushed, amend is safe. If pushed, amending rewrites history and needs a force push, which has consequences for collaborators. I should state both.
Explore options: git rm for staged deletion vs plain rm then commit; amend vs new commit.
Form a plan: give the amend path (assuming local), note the force-push caveat.
Execute the plan: to remove the file: `git rm file` or `rm file && git add -A`. To fix the message of the last commit: `git commit --amend -m "correct message"`. If already pushed: `git push --force-with-lease`.
Verify the answer: `git log -1` after amend shows the new message; `git status` shows the deletion staged or unstaged as appropriate.
Reflect: the caveat matters more than the command: --force-with-lease is safer than --force because it refuses if the remote moved.""",
        "response": "To delete the restored file again: `git rm <file>` (or `rm <file> && git add -A`). To fix the last commit message: `git commit --amend -m \"correct message\"`. That is safe only while the commit is local. If you already pushed it, you need `git push --force-with-lease`, which rewrites the remote history and will disrupt collaborators who have pulled; prefer that only on branches you own.",
    },
    {
        "id": "debug-026",
        "domain": "debugging",
        "instruction": "My Postgres query using LIMIT with a subquery in the WHERE clause (WHERE id IN (SELECT ... LIMIT 10)) returns different rows each run. Why, and is it a bug in my query?",
        "reasoning": """goal: explain SQL semantics around LIMIT without ORDER BY.
Understand the problem: LIMIT without ORDER BY is defined as returning an arbitrary subset; the order is whatever the plan produces, which varies with parallelism, cache state, and plan choice. It is not a Postgres bug; the query is underspecified.
Break it down: the fix is deterministic ordering: ORDER BY inside the subquery or at the top level. Also note that IN (subquery) may be flattened by the planner, changing which rows the LIMIT sees.
Explore options: add ORDER BY; or restructure with a join/lateral if the semantics need per-group limits.
Form a plan: state the SQL standard position, give the fix, note the planner caveat.
Execute the plan: `WHERE id IN (SELECT id FROM t ORDER BY created DESC LIMIT 10)` is deterministic. Without ORDER BY, 'the first 10' is undefined.
Verify the answer: the SQL standard explicitly leaves unordered LIMIT results arbitrary; Postgres documentation says the same. Symptom matches cause.
Reflect: the lesson generalises: any LIMIT you care about needs an ORDER BY, or the database is free to answer a different question.""",
        "response": "It is not a bug in Postgres; it is underspecified SQL. LIMIT without ORDER BY returns an arbitrary 10 rows, and which ones depends on the query plan, parallelism and cache state, so results vary between runs. The fix is to define 'first': add ORDER BY inside the subquery, e.g. `WHERE id IN (SELECT id FROM t ORDER BY created DESC LIMIT 10)`. Any LIMIT whose meaning matters to you needs an ORDER BY, otherwise the database is free to answer a different question.",
    },
    {
        "id": "concept-023",
        "domain": "concept",
        "instruction": "Explain what a memory barrier (fence) does in concurrent code, and why a lock can be slower than an atomic counter but still the right choice.",
        "reasoning": """goal: explain ordering vs mutual exclusion, and when each tool is right.
Understand the problem: memory barriers control ordering and visibility of memory operations across threads; locks control mutual exclusion. They solve related but different problems, and conflating them causes both over-locking and under-synchronising.
Break it down: an atomic increment is a single CPU-level read-modify-write; a lock is a full acquire/release protocol with possible contention and syscall under heavy load. Yet locks compose: they let you do multi-step invariants atomically, which a single atomic counter cannot.
Explore options: atomics for single variables, locks for invariants spanning several variables or steps.
Form a plan: define both, compare cost, give the decision rule.
Execute the plan: atomics are cheaper per operation but only order one variable; locks cost more but express invariants like 'update balance and audit log together'.
Verify the answer: the classic example: moving money requires two writes plus a log write to stay consistent; a single atomic counter cannot express that invariant.
Reflect: the deeper point is that locks buy expressiveness, not just exclusion: an invariant is a statement about multiple variables, and atomics only order one.""",
        "response": "A memory barrier orders memory operations so that other threads observe them in a defined sequence; it fixes visibility and reordering, not mutual exclusion. An atomic counter is cheap because it is one CPU read-modify-write, while a lock is a full acquire/release protocol with contention cost. But locks buy something atomics cannot: they express invariants that span several variables or steps, like updating a balance and writing an audit log together. Use atomics for single-variable counters; use locks when correctness is a statement about more than one variable.",
    },
    {
        "id": "concept-024",
        "domain": "concept",
        "instruction": "What is the difference between idempotency and atomicity? Give an example where something is idempotent but not atomic, and one where it is atomic but not idempotent.",
        "reasoning": """goal: separate two properties that get conflated.
Understand the problem: idempotency is about repeated application producing the same state; atomicity is about a operation being all-or-nothing with respect to observers. They are orthogonal.
Break it down: idempotent-not-atomic: setting a config value to X repeatedly is idempotent, but a reader may observe intermediate states of a multi-field update; e.g. writing three fields one at a time, each write individually idempotent, the sequence not atomic. Atomic-not-idempotent: a queue pop is atomic (one consumer gets the message) but not idempotent (running it twice processes the message twice... actually popping twice removes two messages). Better: INSERT ... ON CONFLICT DO NOTHING vs a counter increment inside a transaction: the increment is atomic but repeating the transaction changes state.
Explore options: pick clean examples that make the orthogonality obvious.
Form a plan: define both, give one example each, state the decision they imply for API design.
Execute the plan: idempotent-not-atomic: `PUT /config {theme: dark}` repeated gives the same final state (idempotent), but a concurrent reader may see a torn multi-field update if the implementation writes several fields non-atomically. Atomic-not-idempotent: `UPDATE accounts SET balance = balance - 100` in a transaction is atomic, but replaying the transaction deducts twice.
Verify the answer: both examples hold and the properties are independent.
Reflect: API design lesson: an endpoint can be safe to retry (idempotent) without being safe to interleave, and vice versa; you often need both.""",
        "response": "Idempotency means applying an operation repeatedly leaves the same state as applying it once. Atomicity means an operation is all-or-nothing to observers. They are independent. Idempotent but not atomic: `PUT /config` setting a theme is safe to retry, but if the implementation writes several fields one at a time, a concurrent reader can see a torn intermediate state. Atomic but not idempotent: `UPDATE accounts SET balance = balance - 100` in a transaction is all-or-nothing, but replaying the transaction deducts 100 twice. An API can need both properties, and they fix different failure modes.",
    },
    {
        "id": "concept-025",
        "domain": "concept",
        "instruction": "Explain why 'the database is the source of truth' is often wrong for user-facing systems, using event sourcing and CQRS as the counterexample.",
        "reasoning": """goal: show how CQRS/event sourcing relocate truth and why that matters.
Understand the problem: the slogan assumes one writable store that every read passes through. Event sourcing stores the sequence of events as truth and derives read models; CQRS splits read and write models. Truth moves to the log, and consistency becomes eventual by design.
Break it down: implications: readers of a derived view may lag; replay rebuilds state; the write model may be minimal. This is a deliberate architecture, not a flaw.
Explore options: compare a normalised RDBMS (truth in tables) vs an event log (truth in the sequence).
Form a plan: state what changes, what you gain, what you must handle.
Execute the plan: with events as truth, the database of current state is a projection; deleting a row is appending a compensating event; bugs are fixed by replay, not UPDATE.
Verify the answer: the description matches event-sourcing literature; the trade-offs (eventual consistency of projections, schema evolution of events) are real.
Reflect: the slogan is a default, not a law; the interesting question is where invariants live, and event sourcing moves them into the stream.""",
        "response": "In a user-facing system with CQRS and event sourcing, the source of truth is the event log, not the current-state tables. The write side appends events; read models are projections derived from them and may lag. Deleting state means appending a compensating event; fixing a bug means replaying the stream, not running UPDATEs. That relocation buys auditability and replayability but forces you to design for eventual consistency in the projections. 'The database is the source of truth' is a reasonable default for a CRUD app, but it is a choice, not a law.",
    },
    {
        "id": "plan-016",
        "domain": "planning",
        "instruction": "Plan a two-week trial of a new static analysis tool (e.g. a linter) for a 10-developer team that has never used one. The tool currently flags 300 issues on the existing codebase. How do you avoid demoralising the team and actually getting adoption?",
        "reasoning": """goal: an adoption plan that treats the 300 findings as a measurement, not a verdict.
Understand the problem: dumping 300 warnings on a team that never linted will read as an attack on their work and breed resentment. The plan must sequence exposure, set rules that protect people, and make the tool earn its place.
Break it down: constraints: 10 devs, no linter history, 300 existing findings, two weeks. Goals: adoption without burnout, and a defensible baseline afterwards.
Explore options: (a) enable everything day one, (b) ratchet: only new/changed code is checked, (c) team-chosen priorities. (b) is the standard ratchet pattern and fits.
Form a plan: week 1: silent mode (run in CI but do not block), triage the 300 with the team, fix or suppress with reasons. Week 2: ratchet on new code, add the agreed rules to CI as blocking, measure.
Execute the plan: day 1-2: run the tool locally, no CI. day 3: team session to categorise the 300 (real bugs, style noise, false positives), tune config together. week 2: CI blocks only on new violations; existing debt is fixed incrementally by whoever touches the file.
Verify the answer: the plan's success criteria are measurable: new-code violation count stays 0, team agrees the rule set is fair, no one is blamed for legacy findings.
Reflect: the human part is the plan: people defend work they made; making them co-author the rule set converts the tool from auditor to their instrument.""",
        "response": "Sequence exposure so the tool earns trust. Week 1: run it locally with no CI impact, then hold one team session to triage the 300 findings together: real bugs, style noise, false positives. The team tunes the config and owns the rule set; nobody is blamed for legacy findings. Week 2: turn on the ratchet: CI blocks only on violations in new or changed code, so the baseline of 300 becomes debt that shrinks as files are touched, not a wall. Success is measurable: new-code violations stay at zero and the team can defend the rules they wrote. The mistake to avoid is enabling everything on day one; 300 warnings landing at once reads as an audit of the people, not the code.",
    },
    {
        "id": "plan-017",
        "domain": "planning",
        "instruction": "I have 6 months of runway and want to learn systems programming by rebuilding a toy database from scratch. Plan the project so I finish something demonstrable, not something abandoned at month 4.",
        "reasoning": """goal: a scoped learning project with a visible finish line and kill criteria.
Understand the problem: 'toy database' is unbounded; the classic failure is scope creep into a query engine or WAL. The plan needs a defensible v1, milestones that ship, and a decision point at month 4.
Break it down: a minimal demonstrable DB: append-only log, in-memory table, simple scan query, persistence across restarts. That is achievable; SQL, indexes, concurrency are out of scope for v1.
Explore options: (a) build everything, (b) milestone-driven with a demo at each milestone, (c) contribute to an existing DB instead. (b) fits the learning goal.
Form a plan: month 1: append-only log + replay on start; month 2: in-memory table + scan filter; month 3: delete/tombstones + benchmark vs sqlite for the toy workload; month 4: decision point: extend (indexes) or write it up. Month 5-6: write-up, blog post, or continue based on month-4 decision.
Execute the plan: each month ends with a runnable demo and a short write-up; that public artifact is the motivation and the portfolio piece.
Verify the answer: the kill/extend criterion at month 4 is concrete: if the month-3 benchmark beats nothing, cut scope to the write-up instead of grinding.
Reflect: the plan works because the finish line is a demo, not a feature list; features are negotiable, the demo date is not.""",
        "response": "Define the finish line as a demo, not a feature list. Month 1: append-only log that replays on restart. Month 2: in-memory table with a scan query. Month 3: tombstone deletes plus a benchmark against sqlite on your toy workload. Each month ends with something runnable and a short write-up; those artifacts are the motivation. Month 4 is a decision point: extend (add an index) or cut scope to a well-written teardown of what you built. The failure mode to avoid is letting 'toy database' grow into a query engine; v1 is a log, a table, a scan, and persistence, nothing else.",
    },
]

def main():
    existing = []
    if OUT.exists():
        existing = [json.loads(l) for l in OUT.read_text().splitlines() if l.strip()]
    seen = {r["id"] for r in existing}
    added = 0
    with OUT.open("a") as f:
        for row in NEW_ROWS:
            if row["id"] in seen:
                continue
            f.write(json.dumps(row) + "\n")
            added += 1
    total = len(existing) + added
    print(f"added {added} rows, total {total}")

if __name__ == "__main__":
    main()
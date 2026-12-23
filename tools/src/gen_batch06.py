#gen_batch06.py
import json
from pathlib import Path

OUT = Path("datasets/synthetic-reasoning.jsonl")

NEW_ROWS = [
    {
        "id": "python-001",
        "domain": "python",
        "instruction": "Every Python file in my project starts with a shebang line like #!/usr/bin/env python3, and the file also needs a module-level docstring. Which one has to come first, and does the order actually matter?",
        "reasoning": """goal: settle the ordering of shebang line, encoding declaration and module docstring at the top of a Python file.
Understand the problem: Python and the kernel disagree about what belongs at the top of a file. The kernel (via execve and binfmt_script) wants the shebang on line 1. Python's language reference wants the encoding declaration (PEP 263) on line 1 or 2, and only then a docstring.
Break it down: for source files that are executed directly, the shebang is line 1. The encoding comment must be line 1 or 2 per PEP 263, so with a shebang it goes on line 2. The docstring is just a string expression statement; it only becomes __doc__ if it is the first statement in the file. A comment or shebang is not a statement, so a docstring after them still counts.
Explore options: (1) shebang, then encoding, then docstring. (2) docstring first, then shebang: the shebang would no longer be on line 1, so direct execution via ./file.py fails on non-Windows systems. (3) drop the shebang and use an executable bit plus PATH lookup: worse portability.
Form a plan: state the canonical order, show why each line must sit where it does, and note what breaks if the order is wrong.
Execute the plan:
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
\"\"\"One-line purpose of the module.\"\"\"
Line 1: shebang for the kernel. Line 2: encoding declaration, still within PEP 263's allowed lines. Line 3: docstring becomes __doc__ because it is the first statement.
Verify the answer: chmod +x and ./file.py runs under the env-selected interpreter; print(module.__doc__) shows the docstring. Reversing shebang and docstring breaks ./file.py execution because line 1 is no longer a shebang.
Reflect: the ordering is not style, it is an interface contract between three readers: the kernel, Python's tokenizer and any tool reading __doc__.""",
        "response": """Shebang first. The canonical top of an executable Python file:

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
\"\"\"What this module is for.\"\"\"

import sys
```

Each line has a different reader, and each has a hard constraint:

1. **Line 1: shebang.** The kernel only honours `#!` on the very first line when you run `./file.py` or execute it through `execve`. Move it down and direct execution stops working on Linux/macOS.
2. **Line 1 or 2: encoding declaration.** PEP 263 only recognises a coding cookie on line 1 or 2. With a shebang present, it must sit on line 2.
3. **First statement: docstring.** `__doc__` is set from the first *statement* in the file. Comments and shebangs are not statements, so a docstring on line 3 still works fine.

Order matters in the sense that breaking any of these silently changes behaviour: no shebang on line 1 and `./file.py` runs with the wrong or no interpreter; no encoding cookie and Python 2 (or a strict tokenizer) chokes on non-ASCII source. In Python 3 UTF-8 is the default, so the cookie is usually redundant, but it is harmless and keeps tools like pylint quiet.

One nuance: if a file is only ever imported and never executed directly, the shebang is decoration. Keep it anyway for consistency; it costs nothing and documents the intended interpreter."""
    },
    {
        "id": "python-002",
        "domain": "python",
        "instruction": "Two different modules in my project each define a function named process(). When I import both with 'import module_a, module_b' everything works, but after 'from module_b import *' my call to module_a.process() starts running module_b's version. What is going on?",
        "reasoning": """goal: explain why star imports cause silent name collisions and how to structure imports so it cannot happen.
Understand the problem: 'from module_b import *' binds every public name of module_b into the importing namespace, overwriting anything already bound to the same name. If both modules export process, whichever is imported last wins.
Break it down: this is not a bug in either module; it is namespace mechanics. Python names are bindings in a namespace dict. Star import copies bindings by name, so collisions resolve to last-write-wins with no warning. It is worse than a normal name clash because it happens at import time and is invisible until a call runs the wrong function.
Explore options: (1) never use star imports in your own code (PEP 8 says explicitly: explicit is better than implicit). (2) import the modules and qualify: import module_a; module_a.process(). (3) import a specific name and alias it: from module_b import process as process_b.
Form a plan: explain last-write-wins binding, recommend qualified imports, and mention the diagnostic (inspect the module object) to confirm which function is bound.
Execute the plan:
import module_a
import module_b

result = module_a.process(data)   # unambiguous
result = module_b.process(data)   # unambiguous
Verify by printing process.__module__ after importing: it shows the module the name actually came from.
Verify the answer: after the fix, each call is qualified, so there is no shared name to collide. print(process.__module__) confirms the binding for any name you are unsure about.
Reflect: star imports also destroy greppability: a bare name no longer tells you where it came from. The same last-write-wins trap exists with reassignment at module scope; explicit imports are the structural fix, not a style preference.""",
        "response": """Star imports bind names into your namespace by copy, and the last one imported wins. After `from module_b import *`, any name module_b exports that you already had (like `process`) is silently overwritten. Nothing errors; you just get module_b's function when you think you are calling module_a's.

The fix is to stop using star imports in your own code and qualify instead:

```python
import module_a
import module_b

result = module_a.process(data)
other = module_b.process(data)
```

Or alias deliberately when you want a bare name:

```python
from module_b import process as process_b
```

PEP 8 says this outright: explicit is better than implicit. Star imports have two costs beyond the collision. They make the source of a name ungreppable, and in libraries they leak every public name of the imported module into yours, so a later version adding a function can collide with something you already defined.

Diagnostic for when you are stuck: after your imports, print `process.__module__`. It tells you which module the bound name actually came from, which settles any who-won fight."
"""
    },
    {
        "id": "python-003",
        "domain": "python",
        "instruction": "I added a __slots__ = ['name', 'age'] to a plain class in my code. My subclass now crashes with AttributeError when it tries to set an attribute that is not in either __slots__ list. Why does a class with no __dict__ behave differently from one without __slots__?",
        "reasoning": """goal: explain how __slots__ changes attribute storage and why subclasses without slots break.
Understand the problem: a normal class stores instance attributes in a per-instance __dict__ created on first assignment, so any attribute name works. Declaring __slots__ replaces that dict with fixed descriptors, one per slot name, and instances refuse unknown attributes with AttributeError.
Break it down: the crash is expected behaviour, not a mystery. The subclass that does not declare __slots__ still gets a __dict__, so its instances accept anything, but once an instance of the slotted class is involved, the slots contract applies. There is also a subtlety: if the parent defines __slots__ and the child does not, the child instances grow both the fixed slots and a dict, so the memory saving only holds if every class in the hierarchy declares slots.
Explore options: (1) declare __slots__ in every class of the hierarchy that should be closed. (2) keep __dict__ (drop __slots__) if you need dynamic attributes. (3) use __slots__ = () in intermediate mixin classes to stay closed.
Form a plan: explain the storage change, show the subclass fix, and note the inheritance subtlety and the memory/perf trade-off honestly.
Execute the plan:
class Base:
    __slots__ = ('name', 'age')
class Child(Base):
    __slots__ = ('city',)   # closed again; instances get no __dict__
Setting Child().name works, Child().city works, Child().anything raises AttributeError.
Verify the answer: hasattr(instance, '__dict__') is False for slotted instances. Adding the child's slots stops the AttributeError and keeps the memory win.
Reflect: __slots__ is a trade, not a free win: less memory per instance and slightly faster attribute access, at the cost of dynamic attributes and some tooling (weakref, __dict__ tricks, most ORMs). Declare it consistently or not at all.""",
        "response": """`__slots__` replaces the instance `__dict__` with a fixed set of descriptors. A normal class accepts any attribute name because assignment just writes into a dict; a slotted class only has storage for the names listed, so anything else raises `AttributeError`. Your subclass crashes because it inherits the closed storage but tries to set a name that was never declared.

The fix is to declare slots in every class that should stay closed:

```python
class Base:
    __slots__ = ('name', 'age')

class Child(Base):
    __slots__ = ('city',)
```

Now `Child` instances have exactly three attributes, no dict, and `Child().anything` raises `AttributeError` as designed.

Two things to know before you adopt this widely:

1. **A subclass without `__slots__` re-adds the dict.** Its instances carry both the fixed slots and a full `__dict__`, so you pay memory twice and get the dynamic-attribute behaviour back. The saving only holds when every class in the hierarchy declares slots.
2. **It is a trade.** Smaller instances, marginally faster attribute access, versus losing dynamic attributes, weak references on some setups, and compatibility with tools that expect `__dict__` (many ORMs, serializers).

If you need open-ended attributes, skip `__slots__` entirely. If you want closed storage, be consistent through the whole hierarchy. `hasattr(obj, '__dict__')` tells you which regime an object is in."
"""
    },
    {
        "id": "code-005",
        "domain": "code",
        "instruction": "Write a Python function that takes a list of dictionaries (each with 'name' and 'score' keys) and returns the top N entries by score, breaking ties by name alphabetically. The input may be empty, and I do not want the input list modified.",
        "reasoning": """goal: write a correct, non-mutating top-N selection with a deterministic tie-break.
Understand the problem: requirements are top N by descending score, ties alphabetical by name, empty input safe, input untouched.
Break it down: the tempting implementation is input.sort(reverse=True) then slice, but sort mutates in place, violating the no-mutation requirement. sorted() returns a new list, which is safe. For ties, key must encode both score (descending) and name (ascending); tuple sort keys can mix directions only if you negate the numeric part or sort twice.
Explore options: (1) sorted(list, key=lambda e: (-e['score'], e['name']))[:n]. Negating a float works for comparison but is a mild wart. (2) sorted twice: first by name, then by score with reverse=True; Python's sort is stable, so the second pass preserves name order within equal scores. (3) heapq.nlargest, which is O(m log n) and avoids sorting everything, but nlargest tie behaviour with composite keys is more subtle.
Form a plan: use the stable double-sort or the negation key, guard empty input, return a new list, and show a test with a tie and an empty list.
Execute the plan:
def top_n(entries: list[dict], n: int) -> list[dict]:
    if n <= 0:
        return []
    by_name = sorted(entries, key=lambda e: e['name'])
    by_score = sorted(by_name, key=lambda e: e['score'], reverse=True)
    return by_name[:0] or by_score[:n]
Simplify: the last line is just by_score[:n]; slicing an empty list returns [].
Verify the answer: top_n([], 5) == []; top_n([{'name':'b','score':1},{'name':'a','score':1}], 1) returns the 'a' entry (alphabetical tie-break wins because ascending name sort ran first, stable score sort keeps it); original list unchanged (check with copy comparison).
Reflect: stability of Python's sort is a feature here: it lets you encode multi-key ordering with separate passes instead of awkward negation. The no-mutation requirement is the part most implementations get wrong.""",
        "response": """Here is the function, then the reasoning about the parts that are easy to get wrong:

```python
def top_n(entries: list[dict], n: int) -> list[dict]:
    if n <= 0:
        return []
    by_name = sorted(entries, key=lambda e: e['name'])
    by_score = sorted(by_name, key=lambda e: e['score'], reverse=True)
    return by_score[:n]
```

Three deliberate choices:

1. **`sorted`, not `list.sort`.** `sort()` mutates the caller's list in place; `sorted()` returns a new one. Your no-mutation requirement rules out the in-place version, and it is the bug most implementations ship.
2. **Two passes instead of one composite key.** Python's sort is stable, so sorting by name first and then by score (descending) gives you ties in alphabetical order for free. The one-pass alternative, `key=lambda e: (-e['score'], e['name'])`, works too but negates numbers, which is fine for floats but a trap for anything exotic.
3. **Empty input falls out for free.** `sorted([])` is `[]`, and slicing beyond the end is legal, so `top_n([], 5)` returns `[]` and `top_n(two_entries, 10)` returns both without a guard.

Quick tests:

```python
assert top_n([], 5) == []
assert top_n([{'name': 'b', 'score': 1}, {'name': 'a', 'score': 1}], 1) == [{'name': 'a', 'score': 1}]
original = [{'name': 'x', 'score': 3}]
top_n(original, 1)
assert original == [{'name': 'x', 'score': 3}]
```

If your lists are huge and you only need a few top entries, `heapq.nlargest(n, entries, key=...)` is asymptotically cheaper than sorting, at the cost of subtler tie semantics. For anything under a few hundred thousand entries the sort is simpler and faster in practice."""
    },
    {
        "id": "quant-004",
        "domain": "quantitative",
        "instruction": "A phone plan costs 15 per month plus 0.50 per GB used. Another plan costs 25 per month with 20 GB included and 0.80 per GB beyond that. How many GB per month make the first plan cheaper?",
        "reasoning": """goal: find the usage range where plan A beats plan B.
Understand the problem: two pricing structures, one flat rate per GB, one with a free allowance and a higher overage rate. The crossover is a piecewise comparison.
Break it down: plan A cost(x) = 15 + 0.50x for all x. Plan B cost(x) = 25 for x <= 20, and 25 + 0.80(x - 20) beyond. Plan A is cheaper when 15 + 0.50x < cost_B(x). Within the allowance region (x <= 20) A is 15 + 0.50x and B is flat 25: A cheaper while 0.50x < 10, i.e. x < 20. At x = 20 both are 25. Beyond 20: 15 + 0.50x < 25 + 0.80(x-20) → 15 + 0.50x < 9 + 0.80x → 6 < 0.30x → x > 20, always true beyond 20. Wait, check direction: 25 + 0.8(x-20) at x=21 is 25.8; A at 21 is 25.5. A is still cheaper at 21. Solve 15+0.5x = 25+0.8x-16 → 15+0.5x = 9+0.8x → 6 = 0.3x → x = 20. They are equal at x=20 and A stays cheaper for all x, because beyond 20 the gap 9+0.8x - (15+0.5x) = 0.3x - 6 grows positive for x > 20.
Explore options: direct algebra as above; verify with sample points (x = 10, 20, 21, 40).
Form a plan: write both cost functions, solve the equality, check the regions, verify with numbers.
Execute the plan: at x=10: A=20, B=25 → A cheaper. x=20: A=25, B=25 → equal. x=40: A=35, B=41 → A cheaper. The difference beyond 20 grows by 0.30 per GB, so A never loses after the crossover at 20.
Verify the answer: A is cheaper for all x < 20, equal at exactly 20 GB, and cheaper again for every x > 20. There is no usage level where B is strictly cheaper.
Reflect: the trap here is assuming a usage tier can flip the winner twice. Writing both cost functions and solving once shows B is dominated everywhere; the per-GB rate difference (0.30) decides the asymptote and the flat fee the offset.""",
        "response": """Plan A is cheaper everywhere except exactly 20 GB, where they tie. There is no usage level at which plan B is strictly cheaper.

Write both costs for x GB per month:

- Plan A: 15 + 0.50x
- Plan B: 25 for x ≤ 20, then 25 + 0.80(x − 20)

**Below 20 GB.** A costs 15 + 0.50x versus B's flat 25. A is cheaper while 0.50x < 10, i.e. for all x < 20. At exactly 20 GB both cost 25.

**Above 20 GB.** Set the two equal: 15 + 0.50x = 25 + 0.80(x − 20) = 9 + 0.80x. That gives 6 = 0.30x, so x = 20 again. Beyond 20 GB the gap grows by 0.30 per extra GB in A's favour, so A stays cheaper for every usage level above the crossover.

Spot checks:

| GB | Plan A | Plan B |
|----|--------|--------|
| 10 | 20 | 25 |
| 20 | 25 | 25 |
| 40 | 35 | 41 |

The general shape: when one plan is flat-with-allowance and the other is linear, compare the marginal rates (0.80 vs 0.50). The lower rate always wins at high volume, and the flat fee only shifts where the tie sits. Here the rates and the fee line up so that the tie is a single point, x = 20."""
    },
    {
        "id": "concept-026",
        "domain": "concept",
        "instruction": "What is idempotency in the context of APIs, and why do payment systems care about it so much?",
        "reasoning": """goal: define idempotency for API calls and explain its role in payment systems.
Understand the problem: the term gets used loosely (HTTP methods, database writes, message queues). The precise meaning: an operation is idempotent if performing it once or N times has the same effect on state.
Break it down: in HTTP, GET/HEAD/OPTIONS/PUT/DELETE are idempotent by spec; POST is not. PATCH is idempotent only if the patch itself is. The payment case: a client sends a charge request, the network times out, the client retries. Without idempotency the customer gets charged twice; with an idempotency key the server recognises the retry and returns the original result.
Explore options: explain via HTTP methods; explain via idempotency keys (Stripe-style); explain via database unique constraints. These map to the same concept at different layers.
Form a plan: define it, ground it in HTTP semantics, then walk the payment retry scenario and the idempotency-key mechanism, and mention how queues/contracts enforce it.
Execute the plan: idempotent = f(f(x)) = f(x). Payment flow: client generates a unique key per logical charge, sends it with the request; server stores key → result; on retry with the same key, it replays the stored result instead of executing. This is why Stripe and friends require or support Idempotency-Key headers.
Verify the answer: the definition predicts the behaviour: double-submitting with the same key produces one charge; two different keys produce two charges, which is correct because they are two logical operations.
Reflect: idempotency is the property that makes retries safe over unreliable networks, and it is the reason 'just retry on failure' is only a valid strategy when the operation is idempotent or keyed.""",
        "response": """Idempotent means: performing the operation once or ten times leaves state exactly the same as performing it once. Formally, f(f(x)) = f(x). The opposite, non-idempotent operations (like POST /charge in its raw form) accumulate state with every repeat.

**Where it shows up in HTTP.** The spec declares GET, HEAD, PUT and DELETE idempotent, POST not. That is a semantic promise: retrying a PUT of the same resource is safe; retrying a POST may create a second resource. PATCH is idempotent only when the patch itself is (setting a field, yes; appending, no).

**Why payments care.** Consider the classic failure: your app sends a card charge, the payment provider processes it, and the response is lost to a network timeout. Your app cannot tell 'charged but unsawn' from 'not charged', so a naive retry double-charges the customer. The standard fix is the idempotency key:

1. The client generates a unique key per *logical* charge (one key per intent to charge, not per HTTP request).
2. The key travels with the request (Stripe, for example, uses an `Idempotency-Key` header).
3. The server stores key → result. A retry carrying the same key gets the stored result replayed instead of executing again.

One key, one charge, no matter how many times the request is sent. A *different* key is a new logical operation and charges again, which is the correct behaviour for a genuine second charge.

**The broader pattern.** Message queues apply the same idea: at-least-once delivery means every consumer must be idempotent or deduplicate, otherwise a redelivered message becomes a double side effect. Databases get the same guarantee from unique constraints and upserts. The common thread: over unreliable networks or queues you must assume a message arrives more than once, so either the operation is naturally idempotent or you add a key that makes repeats harmless."""
    },
    {
        "id": "concept-027",
        "domain": "concept",
        "instruction": "Explain the difference between a mutex and a semaphore, and give a concrete situation where using the wrong one would cause a problem.",
        "reasoning": """goal: distinguish mutual exclusion from counting limits and show the failure mode of each swap.
Understand the problem: both serialise access to a resource, but they answer different questions. A mutex asks 'is anyone else in here?' (binary ownership). A semaphore asks 'how many of us may be in here?' (counting).
Break it down: a mutex has an owner thread and must be released by the owner; semaphores are counting gates that any thread may release. Binary semaphore vs mutex: a mutex carries ownership and priority-inheritance options in most languages, and locking twice from the same owner deadlocks or errors, which is a feature for catching bugs.
Explore options: use mutex for protecting one shared structure; use counting semaphore for a pool of interchangeable resources (connections, tokens); show wrong choices: mutex around a pool of 5 connections serialises everything unnecessarily; semaphore used as a lock across owners loses ownership guarantees and can allow a thread to release another's section.
Form a plan: define both, compare, give the two mismatch scenarios, note the binary-semaphore subtlety.
Execute the plan: mutex = ownership + exclusion. Semaphore = capacity. Mismatch 1: a single mutex guarding a 5-slot connection pool makes concurrency 1. Mismatch 2: a plain counting semaphore as a lock: thread A acquires, thread B releases A's section, corrupting A's invariant.
Verify the answer: the definitions predict the failures: capacity mismatch underuses, ownership mismatch breaks mutual exclusion.
Reflect: the mental model: mutex protects an invariant that one writer-at-a-time must hold; semaphore protects a quantity. Most concurrency bugs of this family come from reaching for whichever primitive was used last time.""",
        "response": """A mutex is about **ownership**; a semaphore is about **capacity**.

A mutex (mutual exclusion lock) admits exactly one owner at a time, and the same owner must release it. If the same thread locks it twice, most implementations deadlock or error, which is useful: it surfaces the bug. Mutexes guard an *invariant*: a structure where one writer at a time must hold it.

A counting semaphore admits up to N holders and says nothing about who holds it. Any thread may release. It guards a *quantity*: a pool of interchangeable resources.

**Using a mutex where a semaphore belongs.** You have a pool of 5 database connections and you guard the whole pool with one mutex. Now every acquire/release serialises: you built a 5-lane road with a single toll booth. The right primitive is a counting semaphore initialised to 5 (or a proper pool implementation).

**Using a semaphore where a mutex belongs.** You use a plain counting semaphore as your lock. Thread A acquires it and starts mutating shared state; thread B, seeing the semaphore available (because it was initialised to 2, say), acquires and mutates at the same time. Mutual exclusion is gone, and with it any invariant that assumed one writer. Worse, because release is not ownership-checked, B may release A's section entirely, so a later thread walks in mid-invariant.

One subtlety: a *binary* semaphore looks like a mutex and works for exclusion, but it lacks ownership. It cannot tell you which thread locked it, so it cannot catch double-lock bugs and gives you no priority inheritance on systems that have it. When you want exclusion, use the exclusion primitive; when you want a limit of N, use the counter. The failure of confusing them is rarely a crash; it is either silent loss of mutual exclusion or throughput collapsed to one."""
    },
    {
        "id": "debug-027",
        "domain": "debug",
        "instruction": "My git repository is in a broken state after an interrupted merge: 'git status' says 'You have unmerged paths' and 'fix conflicts and run git commit'. I ran 'git merge --abort' but now the repo says I'm in the middle of a rebase instead. How do I get out of this cleanly?",
        "reasoning": """goal: untangle an interrupted merge that turned into a rebase state and get to a clean tree without losing work.
Understand the problem: git stores operation state in the .git directory (MERGE_HEAD, rebase-merge/, rebase-apply/). An interrupted merge leaves unmerged paths; attempting to abort can surface a leftover rebase state if a rebase was in progress earlier or the abort was interrupted itself.
Break it down: first establish what git actually thinks: git status tells you the operation; ls .git shows the state files. Do not delete anything yet. The safe exit depends on which state is active: merge → git merge --abort; rebase → git rebase --abort; cherry-pick/revert → git cherry-pick --abort.
Explore options: (1) run the matching --abort for the currently reported state. (2) if aborts fail because state is corrupt, inspect .git and use git rebase --quit (keeps current state as-is) vs --abort (restores). (3) worst case, reset --hard to a known commit after stalling: destructive, last resort.
Form a plan: read status, run the right abort, verify clean, then decide whether to redo the operation.
Execute the plan: git status → 'rebase in progress' → git rebase --abort. If that errors with 'no rebase in progress', check ls .git/rebase-merge; if it exists, git rebase --quit leaves HEAD where it is so you can reset deliberately. Verify with git status → clean, git log --oneline -5 matches the expected pre-operation history.
Verify the answer: after the correct abort, git status reports a clean working tree and the branch points at the pre-operation commit. The unmerged paths are gone because abort restores the recorded state.
Reflect: the rule: abort is operation-specific, and git can hold at most one operation state at a time; an aborted merge can expose a previously queued rebase. Read status first, then use the abort that matches the operation it names.""",
        "response": """Git keeps one operation state at a time in `.git`, and `--abort` is operation-specific: it only knows how to undo the operation git currently reports. Your merge abort exposed a rebase that was queued underneath, so now status names a rebase instead of a merge.

Work it in this order:

1. **Read the current state, do not guess.** `git status` tells you which operation is active right now. In your case it says rebase, so the matching exit is `git rebase --abort`. That restores the state git recorded before the rebase started.

2. **If the abort complains** ('no rebase in progress' while status still looks wrong), inspect the state files: `ls .git/rebase-merge .git/rebase-apply`. If they exist, `git rebase --quit` is the surgical exit: it drops the operation state but keeps your working tree and HEAD exactly where they are, so nothing is thrown away. `--abort` instead tries to restore the recorded pre-rebase commit.

3. **Verify before moving on.** `git status` should report a clean tree (or at worst your intended changes staged), and `git log --oneline -5` should match the history you expected before you started. Only then redo the merge deliberately: `git merge <branch>` and resolve conflicts once, committing through to the end.

One rule that prevents most of this: finish or abort the operation git is telling you about before starting another. Every `--abort` undoes exactly one operation, and git will not tell you which operations are stacked underneath a broken state. If you ever do end up with genuinely corrupted state files, `git reset --hard <commit>` recovers, but it discards uncommitted work, so stash or commit first and treat it as the last resort, not the first move."""
    },
    {
        "id": "debug-028",
        "domain": "debug",
        "instruction": "My JavaScript code does: const users = [{name: 'a'}, {name: 'b'}]; const copy = users; copy.push({name: 'c'}); and now users.length is 3. Why did pushing to copy change users, and what is the correct way to duplicate the array?",
        "reasoning": """goal: explain reference semantics in JS assignment and give correct duplication options.
Understand the problem: assignment copies the value of a binding. For objects and arrays the value is a reference, so const copy = users makes two names for one array. push mutates that one array, visible through both names.
Break it down: const prevents rebinding the name, not mutation of the object. Shallow vs deep duplication matters: spread [...users] or users.slice() copies the outer array but keeps element references; structuredClone(users) copies recursively (functions throw); JSON.parse(JSON.stringify(users)) copies data but drops functions and undefined.
Explore options: (1) shallow copy for arrays of primitives. (2) spread or slice for arrays whose elements are immutable. (3) structuredClone or map+spread for nested structures. Choose by how deep the mutation goes.
Form a plan: explain value vs reference binding, show the three duplication levels with trade-offs, verify length isolation.
Execute the plan: const copy = [...users]; copy.push(...) leaves users unchanged (length 2). Nested objects inside still share references unless cloned deeply.
Verify the answer: users.length stays 2 after push on the spread copy; original elements are untouched; test nested case to see sharing persist at depth.
Reflect: the mental model: const binds a name, it does not freeze a value. Every surprise in this family is assignment or mutation crossing a shared reference boundary.""",
        "response": """Because `const copy = users` did not copy the array. It copied the *reference*: both names now point at the same array object. `push` mutates that one object, and you see the change through either name. `const` only prevents rebinding the name, not mutating what it points at.

Pick your duplication level based on how deep the mutation goes:

```javascript
// Shallow copy: new outer array, same element references
const copy = [...users];
const copy2 = users.slice();

// Deep copy of plain data (throws on functions)
const deep = structuredClone(users);
```

`[...users]` fixes your exact case: `copy.push(...)` no longer touches `users`. But be precise about what it buys you. It copies the *outer* array only. If elements were objects, both copies still share those inner objects:

```javascript
const original = [{name: 'a'}];
const copy = [...original];
copy[0].name = 'changed';
original[0].name;  // 'changed' too: same inner object
```

So: shallow copy for arrays of primitives or immutable elements, `structuredClone` (or a map + spread) when elements are nested data you will mutate. The legacy trick `JSON.parse(JSON.stringify(x))` also deep-copies, but silently drops functions, `undefined` and dates become strings, so prefer `structuredClone`, which is available in every current browser and Node 17+.

The general rule: assignment of an object or array copies a reference, not a value. Every surprise in this family is one name mutation crossing a shared boundary."""
    },
    {
        "id": "debug-029",
        "domain": "debug",
        "instruction": "In SQL Server, my query uses WHERE CreatedDate >= '2024-01-01' AND CreatedDate < '2024-02-01' and it returns zero rows, but I can see rows from January in the table. The column is DATETIME. What is the most likely cause and how do I fix it without breaking index usage?",
        "reasoning": """goal: find why a date-range predicate returns nothing despite visible data, while keeping the query sargable.
Understand the problem: the predicate looks correct, so suspicion falls on data or type mismatch: the column may hold a different format, the strings may be interpreted with a session language/dateformat, or the comparison may be doing an implicit conversion that surprises.
Break it down: first check the data, not the query: SELECT MIN(CreatedDate), MAX(CreatedDate) and a sample. Then check the literal's type: SQL Server converts the string to datetime using the session's language and dateformat; a client sending '2024-01-01' under a language expecting 'YYYY' vs 'MDY' can misparse or error. Also check the column really is what it claims (sys.columns) and that the app is not passing a parameter typed differently.
Explore options: (1) use unambiguous literals: 'YYYYMMDD' or ISO 'YYYY-MM-DDTHH:MM:SS' which are language-independent. (2) parameterise with a datetime2 parameter. (3) avoid functions on the column (KEEPFILTERS/sargability) by keeping the half-open range as written.
Form a plan: inspect min/max and a January sample, test the literal conversion, switch to an unambiguous form or parameters, re-run and confirm row count matches a COUNT probe.
Execute the plan: SELECT COUNT(*) WHERE CreatedDate >= '20240101' AND CreatedDate < '20240201' (unambiguous). Compare with the original. Confirm the half-open range stays sargable: no functions applied to CreatedDate, so an index seek is still possible.
Verify the answer: with the unambiguous literal or a properly typed parameter, the row count matches the visible January rows. EXPLAIN/SHOWPLAN shows an index seek if an index exists.
Reflect: date-string literals in T-SQL inherit session settings; half-open ranges (>= start, < end) are the portable correct shape and stay index-friendly because no transformation is applied to the column.""",
        "response": """The predicate shape is right (half-open range, sargable). The suspect is the *literal*: in T-SQL, a date string is converted using the session's language and `DATEFORMAT`, so `'2024-01-01'` can parse differently, or fail to match, depending on how your client connection is configured.

Diagnose before changing anything:

```sql
SELECT MIN(CreatedDate), MAX(CreatedDate), COUNT(*) FROM YourTable;
SELECT TOP 5 CreatedDate FROM YourTable ORDER BY CreatedDate;
```

If January rows exist but the count with your predicate is zero, test the literal conversion directly:

```sql
SELECT CAST('2024-01-01' AS datetime), CAST('20240101' AS datetime);
```

Fix, in order of preference:

1. **Unambiguous literals.** `'YYYYMMDD'` (`'20240101'`) and the ISO form `'2024-01-01T00:00:00'` are language-independent per SQL Server docs. Use those instead of `'2024-01-01'` when the session language is uncertain.
2. **Parameters.** Send a `datetime2` parameter from your application instead of a string. This removes the conversion question entirely and is the robust fix for app code.
3. **Keep the half-open range.** `>= start AND < end` is the correct shape and stays sargable: no function is applied to `CreatedDate`, so an index seek is still possible. Do not 'fix' it by wrapping the column in `CAST` or `CONVERT`; that kills index usage and turns a seek into a scan.

If the min/max probe shows the dates are not actually where you think (wrong year, wrong column, view vs table), the query was never the problem. Check the data first; it is faster than debugging the predicate."""
    },
    {
        "id": "factual-031",
        "domain": "factual",
        "instruction": "What is the difference between the mole concept and Avogadro's number, and how do chemists use both in stoichiometry?",
        "reasoning": """goal: separate the unit (mole) from the count constant (Avogadro's number) and show how they work together.
Understand the problem: the terms get used interchangeably, but one is a base unit and the other is a fixed count attached to it.
Break it down: the mole (mol) is the SI base unit for amount of substance, defined since the 2019 SI redefinition as exactly 6.02214076e23 specified elementary entities. Avogadro's number is that count; Avogadro's constant is 6.02214076e23 per mole with units. The definition is exact by fiat, no longer tied to 12 g of carbon-12.
Explore options: explain via the 2019 redefinition; show a stoichiometry example (2 H2 + O2 -> 2 H2O) converting mass to moles to molecules; note molar mass as the bridge.
Form a plan: define mole, define Avogadro constant, show the bridge (molar mass), work one example.
Execute the plan: n = m/M; N = n * NA. Example: 36 g water = 2 mol = about 1.2e24 molecules.
Verify the answer: the example balances: 2 mol H2O needs 2 mol H2 (4 g) and 1 mol O2 (32 g), mass conserved.
Reflect: the mole is to chemistry what a dozen is to eggs: a counting unit scaled for atoms. The 2019 definition made the count exact, which is why molar mass constants now carry small uncertainties instead of defining them.""",
        "response": """The mole is a **unit**; Avogadro's number is the **count** that unit fixes. Mixing them up is like confusing 'dozen' with 'twelve': one is a quantity you measure, the other is the definition of the quantity.

**The mole (mol).** Since the 2019 SI redefinition, one mole is exactly 6.02214076 × 10²³ specified elementary entities (atoms, molecules, ions, electrons). It is one of the seven SI base units, measuring amount of substance. Before 2019 it was defined via 12 grams of carbon-12; the redefinition made the count exact by fiat.

**Avogadro's constant.** 6.02214076 × 10²³ mol⁻¹: the number of entities per mole, with units. Avogadro's *number* is the bare count; the constant is number-per-mole. In practice both terms are used loosely, but the constant-with-units is the precise one.

**How they combine in stoichiometry.** The mole converts between mass (what you weigh) and count (what reacts), with molar mass as the bridge:

```text
n = m / M          (moles = mass / molar mass)
N = n × N_A        (entities = moles × Avogadro's constant)
```

Example: 36 g of water is 2 mol (M = 18 g/mol), which is about 1.2 × 10²⁴ molecules. Balanced equation 2 H₂ + O₂ → 2 H₂O: 2 mol of water requires 2 mol of H₂ (4 g) and 1 mol of O₂ (32 g). Mass in, mass out; the coefficients are mole ratios, which is the entire point of the unit.

The everyday analogy that sticks: a mole is chemistry's dozen, scaled so that counting atoms becomes weighing instead of counting one by one."""
    },
    {
        "id": "factual-032",
        "domain": "factual",
        "instruction": "What actually happened during the 2008 financial crisis in simple terms, and what role did mortgage-backed securities play?",
        "reasoning": """goal: give an accurate causal chain from US housing to global crisis, with MBS at the centre.
Understand the problem: the crisis is often misremembered (e.g. as purely a bank failure or purely subprime). Need the mechanism: cheap credit → housing bubble → subprime lending → MBS/CDOs mispriced as AAA → leverage → loss realization → interbank freeze → bailouts.
Break it down: MBS pool mortgages; tranches split risk; rating agencies gave AAA to tranches built on subprime; CDOs squared the exposure; banks held each other's paper; when US house prices fell from 2006, defaults cascaded, MBS values collapsed, leveraged banks could not meet obligations (Lehman Sept 2008), credit markets froze, governments intervened.
Explore options: timeline narrative; mechanism-first; analogy-first (hot potato). Mechanism-first is clearest.
Form a plan: state the trigger, the securitisation chain, the leverage and freeze, the policy response, and the debated points (who to blame, regulation response: Dodd-Frank, Basel III).
Execute the plan: write the chain in six steps; name Lehman, AIG, TARP; note that causes are contested between loose credit, rating failures, leverage and regulation.
Verify the answer: the chain is consistent with the official record (Financial Crisis Inquiry Commission report 2011 lists multiple causes).
Reflect: honesty about contested causation matters more than a single clean villain narrative.""",
        "response": """The short version: cheap credit inflated a US housing bubble; when house prices fell, the mortgages underneath collapsed, and the financial system's plumbing, built to move those mortgages around the world, transferred the losses to banks everywhere at the same moment.

**The chain, step by step:**

1. **Cheap credit and a housing boom (2000s).** Low interest rates and lax lending let house prices climb nationally. Lenders increasingly approved borrowers who could not afford the loans once teaser rates reset: subprime mortgages.

2. **Securitisation.** Banks bundled thousands of mortgages into mortgage-backed securities (MBS) and sold slices to investors worldwide. A second layer, collateralised debt obligations (CDOs), repackaged even the risky leftovers. The theory was that diversification across many borrowers made the whole safer.

3. **Ratings said AAA.** Agencies gave top ratings to tranches built on subprime paper, so pension funds, banks and insurers abroad bought them as safe. Nobody had priced correlated risk: when every US house falls together, diversification across borrowers fails.

4. **Leverage and the freeze.** Banks had bought each other's paper and funded holdings with short-term borrowing. From 2007, subprime defaults rose, MBS values fell, and banks stopped trusting each other's balance sheets. No trust, no lending: the interbank market seized up.

5. **Lehman, September 15, 2008.** The largest US bankruptcy at the time. Its collapse proved the system could let a big bank fail, and credit markets effectively stopped. AIG needed a bailout because it had sold insurance (credit default swaps) against MBS it could not pay.

6. **Response.** Government bailouts (TARP in the US), rate cuts, nationalisations in several countries; later regulation: Dodd-Frank in the US, Basel III globally, forcing banks to hold more capital.

**What is contested:** the causes. The official Financial Crisis Inquiry Commission (2011) listed a convergence: a collapse in mortgage-lending standards, securitisation mispriced by ratings and investors, leverage, and regulatory gaps. Whether it was greedy lending, opaque complexity, or missing rules is a political argument as much as an economic one; the mechanism above is agreed even where blame is not."""
    },
    {
        "id": "plan-024",
        "domain": "plan",
        "instruction": "Plan how I would migrate a small team's shared spreadsheet-based workflow (sales tracking in Google Sheets) into a proper database-backed app without disrupting the sales team during the transition.",
        "reasoning": """goal: a migration plan that keeps the sales team productive and de-risks the cutover.
Understand the problem: the deliverable is a plan, not code. Constraints: small team, live data, non-technical users, no disruption window available.
Break it down: phases must be additive before they are substitutive: read the sheets, run the app in parallel, switch over, retire the sheets. The risky parts are data migration fidelity and user trust.
Explore options: (1) big-bang cutover: fast but risky. (2) parallel run with weekly reconciliation: slower, safe. (3) strangle-fig pattern: app grows feature by feature while sheets stay source of truth until parity. Strangle-fig is the standard answer for this situation.
Form a plan: define phases, data migration steps, validation, rollback, training, and success criteria.
Execute the plan: phase 0 audit the sheets (columns, formulas, who edits what); phase 1 schema + import with validation report; phase 2 parallel run, app read-only mirror of sheets; phase 3 app becomes write path, sheets become read-only export; phase 4 archive. Validate row counts, checksums on key columns, user acceptance on top-5 daily tasks. Rollback = flip write path back; keep it possible for two weeks.
Verify the answer: plan covers data fidelity, user adoption, rollback; each phase has an exit criterion.
Reflect: the failure mode of these projects is skipping the parallel run to save time; the reconciliation report is what buys user trust.""",
        "response": """Use the strangler-fig pattern: let the new app grow around the sheets while they stay the source of truth, then flip the write path once the app earns it. Five phases, each with an exit criterion:

**Phase 0: Audit (1 week).** Map every sheet: columns, formulas, who edits what, which numbers leadership actually reads. Interview the top three users on their daily tasks; those become your acceptance tests. Exit criterion: written spec of every workflow the sheets support.

**Phase 1: Schema and import (1 week).** Model the data in a database (even SQLite or Postgres starts fine). Write the importer, then validate: row counts per sheet, checksums on key columns, a diff report the users can read. Never migrate blindly; the report is what proves fidelity. Exit criterion: users sign off that the imported data matches what they see today.

**Phase 2: Parallel run (2 to 4 weeks).** App goes live read-only, mirroring the sheets. Sales keeps working in Sheets exactly as before. Weekly reconciliation between the two sources catches schema and logic bugs early, with zero disruption. Exit criterion: four consecutive weeks where the app's numbers match the sheets.

**Phase 3: Flip the write path.** Sheets become read-only exports; the app becomes the only place data is written. This is the moment of truth: do it at a quiet point in the sales cycle, announce it, and keep the rollback plan live for two weeks (re-point the write path back to sheets; it is a one-line config change if you built phase 2 with a mirror). Exit criterion: two clean weeks with no rollback.

**Phase 4: Retire and archive.** Export the final sheets state, archive it, delete write access. Celebrate; then schedule the follow-up: the app will accumulate its own sheet-like habits (people asking for export columns), so fold those into the roadmap.

Two rules that decide success: never skip the parallel run to save time, and let the users define acceptance, not you. The reconciliation report in phase 1 and 2 is what converts sceptical sales staff into advocates; without it, cutover day is a trust event you will spend months repairing."""
    },
    {
        "id": "plan-025",
        "domain": "plan",
        "instruction": "I run a small self-hosted service (a notes app) for about 30 users. Plan how I would set it up so that a single disk failure cannot lose data, without spending more than roughly one evening per month on maintenance.",
        "reasoning": """goal: a backup and resilience plan that survives one disk loss and fits a ~1h/month budget.
Understand the problem: constraints are harsh: one disk, one evening a month. Redundancy across disks on one machine does not protect against machine loss; the answer must include an off-machine copy.
Break it down: threat model: disk failure (RAID helps only against same-machine disk failure, and degrades gracefully if you also back up), machine failure (needs offsite), accidental delete (needs history/snapshots), ransomware (needs immutable/offline copy). Cheap plan: nightly automated backup to a second physical disk or NAS plus one offsite copy (B2/S3/rsync.net), with monthly restore test.
Explore options: (1) 3-2-1: three copies, two media, one offsite. (2) snapshots + remote replication. (3) pure cloud sync. 3-2-1 with scripted restore test is the best effort-per-risk.
Form a plan: define copies, schedule, retention, monthly test ritual, and what to do when the test fails.
Execute the plan: copy 1: live data. Copy 2: second disk/NAS, nightly, 30-day retention, versioned. Copy 3: offsite, weekly, 90-day retention, immutable if available. Monthly ritual: restore a random file and the whole app from backup, verify, log it. Automation: cron/systemd timer + restic or rsync; alerting on failure (healthchecks dead-man switch).
Verify the answer: simulate disk loss (unplug/cordon), restore within RTO; the monthly test proves the chain end to end.
Reflect: the failure mode of home backups is untested backups; the restore test is the whole plan.""",
        "response": """Run 3-2-1 with a monthly restore test, and automate everything so your evening goes to the test, not to the plumbing.

**The three copies:**

1. **Live data** on the service's disk. This is not a backup; it is the thing being backed up.
2. **Second copy, different physical media:** a second disk in the machine, a NAS, or an external SSD. Nightly automated (cron/systemd timer), versioned, 30-day retention so accidental deletes are recoverable. Versioning matters: plain rsync mirrors deletions straight through.
3. **Offsite copy:** object storage (B2, S3) or a cheap remote (rsync.net), weekly, 90-day retention, immutable or versioned bucket if the provider offers it. This is the copy that survives fire, theft and total machine loss. Ransomware threat model: the offsite copy with object-lock or an offline external you unplug after each run is what actually saves you.

**The maintenance ritual, ~1 hour a month:**

- Restore drill: pull a random file *and* the whole app from the offsite copy onto a scratch machine, verify it opens, log the time taken. An untested backup is a hope, not a plan.
- Check the dead-man switch: a service like healthchecks.io that alerts you when the nightly job has *not* run. Silent failure is the enemy; alerting on absence is what makes one evening a month honest.
- Rotate: confirm retention windows are doing their job and the offsite copy still fits its quota.

**What this buys you:** a single disk failure costs you nothing (copy 2 covers it, restore in minutes). Machine loss costs you the offsite copy restore, hours at worst. The plan deliberately does not chase RAID, in-band dedup or fancy replication: with 30 users and one evening a month, the restore-tested chain above is the best effort-to-risk ratio. If the service ever grows critical, the upgrade path is obvious: add an offsite replica of the second copy and shorten the test interval."""
    }
]


def main() -> None:
    rows = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines() if line.strip()]
    existing = {row["id"] for row in rows}
    added = 0
    for row in NEW_ROWS:
        if row["id"] in existing:
            continue
        rows.append(row)
        added += 1
    OUT.write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n", encoding="utf-8")
    print(f"added {added} rows, total {len(rows)}")


if __name__ == "__main__":
    main()
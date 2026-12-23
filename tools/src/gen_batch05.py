#gen_batch05.py
import json
from pathlib import Path

OUT = Path("datasets/synthetic-reasoning.jsonl")

NEW_ROWS = [
    {
        "id": "python-012",
        "domain": "python",
        "instruction": "My helper function is defined as def add_item(item, cache=[]). It works on the first call but the cache keeps growing across completely separate uses of the function. What is happening and what is the correct pattern?",
        "reasoning": """goal: explain the mutable default argument trap and give the idiomatic fix.
Understand the problem: default argument values are evaluated once, when the def statement executes, not on each call. The default list object is created at function definition time and the same object is shared by every call that does not pass cache explicitly.
Break it down: the user sees the cache grow across separate uses. That is not a bug in their calling code; it is the language semantics. Any mutable default (list, dict, set, or a custom object with __iadd__/__setitem__) accumulates state across calls. The failure mode is silent and grows over time, which is why it is a classic.
Explore options: (1) None sentinel: def add_item(item, cache=None): cache = [] if cache is None else cache. (2) Freeze the default with an immutable tuple or frozenset where the use allows it. (3) functools.partial to bind a fresh container per logical use. Option 1 is the standard idiom (PEP 600-style guidance and the Python tutorial both recommend it) and works for every type.
Form a plan: explain the evaluation-time semantics, give the None sentinel fix, and show how to demonstrate the difference with a test.
Execute the plan: def add_item(item: str, cache: list[str] | None = None) -> list[str]:
    cache = [] if cache is None else cache
    cache.append(item)
    return cache
Each call without an explicit cache now gets a fresh list. Calls that pass a cache deliberately still share it, which is the intended use of the parameter.
Verify the answer: add_item('a'); add_item('b') returns ['b'] the second time, not ['a','b']. The shared-state behaviour can be confirmed with f.__defaults__ inspecting the stored default.
Reflect: the rule generalises: never put a mutable object in a default argument. The None sentinel keeps the default honest while still allowing callers to inject their own container.""",
        "response": """You found the mutable default argument trap. Default values are evaluated once, when the `def` statement runs, so `cache=[]` creates one list that every call shares. Any mutation (append, key assignment) persists across calls for the whole lifetime of the process.

The standard fix is the `None` sentinel:

```python
def add_item(item: str, cache: list[str] | None = None) -> list[str]:
    cache = [] if cache is None else cache
    cache.append(item)
    return cache
```

Now each call without an explicit cache gets a fresh list, and callers can still pass a shared container on purpose when they want accumulation.

Two things worth knowing:
1. This applies to any mutable default: `[]`, `{}`, `set()`, or dataclass instances with state. Immutable defaults (`None`, numbers, strings, tuples of immutables) are safe.
2. You can see the shared state directly: after defining the broken version, `add_item.__defaults__` shows the one list, and it grows as you call the function.

The rule to remember: mutable objects in default arguments are a shared-state bug waiting to happen, because the default is created at definition time, not at call time."""
    },
    {
        "id": "python-013",
        "domain": "python",
        "instruction": "I have def make_multipliers(n=2): return lambda x: x * n in a loop: fns = [make_multipliers() for _ in range(3)], and all three functions return x * 2 where 2 was the last value passed. Explain and fix.",
        "reasoning": """goal: explain late binding of closures over loop variables and fix it three ways.
Understand the problem: the lambdas close over the name n in make_multipliers's scope. In the user's actual failing code n is a loop variable in the enclosing function, and closures capture names, not values, so every lambda looks up n at call time and sees its final value.
Break it down: there are two related mechanisms. (1) Late binding: a closure refers to the variable, so if the variable is reassigned after the lambda is created, all closures see the new value. (2) Definition-time vs call-time: default arguments are evaluated at definition time, which freezes a value per lambda if you use them.
Explore options: (1) bind via a default argument: lambda x, n=n: x * n. (2) functools.partial(mul, ...) style binding. (3) generate each closure with a factory that takes n as a parameter (make_multipliers already is a factory, so this only fails if the loop rebinds one variable). Option 1 is the smallest fix and teaches the mechanism.
Form a plan: explain the name-capture mechanism, give the default-argument fix, and show the factory version which is cleanest when the function is already parameterised.
Execute the plan:
fns = [make_multipliers(n=i) for i in range(3)]  # works: each call binds a fresh n
The failing version reuses one variable or one binding. The factory pattern already supports it; the caller just has to pass distinct values per call.
Verify the answer: [f(10) for f in fns] should give [0, 10, 20] for n=0,1,2, not three copies of the last n. Test it.
Reflect: the general rule: closures capture variables, not values. When a loop creates closures, bind explicitly with a default argument or make sure each closure gets its own binding.""",
        "response": """Closures capture names, not values. The lambdas do not store `n`; they look it up when they are called. If `n` is a loop variable or gets rebound, every closure sees whatever `n` holds at call time, which is the last value.

Three fixes, smallest first:

```python
# 1. bind at definition time with a default argument
fns = [lambda x, n=i: x * n for i in range(3)]

# 2. use the factory properly: a fresh binding per call
def make_multipliers(n: int = 2):
    return lambda x: x * n

fns = [make_multipliers(i) for i in range(3)]

# 3. functools.partial keeps the values frozen
from functools import partial
fns = [partial(operator.mul, i) for i in range(3)]
```

Option 1 works but is a well-known code smell; reviewers flag `n=i` in a lambda. Option 2 is the cleanest when you already have a factory function: each call creates a new scope with its own `n`. Option 3 avoids closures entirely.

The test that proves it: `[f(10) for f in fns]` should give three different results. If they are all the same, a closure is still capturing one shared name."""
    },
    {
        "id": "python-014",
        "domain": "python",
        "instruction": "Compare a dataclass, a NamedTuple, and a plain dict for a record with fixed fields (id, name, price). When is each the right choice, and show the dataclass version with a frozen instance.",
        "reasoning": """goal: pick the right record type and justify it.
Understand the problem: all three hold structured data but differ in mutability, validation, type checking, and API. The choice matters for correctness, not style.
Break it down: dict: untyped keys, mutable, fast to build from JSON, no attribute access, typos in keys are runtime KeyErrors. NamedTuple: typed fields, immutable, tuple unpacking and indexing work, no defaults flexibility beyond class-level defaults, no validation hooks, cheap. dataclass: typed fields, defaults via field(default_factory=...), can be frozen for immutability, can validate in __post_init__, supports inheritance, best ergonomics for most records.
Explore options: dict for data that arrives untyped from JSON and is reshaped constantly; NamedTuple when rows are tuples-like and you want immutability plus positional access; frozen dataclass when you want a typed, immutable record with validation and a stable public API.
Form a plan: give the dataclass example the user asked for (frozen), then a decision rule for each of the three.
Execute the plan:
from dataclasses import dataclass

@dataclass(frozen=True)
class Product:
    id: int
    name: str
    price: float
p = Product(1, "cable", 9.99)  # p.price works; p.price = 1.0 raises FrozenInstanceError
Verify: frozen=True makes assignment raise dataclasses.FrozenInstanceError, which is the point: fixed records should not mutate silently. field(default_factory=list) covers mutable field defaults, the same trap as mutable default arguments.
Reflect: the deciding questions are: do fields have types (yes for dataclass/NamedTuple), should records be immutable (frozen dataclass or NamedTuple), does anything index or unpack positionally (NamedTuple).""",
        "response": """For a fixed record with typed fields, a frozen dataclass is usually the right default. Here is the comparison.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Product:
    id: int
    name: str
    price: float

p = Product(1, "cable", 9.99)
p.price = 1.0  # dataclasses.FrozenInstanceError
```

When each fits:
- **Frozen dataclass**: typed fields, immutable, `field(default_factory=...)` for mutable defaults, `__post_init__` for validation, inheritance works. Use it for domain records you own.
- **NamedTuple**: same immutability and typing, but also tuple-like: `id, name, price = p`, positional access, works anywhere a sequence is expected. Lighter weight; no validation hook, no inheritance of fields beyond the base. Use when records flow through tuple-shaped APIs.
- **dict**: untyped keys, mutable, trivially produced by `json.loads`. Use for untrusted or schema-less data at the boundary (parsing input), then convert to a dataclass once it is inside your code. Typos in dict keys are silent until they are `KeyError`s at runtime; typos in dataclass attribute names fail at the attribute lookup or at your type checker.

The migration pattern most codebases converge on: dicts at the edges (JSON, HTTP), typed records in the core. The dict is a transport format, not a domain model."""
    },
    {
        "id": "python-015",
        "domain": "python",
        "instruction": "What is the difference between using a bare except:, catching Exception, and catching specific exceptions? Show the failure mode of each and the recommended pattern for a library function that calls a network API.",
        "reasoning": """goal: separate the three exception-catching strategies and pick the right one for a network call.
Understand the problem: bare except catches BaseException, which includes KeyboardInterrupt and SystemExit. That means Ctrl-C and sys.exit() get swallowed and the program cannot be stopped cleanly. except Exception catches everything user-level but hides bugs: typos (NameError, AttributeError), logic errors, and programming mistakes all become the same 'something failed' branch.
Break it down: the failure modes: (1) bare except breaks control flow and debugging. (2) except Exception makes bug-hunting harder and often logs a misleading message. (3) specific exceptions (requests.exceptions.ConnectionError, Timeout) let the caller decide and keep real bugs loud. There is also the re-raise pattern: catch, do cleanup, re-raise.
Explore options: for a library calling a network API the contract should be: translate transport errors into your own domain exception with context (which URL, which retry count), and let unexpected errors propagate. Never swallow; always log with exc_info or chain with 'from'.
Form a plan: give the failure mode of each, then the recommended pattern: try/except with specific exceptions, translate to a domain error, preserve the original with 'from', and re-raise what you cannot handle.
Execute the plan:
class ApiError(Exception): ...
def fetch(url: str) -> str:
    try:
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        return resp.text
    except requests.exceptions.Timeout as e:
        raise ApiError(f"timeout fetching {url}") from e
    except requests.exceptions.ConnectionError as e:
        raise ApiError(f"connection failed for {url}") from e
Verify: KeyboardInterrupt still stops the program; a typo inside the try (NameError) is not masked; the caller sees ApiError with the URL context.
Reflect: the rule of thumb: catch what you can handle meaningfully, translate at module boundaries, re-raise everything else. Bare except is almost never correct; except Exception is occasionally correct at a top-level handler (CLI entry point, worker loop) where the program must survive anything.""",
        "response": """The three differ in what they let through, and that is exactly what makes them behave differently.

- **`except:` (bare)** catches `BaseException`, which includes `KeyboardInterrupt` and `SystemExit`. Ctrl-C gets swallowed, the program cannot exit cleanly, and tracebacks hide the real error. Almost never correct.
- **`except Exception`** catches every user-level exception, including your own bugs: `NameError`, `AttributeError`, `TypeError`. It turns typos into silent 'it failed' branches, which is why bug reports say 'nothing happens'. Occasionally correct at a top-level handler (CLI entry, worker loop) where surviving is the goal.
- **Specific exceptions** (`TimeoutError`, `requests.exceptions.ConnectionError`, `KeyError`) catch only what you can actually handle. Real bugs stay loud.

For a library function calling a network API, the recommended pattern is: catch the transport errors you expect, translate them into your own domain exception, and chain with `from` so the original cause is preserved:

```python
class ApiError(Exception): ...

def fetch(url: str) -> str:
    try:
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        return resp.text
    except requests.exceptions.Timeout as e:
        raise ApiError(f"timeout fetching {url}") from e
    except requests.exceptions.ConnectionError as e:
        raise ApiError(f"connection failed for {url}") from e
```

The caller now handles one exception type with full context (which URL failed) instead of guessing from a bare catch. Anything unexpected, a `NameError` inside the `try` for example, propagates and stays visible. That is the point: catch narrowly, translate at the boundary, re-raise what you cannot handle."""
    },
    {
        "id": "python-016",
        "domain": "python",
        "instruction": "Explain why isinstance(x, (int, float)) and type(x) == int are different, and when each should be used. Also: what does it mean that type checks and isinstance interact with class hierarchies?",
        "reasoning": """goal: distinguish the two type checks and the hierarchy interaction.
Understand the problem: type(x) == int checks exact identity of the type object; isinstance(x, int) checks whether x's type is int or a subclass. For bool, type(True) == int is False but isinstance(True, int) is True, because bool is a subclass of int. That single example shows why the distinction matters.
Break it down: exact-type checks are brittle under inheritance: they reject every subclass, so a custom IntEnum or bool fails. isinstance honours the Liskov substitution principle: any int behaves like an int, subclass included. The trade-off: exact checks can be faster and can reject things you did not intend to accept; isinstance is the Pythonic default.
Explore options: use isinstance for anything that might legitimately be a subclass; use type(x) is T only when the contract truly requires the exact type (rare, e.g. serialising by exact type name). For dispatch, prefer duck typing or protocol checks over both.
Form a plan: give the bool example, state the rule, mention that isinstance accepts a tuple of types and that type checks in big if/elif ladders usually signal a design that wants polymorphism.
Execute the plan: isinstance(True, int) -> True; isinstance(True, bool) -> True; type(True) == int -> False. The hierarchy is the whole story: isinstance walks it, exact comparison does not.
Verify: write a quick test with a subclass of int and check both predicates.
Reflect: the deeper lesson: type checks are code smells when they gate behaviour. If you find yourself writing isinstance ladders, the fix is usually a method on the class, not a better predicate.""",
        "response": """`type(x) == int` asks 'is x exactly an int object?'; `isinstance(x, int)` asks 'is x an int or an instance of a subclass of int?'. The difference is inheritance, and the cleanest example is `bool`:

```python
isinstance(True, int)     # True  (bool subclasses int)
type(True) == int          # False
isinstance(True, bool)     # True
```

Use `isinstance` almost always. It honours the class hierarchy: a subclass of `int` behaves like an `int` everywhere, so a function that accepts ints should accept them too. `type(x) == T` rejects every subclass, which is brittle: your own `IntEnum`, a `bool`, or a user's subclass all fail the check.

Two practical notes:
1. `isinstance(x, (int, float, Decimal))` accepts a tuple of types, which is why 'exact type' comparisons in if/elif ladders usually want `isinstance` instead.
2. If you find yourself writing type checks to dispatch behaviour, that is usually a design signal: the fix is a method on the class (polymorphism), not a better predicate. Duck typing and `typing.Protocol` are the tools for 'I only need it to behave like an int/iterable/etc.'

Rule: `isinstance` for behaviour, exact `type` checks only when the contract genuinely requires the exact type (rare, e.g. serialising by type name)."""
    },
    {
        "id": "python-017",
        "domain": "python",
        "instruction": "What is the difference between *args and **kwargs in a function signature, and when should you use them? Show a wrapper that forwards arguments correctly.",
        "reasoning": """goal: explain *args/**kwargs semantics and the correct forwarding pattern.
Understand the problem: *args collects extra positional arguments into a tuple; **kwargs collects extra keyword arguments into a dict. They are used both to accept unknown arguments (decorators, forwarding wrappers) and to define variadic APIs.
Break it down: in a signature, def f(*args, **kwargs) means: positional extras go to the tuple args (in order), keyword extras go to the dict kwargs (by name). Order matters: parameters before *args are positional-or-keyword, parameters after *args can only be keyword. A keyword-only marker is a bare * in the signature.
Explore options: forwarding wrapper: def wrapper(*args, **kwargs): return inner(*args, **kwargs) passes everything through untouched. Better: functools.wraps for decorators. Over-use: signatures that are just (*args, **kwargs) give no information to the caller or the type checker.
Form a plan: explain the collection semantics, give the forwarding pattern, warn about opacity.
Execute the plan:
def log_call(func):
    def inner(*args, **kwargs):
        print(f"calling {func.__name__} with {args} {kwargs}")
        return func(*args, **kwargs)
    return inner
Verify: calling the wrapped function with positional and keyword args works, and the wrapper sees both.
Reflect: *args/**kwargs are for APIs whose shape is not known at definition time: decorators, proxies, compatibility shims. For ordinary functions, named parameters are self-documenting and type-checkable.""",
        "response": """`*args` collects any extra positional arguments into a tuple; `**kwargs` collects any extra keyword arguments into a dict. In a signature like `def f(*args, **kwargs)`, positional extras land in `args` in order, keyword extras land in `kwargs` keyed by name.

The forwarding pattern (decorators, proxies, compatibility shims):

```python
def log_call(func):
    def inner(*args, **kwargs):
        print(f"calling {func.__name__} with {args} {kwargs}")
        return func(*args, **kwargs)
    return inner

@log_call
def add(a: int, b: int = 0) -> int:
    return a + b

add(1, b=2)  # wrapper sees args=(1,), kwargs={'b': 2}
```

When to use them:
- **Decorators and wrappers**: you must forward every argument without knowing the target's signature. `(*args, **kwargs)` is the correct tool here.
- **Variadic APIs**: `def f(*items)` for 'accept any number of positionals', `def f(**options)` for 'accept any number of options'.
- **Avoid** them for ordinary functions. A signature that is only `(*args, **kwargs)` tells the caller nothing and gives type checkers nothing to check. Named parameters are the documentation.

One subtlety: parameters after `*args` become keyword-only, and a bare `*` in a signature forces everything after it to be keyword-only. That is a feature: `def connect(*, host, port)` makes the required arguments impossible to pass positionally by accident."""
    },
    {
        "id": "python-018",
        "domain": "python",
        "instruction": "My function reads config.json at import time and a test that imports the module fails when the file is missing. Explain why import-time side effects are a problem and show how to restructure with a lazy loader.",
        "reasoning": """goal: explain import-time side effects and fix with a lazy loader.
Understand the problem: code at module top level runs once, when the module is first imported. Reading a file there means every import of the module depends on that file existing, including tests, and the failure mode is an ImportError or FileNotFoundError far from the cause. It also makes the module untestable: you cannot monkeypatch the config because it is already read.
Break it down: import-time side effects break: (1) testability (no injection point), (2) ordering (import order determines behaviour), (3) failure locality (the error appears wherever the module is first imported, not where config is needed). The fix: defer the work to first use, cache the result, and make the dependency explicit.
Explore options: (1) lazy loader function with a module-level cache. (2) functools.lru_cache on the loader. (3) dependency injection: pass the config into functions that need it. Option 1 plus 3 combined is the standard structure.
Form a plan: show the broken pattern, the lazy loader, and how tests then inject a fake config.
Execute the plan:
_config: dict[str, object] | None = None

def load_config() -> dict[str, object]:
    global _config
    if _config is None:
        with open("config.json") as f:
            _config = json.load(f)
    return _config
Verify: importing the module no longer touches the filesystem; calling load_config() in a test with a missing file raises at call time, which the test can handle or mock; with lru_cache the loader becomes even simpler.
Reflect: the general rule: modules should be inert. Work at import time is work at the wrong time. Exceptions: registering plugins, setting up logging, defining constants. Everything else belongs in a function called explicitly.""",
        "response": """Import-time side effects run at the wrong moment: the moment someone first imports your module, not the moment you need the data. Reading `config.json` at module top level means:

1. Every import of the module, including tests, now depends on that file existing, and the error surfaces wherever the import happens, not where the config is used.
2. There is no injection point: you cannot monkeypatch the config because it was already read.
3. Import order becomes behaviour: whichever module is imported first determines what the config holds.

The fix is a lazy loader with a cached result:

```python
import json

_config: dict[str, object] | None = None

def load_config() -> dict[str, object]:
    global _config
    if _config is None:
        with open("config.json") as f:
            _config = json.load(f)
    return _config
```

Now the file is only touched when `load_config()` is actually called, tests can replace `_config` or mock the loader, and a missing file fails at the call site with a clear traceback instead of at some unrelated import.

An even leaner version uses `functools.lru_cache`:

```python
from functools import lru_cache

@lru_cache(maxsize=1)
def load_config() -> dict:
    with open("config.json") as f:
        return json.load(f)
```

The general rule: modules should be inert. Work at import time is work at the wrong time. The exceptions are things that must happen once per process: registering plugins, configuring logging, defining constants. Everything else belongs in a function that is called explicitly."""
    },
    {
        "id": "python-019",
        "domain": "python",
        "instruction": "Show a robust pattern for reading a CSV file that may contain malformed rows (missing columns, wrong types), and explain why csv.DictReader with strict mode and per-row error handling beats opening the file and splitting on commas.",
        "reasoning": """goal: design a CSV reader that survives malformed rows.
Understand the problem: naive line.split(',') breaks on quoted fields containing commas, escaped quotes, and embedded newlines. The csv module handles quoting per RFC 4180. DictReader maps header names to values; strict mode raises csv.Error on wrong field count. Types are still strings, so conversion needs explicit handling.
Break it down: two failure classes: structural (wrong number of fields: csv.Error under strict, or None-filled missing values) and type (int('abc') raises ValueError). Handle each per row: skip or collect errors, do not abort the whole file.
Explore options: (1) csv.DictReader with strict=True and try/except per row. (2) csv.reader for positional data. (3) pandas for large files (overkill for correctness-focused reading). Option 1 is the robust default.
Form a plan: give the reader, collect bad rows with line numbers, explain the trade-offs.
Execute the plan:
import csv

def read_rows(path: Path) -> tuple[list[dict[str, str]], list[tuple[int, str]]]:
    good: list[dict[str, str]] = []
    bad: list[tuple[int, str]] = []
    with path.open(newline="") as f:
        reader = csv.DictReader(f, strict=True)
        for row in reader:
            try:
                good.append(validate(row))
            except (csv.Error, ValueError, KeyError) as e:
                bad.append((reader.line_num, str(e)))
    return good, bad
Verify: a file with a quoted comma field, a short row, and a non-numeric price is read; good rows are returned, bad rows are reported with line numbers.
Reflect: newline='' matters on Windows for embedded newlines. strict=True turns silent truncation into an error. Per-row error collection beats aborting: a 100k-row file with one bad row should not lose the other 99,999.""",
        "response": """`line.split(',')` is wrong for CSV because quoted fields can contain commas, escaped quotes, and embedded newlines. The `csv` module implements RFC 4180 quoting correctly. The robust reading pattern collects errors per row instead of aborting the whole file:

```python
import csv
from pathlib import Path

def read_rows(path: Path) -> tuple[list[dict[str, str]], list[tuple[int, str]]]:
    good: list[dict[str, str]] = []
    bad: list[tuple[int, str]] = []
    with path.open(newline="") as f:
        reader = csv.DictReader(f, strict=True)
        for row in reader:
            try:
                good.append(normalise(row))
            except (csv.Error, ValueError, KeyError) as e:
                bad.append((reader.line_num, str(e)))
    return good, bad
```

Key points:
- `newline=""` on open: required on Windows so embedded newlines inside quoted fields survive.
- `strict=True`: raises `csv.Error` on rows with the wrong field count instead of silently truncating.
- Per-row `try/except`: one malformed row does not lose the other 99,999. Each bad row is reported with its line number via `reader.line_num`.
- `DictReader` gives `{header: value}` dicts, so missing columns are `KeyError`s you catch per row, and type conversion (`int(row["price"])`) happens where you validate, with the error attributed to the row.

For positional data use `csv.reader` instead. For very large files where correctness matters less than throughput, `pandas` with `dtype=` and `on_bad_lines` is the trade-off. The principle in all cases: parse with the right tool, handle errors per row, and keep the line number with every failure."""
    },
    {
        "id": "python-020",
        "domain": "python",
        "instruction": "Explain how to handle a KeyboardInterrupt gracefully in a long-running script, and why 'except:' plus a bare pass is the wrong response to it.",
        "reasoning": """goal: graceful shutdown on Ctrl-C and correct exception hygiene.
Understand the problem: KeyboardInterrupt is a BaseException subclass raised when the user presses Ctrl-C. A bare except catches it and hides it, so the script either keeps running or exits without cleanup. The correct response: catch KeyboardInterrupt at the top level, run cleanup, exit with a well-known code (128 + SIGINT convention, or 1).
Break it down: BaseException includes KeyboardInterrupt, SystemExit, GeneratorExit. Catching Exception does NOT catch KeyboardInterrupt (good: you usually want Ctrl-C to work). Catching bare Exception in a worker loop is acceptable at a top-level supervisor; catching it inside library code is not.
Explore options: (1) top-level try/except KeyboardInterrupt with cleanup. (2) signal.signal(SIGINT, handler) for fine control. (3) atexit handlers for cleanup. Option 1 is simplest and portable.
Form a plan: show the pattern, explain exit codes, warn about swallowing.
Execute the plan:
def main() -> int:
    try:
        run()
    except KeyboardInterrupt:
        print("interrupted, cleaning up")
        return 130
    return 0

if __name__ == "__main__":
    sys.exit(main())
Verify: Ctrl-C prints the message, cleanup runs, exit code 130 (128+2) signals interruption to the shell.
Reflect: the exception hygiene rule: never catch BaseException subclasses by accident. Use except Exception when you must catch broadly, and reserve KeyboardInterrupt handling for the top level where cleanup belongs.""",
        "response": """`KeyboardInterrupt` is a `BaseException` subclass raised when the user presses Ctrl-C. Two things follow from that:

1. `except:` (bare) catches it, which means Ctrl-C silently does nothing or the script exits without cleanup. That is the wrong response to an interruption.
2. `except Exception` does NOT catch it, which is usually what you want for ordinary error handling.

The correct pattern is a top-level handler that cleans up and exits with a known code:

```python
import sys

def main() -> int:
    try:
        run()
    except KeyboardInterrupt:
        print("interrupted, cleaning up")
        return 130
    return 0

if __name__ == "__main__":
    sys.exit(main())
```

Exit code 130 follows the shell convention of 128 + signal number (SIGINT = 2), so `echo $?` shows the interruption to anything watching, like a supervisor or a Makefile.

Rules of thumb:
- Catch `Exception`, never `BaseException`, in library code. `BaseException` subclasses include `KeyboardInterrupt`, `SystemExit`, and `GeneratorExit`; catching them by accident hides real control flow.
- Catch `KeyboardInterrupt` only at the top level (your `main`, your worker loop) where cleanup belongs.
- If you need finer control, `signal.signal(signal.SIGINT, handler)` works, but it is platform-dependent and rarely worth it for a script."""
    },
    {
        "id": "python-021",
        "domain": "python",
        "instruction": "What does the 'with' statement guarantee that a manual try/finally does not, and what are the edge cases where with is the wrong tool? Cover contextlib.contextmanager and why __exit__ returning True matters.",
        "reasoning": """goal: explain what with guarantees and when it is the wrong tool.
Understand the problem: with guarantees __exit__ runs even on exception or return, exactly like try/finally. The guarantee is identical; what with adds is that the guarantee is expressed where the resource is acquired, not in a separate block. The user asks what with guarantees beyond try/finally: the honest answer is: nothing more, but it is less error-prone because the cleanup is tied to the acquisition.
Break it down: try/finally: you must write the finally block manually and remember to close; if you forget, the resource leaks. with: the context manager owns cleanup. Edge cases where with is wrong: resources that must outlive the block (a file handle you keep), managers whose __exit__ suppresses exceptions (returning True), and async resources (need async with / asyncio).
Explore options: contextlib.contextmanager turns a generator into a manager: yield gives the resource, code after yield runs cleanup, exceptions are thrown into the generator at the yield point. That is how you write a manager without a class.
Form a plan: state the guarantee, the equivalence with try/finally, the async caveat, and the __exit__ return value semantics.
Execute the plan:
from contextlib import contextmanager

@contextmanager
def timer():
    start = time.perf_counter()
    try:
        yield
    finally:
        print(time.perf_counter() - start)
Verify: the finally inside the generator runs even when the with body raises, because the exception is thrown into the generator at the yield.
Reflect: __exit__ returning True suppresses the exception; False/None re-raises. A manager that returns True swallows errors silently, which is a bug factory unless intentional.""",
        "response": """`with` guarantees exactly what `try/finally` guarantees: the context manager's `__exit__` runs on normal exit, on exception, and on return. It guarantees nothing more than that, but it is less error-prone, because the cleanup is expressed at the point of acquisition instead of in a separate block you must remember to write.

```python
with open("data.csv") as f:        # closes on every path
    process(f)

# equivalent, but you must write the finally yourself
f = open("data.csv")
try:
    process(f)
finally:
    f.close()
```

The generator version via `contextlib.contextmanager` is often the cleanest way to write a manager:

```python
from contextlib import contextmanager

@contextmanager
def timer():
    start = time.perf_counter()
    try:
        yield
    finally:
        print(f"took {time.perf_counter() - start:.3f}s")
```

Exceptions raised inside the `with` body are thrown into the generator at the `yield`, so the `finally` in the manager runs even on failure. That is the whole trick.

Edge cases where `with` is the wrong tool:
- Resources that must outlive the block (a file you keep reading from). The manager closes it at block end and your later use fails.
- `async with` for async resources: a sync `with` on an async manager raises, and vice versa.
- Managers whose `__exit__` returns a truthy value suppress the exception. A manager that returns `True` swallows errors silently; that is a bug factory unless the suppression is intentional (e.g. a fallback path).

Rule: use `with` whenever a resource has a well-defined end; use manual `try/finally` only when the resource genuinely outlives the block."""
    },
]

# ── validate and append ──────────────────────────────────────────────────────────
existing = [json.loads(l) for l in OUT.open()]
existing_ids = {r["id"] for r in existing}
new_ids = {r["id"] for r in NEW_ROWS}
overlap = existing_ids & new_ids
if overlap:
    raise SystemExit(f"Duplicate IDs: {overlap}")

for r in NEW_ROWS:
    assert r.get("id") and r.get("domain") and r.get("instruction") and r.get("reasoning") and r.get("response")
    assert len(r["reasoning"].split()) >= 20, f"{r['id']}: reasoning too short"

with OUT.open("a") as f:
    for r in NEW_ROWS:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

print(f"Appended {len(NEW_ROWS)} rows. Total: {len(existing) + len(NEW_ROWS)}")
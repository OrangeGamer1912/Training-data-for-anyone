#gen_batch07.py
import json
from pathlib import Path

OUT = Path("datasets/synthetic-reasoning.jsonl")

NEW_ROWS = [
    {
        "id": "python-022",
        "domain": "python",
        "instruction": r"Write an async retry decorator for a function that makes flaky network calls. It must retry only a configurable tuple of transient exception types, use exponential backoff with full jitter, never swallow asyncio.CancelledError, support an optional overall timeout for all attempts plus sleeps, and preserve the wrapped function's metadata and signature.",
        "reasoning": r"""goal: build an async retry decorator with bounded attempts, jittered backoff, cancellation safety and an optional total deadline.
decompose: four separate concerns have to compose correctly. Attempts control how many times the coroutine may run. Backoff controls the delay between attempts and must stop after the final failure. Cancellation safety requires catching Exception rather than BaseException, because asyncio.CancelledError inherits from BaseException in Python 3.8+. The overall timeout must wrap the entire attempt-and-sleep loop; timing each attempt separately would let total elapsed time grow without bound.
full jitter: sleeping for random.uniform(0, cap) spreads retries from many clients instead of synchronising them on the same doubling schedule. cap = min(max_delay, base_delay * 2**attempt), so attempt 0 waits at most base_delay, attempt 1 at most 2 * base_delay, and so on.
timeout semantics: asyncio.timeout (Python 3.11+) cancels the inner coroutine when the budget expires and converts that internal cancellation into TimeoutError. An external cancellation of the caller is still propagated as CancelledError, not converted, which is the required behaviour.
metadata: functools.wraps copies __name__, __doc__, __module__, __qualname__, __annotations__ and sets __wrapped__, so inspect.signature follows the original function. Validation at decoration time catches attempts < 1 and negative delays immediately rather than at call time.
edge cases: if retry_on does not include the raised exception, it propagates on the first attempt. If the last allowed attempt fails with a transient error, re-raise immediately without sleeping. A timeout that occurs while waiting in asyncio.sleep cancels the sleep and ends the whole retry sequence.
verify: test eventual success on attempt 3, no retry for a non-matching ValueError, timeout covering a slow call inside the budget, task cancellation remaining a CancelledError with only one call, and inspect.signature equality through the wrapper.""",
        "response": r"""```python
import asyncio
import functools
import random

def async_retry(
    attempts: int = 3,
    base_delay: float = 0.1,
    max_delay: float = 2.0,
    timeout: float | None = None,
    retry_on: tuple[type[Exception], ...] = (TimeoutError, ConnectionError),
):
    if attempts < 1:
        raise ValueError("attempts must be at least 1")
    if base_delay < 0 or max_delay < 0:
        raise ValueError("delays must be non-negative")

    def decorator(fn):
        @functools.wraps(fn)
        async def wrapper(*args, **kwargs):
            async def run():
                for attempt in range(attempts):
                    try:
                        return await fn(*args, **kwargs)
                    except Exception as exc:
                        if not isinstance(exc, retry_on) or attempt == attempts - 1:
                            raise
                        cap = min(max_delay, base_delay * (2 ** attempt))
                        await asyncio.sleep(random.uniform(0.0, cap))
                raise AssertionError("unreachable")

            if timeout is None:
                return await run()
            async with asyncio.timeout(timeout):
                return await run()

        return wrapper

    return decorator
```

Key points about the implementation:

- `except Exception` deliberately does not catch `asyncio.CancelledError`, `KeyboardInterrupt` or `SystemExit` (all `BaseException` subclasses), so cancellation is never retried or swallowed.
- Full jitter uses `random.uniform(0, cap)` rather than adding a small jitter to a fixed delay; that breaks up retry storms when many clients fail together.
- `asyncio.timeout(timeout)` wraps the whole loop, so time spent retrying and sleeping both count against the same budget. It converts its own expiry into `TimeoutError` while leaving external cancellation as `CancelledError`.
- Failed final attempts re-raise immediately, and `functools.wraps` preserves the wrapped function's name, documentation, annotations and signature.
- Example: `@async_retry(attempts=4, base_delay=0.2, timeout=5, retry_on=(TimeoutError, ConnectionError))` retries only those two transient errors and gives up after roughly five seconds total."""
    },
    {
        "id": "python-023",
        "domain": "python",
        "instruction": r"Write atomic_write_text(path, text, encoding='utf-8') so replacing a file never leaves half-written contents if the process crashes or a write fails. Explain the fsync steps, what the guarantee covers, and what it does not cover.",
        "reasoning": r"""goal: make replacing a text file crash-safe on a local POSIX filesystem and state the exact limits of that guarantee.
decompose: a direct open(path, 'w') truncates the destination before writing, so a crash leaves an empty or partial file. The safe pattern is write to a temporary file in the same directory, flush and fsync its contents, atomically rename it over the destination with os.replace, then fsync the directory so the rename itself survives a crash.
same directory: os.replace is atomic only when source and destination are on the same filesystem. Creating the temporary file with dir=target.parent guarantees that, and avoids EXDEV from moving across mount points.
permissions: mkstemp creates a file with mode 0600. If the destination already exists, read its permission bits and apply them to the temporary file before replacing it, so replacement does not unexpectedly tighten access.
cleanup: wrap the whole operation in try/except BaseException. If anything fails before the rename succeeds, unlink the temporary file when it still exists; ignore FileNotFoundError because after a successful os.replace there is no temporary name left to remove.
fsync ordering: fsync(file) makes the data and file metadata durable before the rename becomes visible. os.replace then swaps the directory entry atomically. fsync(directory_fd) persists that directory entry change; without it a power loss shortly after rename can revert to the old name on some filesystems. Readers see either the old complete file or the new complete file, never a partially written one.
limits: this protects one file, not a group of files (no multi-file transaction). It cannot defend against a filesystem that lies about fsync, network filesystems with weaker rename semantics, or concurrent writers (without locking, last replace wins). It also does not preserve ownership, ACLs, extended attributes or hard links; those need explicit handling if required. fsync on a directory is POSIX-specific; this implementation targets POSIX filesystems where it is supported, and a platform that rejects it would need to skip or handle that final call after the atomic replace.""",
        "response": r"""```python
import os
import stat
import tempfile
from pathlib import Path


def atomic_write_text(
    path: str | os.PathLike[str],
    text: str,
    encoding: str = "utf-8",
) -> None:
    target = Path(path)
    directory = target.parent
    try:
        mode = stat.S_IMODE(os.stat(target).st_mode)
    except FileNotFoundError:
        mode = None

    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{target.name}.", suffix=".tmp", dir=directory
    )
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline="") as file:
            file.write(text)
            file.flush()
            os.fsync(file.fileno())
        if mode is not None:
            os.chmod(tmp_name, mode)
        os.replace(tmp_name, target)
        dir_fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise
```

The steps are ordered for crash safety:

1. **Temporary file in the same directory.** `tempfile.mkstemp(..., dir=directory)` creates a unique name on the same filesystem, which is required for an atomic rename.
2. **Write, flush, `fsync(file)`.** The data is forced to disk before the destination name points at it, so a crash cannot expose partial contents.
3. **Preserve mode and `os.replace`.** The old permission bits are copied to the temporary file, then `os.replace(tmp_name, target)` atomically swaps the directory entry.
4. **`fsync` the directory.** This makes the rename durable. Readers see the old file or the new file, never a half-written one.
5. **Cleanup on failure.** Any exception before a successful replace removes the temporary file and re-raises, leaving the original destination untouched.

What it covers and what it does not: it covers one file on a local POSIX filesystem against partial writes and crashes between write and rename. It does not make a group of files atomic, preserve ownership, ACLs or extended attributes, or fix a filesystem that ignores `fsync`. Concurrent writers without an external lock can still race, with the last rename winning. `fsync` on a directory is POSIX-specific; on a platform where it is unsupported, that final call needs to be skipped or handled separately, because the rename itself has already happened atomically."""
    },
    {
        "id": "python-024",
        "domain": "python",
        "instruction": r"Write chunks(iterable, size) that lazily yields lists of at most size items, raises ValueError for size <= 0, works with infinite iterators, and does not read ahead more than one batch. Explain why zip(*[iter(iterable)]*size) is a trap when the input length is not a multiple of size.",
        "reasoning": r"""goal: implement a lazy fixed-size batching generator with correct handling of the final partial batch and no over-consumption.
decompose: iter(iterable) creates an iterator. itertools.islice(it, size) pulls at most size items from it; converting that slice to a list gives the next batch without consuming anything beyond that batch. Repeating until islice returns an empty list yields the final shorter batch naturally when the iterator runs out.
why not the zip trick: [iter(it)] * size creates a list of size references to the same iterator. zip(*that_list) pulls one item per reference for each output tuple, which gives full batches of size items, but zip stops as soon as any iterator is exhausted. On the final partial batch it has already consumed the remaining 1..size-1 items and then discards them because zip cannot produce a complete tuple. That is both data loss and read-ahead past the last complete batch.
laziness details: the outer chunks function validates size and returns an inner generator, so constructing the iterator consumes no source items. On the first next() call, islice pulls exactly size items (unless the source ends sooner), then the list is yielded. A caller that requests one batch causes at most size source pulls; nothing further is consumed until the next iteration. Infinite iterators work because islice stops after size even though the source never ends.
correctness: size <= 0 raises ValueError immediately at call time, before any iterator is created or consumed, otherwise islice/loop semantics quickly become nonsensical. The walrus expression while batch := list(islice(it, size)) loops while the batch is non-empty; an empty source yields nothing, and a size larger than the remaining source yields one short batch. Python 3.12's itertools.batched offers similar behaviour and returns tuples, but the explicit version shows the mechanism and keeps the requested list type on older versions.
complexity: total time O(n) for n source items; memory is O(size) per yielded batch plus the underlying iterator. Each item is pulled and yielded exactly once.""",
        "response": r"""```python
from collections.abc import Iterable, Iterator
from itertools import islice
from typing import TypeVar

T = TypeVar("T")


def chunks(iterable: Iterable[T], size: int) -> Iterator[list[T]]:
    if size <= 0:
        raise ValueError("size must be positive")

    def generate() -> Iterator[list[T]]:
        it = iter(iterable)
        while batch := list(islice(it, size)):
            yield batch

    return generate()
```

Why the popular one-liner fails:

```python
zip(*[iter(iterable)] * size)  # drops the final short batch
```

`[iter(it)] * size` stores `size` references to the *same* iterator. `zip` pulls one item through each reference to build a tuple, so the first batches look correct. On the last batch, however, the iterator runs out after `size - 1` items; `zip` stops instead of yielding a short tuple, and the items it already pulled are gone. It has consumed the tail and dropped it. If you cap the input with something that itself tracks consumption, you can also see read-ahead beyond the batch you asked for.

`islice(it, size)` pulls at most `size` items and never consumes past the current batch. When the source ends, the list built from `islice` is shorter, and it is still yielded; after that it is `[]` and the loop ends. The outer function validates `size` immediately and returns the inner generator, so `chunks([1], 0)` raises `ValueError` right away while valid calls stay lazy: constructing the iterator consumes nothing, and requesting one batch pulls at most `size` items even from an infinite iterator.

Examples:

```python
assert list(chunks([1, 2, 3, 4, 5], 2)) == [[1, 2], [3, 4], [5]]
assert list(chunks([], 3)) == []
assert list(chunks([1, 2, 3], 10)) == [[1, 2, 3]]

# infinite input: take only the first three batches
from itertools import islice
def naturals():
    n = 0
    while True:
        yield n
        n += 1

assert list(islice(chunks(naturals(), 4), 3)) == [
    [0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 10, 11]
]
```"""
    },
    {
        "id": "python-025",
        "domain": "python",
        "instruction": r"Is functools.lru_cache safe to use from multiple threads? Explain what its internal lock protects, why the wrapped function can still run twice for the same key concurrently, and show a single-flight pattern that prevents duplicate work.",
        "reasoning": r"""goal: state lru_cache's thread-safety guarantee precisely, explain the duplicate-computation gap, and provide a correct single-flight wrapper.
lru_cache facts: CPython's _lru_cache_wrapper protects cache hits, misses, eviction bookkeeping and the linked-list update with an internal lock, so concurrent dict/list corruption cannot happen and using the wrapper from multiple threads is documented as thread-safe. The lock is not held while the user function executes: holding a global lock around arbitrary slow functions would serialise unrelated keys and risk deadlock if the function re-enters the cache.
duplicate-call gap: two threads can both look up the same missing key, both see a miss, release the cache lock, and invoke the wrapped function concurrently. When each finishes, the cache stores a result (last writer wins); both callers receive a value, but the expensive function ran twice. This is a cache stampede or thundering-herd miss, not memory corruption. The Python docs explicitly warn that the wrapped function may be called more than once if another thread calls before the initial completion is cached.
single-flight design: keep a cache dict and an inflight dict guarded by one threading.Lock. Under the guard, return an existing cached value, or join an existing in-flight Future, or create a Future and become the owner. Release the guard before calling fn so other keys continue independently. On success, store the value in the cache, remove the inflight entry, resolve the Future, and return. On any BaseException, remove the inflight entry, set the exception on the Future so waiters do not hang, and re-raise. Waiters call future.result() outside the guard and therefore share both the single successful result and the single failure.
subtleties: Future.result() returns the same object to all callers, so the cached value should be immutable or treated as read-only. The demonstration keeps an unbounded cache for clarity; production code should combine single-flight with a bounded policy or TTL. If the owner is cancelled or raises, the entry is cleared so a later call can retry. If the wrapped function uses recursive calls with the same arguments, single-flight would self-deadlock; that is a known constraint of coalescing in-flight calls.""",
        "response": r"""`functools.lru_cache` is safe across threads, but it does **not** guarantee one execution per key. Its internal lock protects cache bookkeeping: lookups, insertions, the LRU linked-list update and eviction. The wrapped function itself runs outside that lock, because holding a global lock during arbitrary user code would serialise unrelated keys and invite deadlocks. So two threads can miss the same key at the same time, both call the function, and both receive results; the cache ends up with whichever result was stored last. This is a cache stampede, not corruption.

To collapse concurrent misses into one execution, add single-flight coordination:

```python
import functools
import threading
from concurrent.futures import Future


def single_flight(fn):
    cache = {}
    inflight = {}
    guard = threading.Lock()

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        key = (args, tuple(sorted(kwargs.items())))
        with guard:
            if key in cache:
                return cache[key]
            future = inflight.get(key)
            owner = future is None
            if owner:
                future = Future()
                inflight[key] = future

        if not owner:
            return future.result()

        try:
            value = fn(*args, **kwargs)
        except BaseException as exc:
            with guard:
                inflight.pop(key, None)
            future.set_exception(exc)
            raise
        else:
            with guard:
                cache[key] = value
                inflight.pop(key, None)
            future.set_result(value)
            return value

    return wrapper
```

How it works:

- One short-held lock protects only the `cache` and `inflight` dicts; it is never held while `fn` runs.
- The first caller for a missing key becomes the owner and creates a `Future`. Later callers find the same `Future`, release the lock and block in `future.result()`, so they do not call `fn`.
- Success stores the value once and wakes all waiters. Any exception (including cancellation) removes the in-flight entry and sets the exception on the `Future`, so waiters do not hang and a later call may retry.
- Keys need to be hashable; `kwargs` are sorted for a stable key. The cache shown is unbounded for clarity; production use usually adds a TTL or size bound.

The wrapped call must not recursively call itself with the same arguments: the owner would wait on its own in-flight future and deadlock. That is the main constraint of single-flight. `lru_cache` alone is the right tool when duplicate rare misses are acceptable; single-flight is for expensive or rate-limited work where duplicate calls are harmful."""
    },
    {
        "id": "python-026",
        "domain": "python",
        "instruction": r"Explain why super() in a diamond inheritance hierarchy is not just 'call the parent class', and show a correct cooperative mixin pattern where each class passes **kwargs up the MRO. What breaks if one class fails to call super() or hardcodes its parent?",
        "reasoning": r"""goal: explain MRO-directed super calls and demonstrate cooperative multiple inheritance with keyword arguments.
MRO mechanics: for Child(Left, Right) where both inherit from Base, Python's C3 linearization gives Child -> Left -> Right -> Base -> object. A zero-argument super() inside Left resolves to the next class after Left in the MRO of type(self), which is Right, not necessarily Left's lexical base Base. Thus every class in the cooperative chain gets one turn, and Base appears once.
cooperative protocol: each class consumes the keyword arguments it owns, passes the remaining **kwargs onward with super().__init__(**kwargs), and accepts its own arguments as keyword parameters with defaults. Base calls super().__init__(**kwargs), which eventually reaches object.__init__ with an empty kwargs dict. Unknown keywords reach object and raise TypeError, which is the desired loud failure for a typo.
why hardcoding breaks: calling Base.__init__(self, ...) directly in both Left and Right runs Base twice, bypasses any mixin between them in the MRO, and breaks classes that expect a linear cooperative chain. Failing to call super() in one branch terminates the chain early, so Base or a later mixin never initialises; which class gets skipped depends on the MRO of the final subclass, making the bug subtle. Requiring positional-only parameters or omitting **kwargs from a mixin also breaks when an earlier class passes a keyword intended for a later sibling.
ordering: a class can do work before or after super().__init__; doing post-initialisation work after super() composes in reverse MRO order as the call stack unwinds. The implementation appends its label after super() returns, producing ['Base', 'Right', 'Left', 'Child'].
verify: construct Child(left=False, right=True), check both attributes and the log order, and inspect Child.__mro__ to confirm Base appears once and role order is Child, Left, Right, Base, object. Also note object.__init__ rejects leftover unknown kwargs, which catches misspelled constructor arguments.""",
        "response": r"""`super()` does not mean “call my lexical parent”. With no arguments it means “call the next class after me in the MRO of `type(self)`”. In a diamond, that next class can be a sibling mixin rather than the base class.

Here is a cooperative pattern:

```python
class Base:
    def __init__(self, **kwargs):
        self.log = []
        self.log.append("Base")
        super().__init__(**kwargs)


class Left(Base):
    def __init__(self, left=True, **kwargs):
        super().__init__(**kwargs)
        self.log.append("Left")
        self.left = left


class Right(Base):
    def __init__(self, right=True, **kwargs):
        super().__init__(**kwargs)
        self.log.append("Right")
        self.right = right


class Child(Left, Right):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.log.append("Child")


c = Child(left=False, right=True)
assert c.log == ["Base", "Right", "Left", "Child"]
assert [cls.__name__ for cls in Child.__mro__] == [
    "Child", "Left", "Right", "Base", "object"
]
```

Why this works:

- `Child.__mro__` is `Child, Left, Right, Base, object`. `Child` calls `super()`, which enters `Left`. `Left` calls `super()`, which enters **`Right`**, not `Base`, because `Right` comes next in the MRO. `Right` then enters `Base`, and `Base` enters `object`.
- Each class consumes the keyword arguments it owns (`left`, `right`) and forwards the rest. `Base` initialises shared state once and forwards to `object`, which rejects leftover unknown keywords with a `TypeError`.
- Work placed before `super().__init__()` runs in MRO order; work placed after it runs in the reverse direction as the stack unwinds. The log here reflects the post-super unwind.

What breaks with the wrong style:

```python
class BrokenLeft(Base):
    def __init__(self, **kwargs):
        Base.__init__(self, **kwargs)   # bypasses Right entirely
        self.log.append("BrokenLeft")
```

Hardcoding `Base.__init__` skips any class between `BrokenLeft` and `Base` in the MRO and can initialise `Base` multiple times when several branches do it. Omitting the `super()` call in `Right` stops the chain before `Base`, so shared state is never created. Omitting `**kwargs` from a mixin also breaks the handoff when an earlier class forwards a keyword meant for a later class.

Rule of thumb: in cooperative hierarchy classes, accept the arguments you need as keywords, pass `**kwargs` to `super().__init__`, and never call a specific base class directly unless you deliberately want to bypass the MRO (which is rarely correct)."""
    },
    {
        "id": "python-027",
        "domain": "python",
        "instruction": r"Implement a reusable descriptor BoundedInt that validates integer attributes on assignment with min/max bounds, works on multiple classes and attribute names without repeating code, raises TypeError/ValueError appropriately, and explain __set_name__ and why storing values on the descriptor itself is a bug.",
        "reasoning": r"""goal: implement a validating data descriptor that automatically learns its attribute name and stores values per instance.
descriptor protocol: an object with __get__ and __set__ is a data descriptor. Class access calls __get__(None, owner), which returns the descriptor itself. Instance access calls __get__(instance, owner), which reads the value from the instance. Assignment calls __set__(instance, value) and can validate before storing.
__set_name__: Python calls __set_name__(owner, name) once on each descriptor found in a class body during class creation. That gives the descriptor the attribute name without the caller passing a string duplicating the variable name. From it, the descriptor derives a private storage name such as _target. If the same descriptor instance is deliberately shared by two attributes, __set_name__ is called for each and the second call overwrites self.name/self.storage; the usual safe pattern is one descriptor instance per field (target = BoundedInt(...), offset = BoundedInt(...)). Sharing one instance across fields would alias both fields to the later storage name.
per-instance storage: storing the value in self.value on the descriptor would make every instance of every class using that descriptor share one slot, so setting thermostat A changes thermostat B. Values belong on the instance (or in an instance dict/slots), while configuration (minimum, maximum, name) belongs in the descriptor. Storing in instance.__dict__ under self.storage keeps instances independent; using setattr works for normal objects and for classes whose slots include the storage name.
validation: bool is a subclass of int in Python, so isinstance(True, int) is True. Rejecting bool explicitly prevents True/False sneaking in as 1/0 for an integer field. Check type before range checks so TypeError is raised for non-integers and ValueError for integers outside the configured bounds. Validate minimum <= maximum in the constructor.
edge cases: reading before assignment raises AttributeError from getattr, which is appropriate. Class-level access returns the descriptor, allowing introspection of bounds. Deleting is not implemented, so del raises AttributeError; that is fine for a value that must always exist after assignment, or a __delete__ method could be added.""",
        "response": r"""```python
class BoundedInt:
    def __init__(self, minimum: int, maximum: int):
        if minimum > maximum:
            raise ValueError("minimum cannot exceed maximum")
        self.minimum = minimum
        self.maximum = maximum

    def __set_name__(self, owner, name):
        self.name = name
        self.storage = f"_{name}"

    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        return getattr(instance, self.storage)

    def __set__(self, instance, value):
        if not isinstance(value, int) or isinstance(value, bool):
            raise TypeError(f"{self.name} must be an int")
        if not self.minimum <= value <= self.maximum:
            raise ValueError(
                f"{self.name} must be between {self.minimum} and {self.maximum}"
            )
        setattr(instance, self.storage, value)


class Thermostat:
    target = BoundedInt(10, 30)
    offset = BoundedInt(-5, 5)


class Score:
    value = BoundedInt(0, 100)


t = Thermostat()
t.target = 22
t.offset = -2
s = Score()
s.value = 90

assert t.target == 22 and t.offset == -2 and s.value == 90
assert Thermostat.target.name == "target"
assert Thermostat.target.storage == "_target"
```

How the pieces work:

- **`__set_name__`** is called automatically by Python when the owning class is created. The descriptor learns that its attribute is `target`, `offset` or `value`, so you do not repeat the name as a constructor argument. Use a separate descriptor instance per attribute; if one instance is reused for two names, the second `__set_name__` call overwrites the first name and both fields alias the same storage.
- **Per-instance storage.** Values live in `instance.__dict__` under `_target` etc., never in the descriptor. If the descriptor stored `self.value = ...`, it would be class-level shared state: assigning to `t.target` would also change every other `Thermostat` instance.
- **Validation order.** `bool` is a subclass of `int`, so the type check explicitly rejects `True`/`False` before checking bounds. Non-integers raise `TypeError`; integers outside `[minimum, maximum]` raise `ValueError`.
- **Attribute access.** Access through the class (`Thermostat.target`) calls `__get__(None, Thermostat)` and returns the descriptor for introspection. Access through an instance returns the stored value or raises `AttributeError` if it has not been assigned yet.

One caveat: this descriptor is not automatically compatible with `__slots__` unless the generated storage name (for example `_target`) is included in the slots tuple. For regular classes using `__dict__`, it works unchanged across any number of classes and fields."""
    },
    {
        "id": "python-028",
        "domain": "python",
        "instruction": r"Explain how contextvars.ContextVar behaves across asyncio tasks and asyncio.to_thread. If middleware sets a request ID, will a child coroutine and a worker thread created by to_thread see it? What about a plain threading.Thread, and how do you propagate context explicitly?",
        "reasoning": r"""goal: describe context propagation for asyncio tasks, to_thread and raw threads, and show explicit propagation with copy_context.
contextvars basics: a Context is a mapping from ContextVar to values. The current context is per-thread/task execution context. Setting a ContextVar mutates the current Context; reading it checks the current context, falling back to the variable's default.
asyncio tasks: asyncio.Task captures a copy of the current context when the task is created. Each task runs in its own copied context, so changes in the parent after create_task do not appear inside an already-created task, and changes inside the child do not leak back to the parent. Coroutines awaited directly without creating a new task share the current context because they run in the same task.
asyncio.to_thread: to_thread is documented to run the function in a separate thread and propagate the current context. Internally it calls copy_context() on the calling thread and runs the function via ctx.run inside the default ThreadPoolExecutor. The worker sees a snapshot of the caller's context at the moment to_thread is called; modifications made inside the worker stay inside that copied context and do not flow back to the event loop. Repeated to_thread calls each capture the current caller context at their own call time.
plain threading.Thread: a newly created OS thread starts with an empty Context, so a ContextVar read there returns its default, not the value from the parent thread. ThreadPoolExecutor worker threads behave the same way for raw submit loops: context is not automatically transferred. Python deliberately does not copy thread-local-like context into raw threads because sharing one Context object across concurrent threads is unsafe.
explicit propagation: call contextvars.copy_context() to snapshot the current context, then run the target with ctx.run(func, *args) inside the thread. Create a fresh copy per thread; a single Context cannot be entered concurrently by two threads (RuntimeError). For executors, submit ctx.run, target, ...; for asyncio, asyncio.to_thread already does the copy, and passing ctx.run as well is redundant. Also note Context.run is not async-aware: do not call ctx.run around a coroutine expecting it to keep that context across awaits; for tasks, create the task inside ctx.run or set variables before create_task.
verify: in an async main, set req-123, create child task, overwrite to req-456; child sees req-123, to_thread sees req-456. A raw thread sees None; wrapping its target in copy_context().run lets it see the captured value. Changes inside to_thread do not change the calling context.""",
        "response": r"""`ContextVar` values live in a `Context`, and each execution unit gets its own context copy:

```python
import asyncio
import contextvars
import threading

request_id = contextvars.ContextVar("request_id", default=None)


async def read_id():
    return request_id.get()


def read_from_thread():
    return request_id.get()


async def main():
    request_id.set("req-123")
    task = asyncio.create_task(read_id())     # copies context at creation
    request_id.set("req-456")                 # does not affect existing task
    assert await task == "req-123"

    # to_thread copies the caller's context at call time
    assert await asyncio.to_thread(read_from_thread) == "req-456"

    request_id.set("req-789")
    assert await asyncio.to_thread(read_from_thread) == "req-789"

    # A plain threading.Thread starts with an empty context
    result = {}

    def worker():
        result["plain"] = request_id.get()

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()
    assert result["plain"] is None

    # Explicit propagation with a fresh context copy
    request_id.set("req-explicit")

    def explicit_worker():
        result["explicit"] = request_id.get()

    ctx = contextvars.copy_context()
    thread = threading.Thread(target=ctx.run, args=(explicit_worker,))
    thread.start()
    thread.join()
    assert result["explicit"] == "req-explicit"


asyncio.run(main())
```

Summary of the rules:

- **`asyncio.create_task`**: captures a copy of the current context at task creation. Parent changes after creation are not visible inside the task, and changes inside the task do not leak back to the parent. Plain `await` of a coroutine in the same task shares the current context.
- **`asyncio.to_thread`**: explicitly copies the caller's context and runs the function with `copy_context().run` in a worker thread. The worker sees the context as of the `to_thread` call; its own changes stay local to that copy. A second `to_thread` call captures the then-current caller context.
- **`threading.Thread` / raw executors**: new threads start with an empty context, so a request ID set in the event loop is **not** visible; you get the variable's default. This is deliberate, because one `Context` cannot safely be entered by multiple threads at once.
- **Manual propagation**: snapshot with `ctx = contextvars.copy_context()`, then run the thread target via `ctx.run(worker, ...)` (or submit `ctx.run, worker, ...` to an executor). Make a fresh copy per thread and do not share one `Context` object concurrently; Python raises a `RuntimeError` if it is already entered.

For request IDs, setting the variable in middleware before creating tasks lets those tasks inherit it, and `asyncio.to_thread` carries it into blocking helpers automatically. If you create raw threads, pass a per-thread `copy_context()` explicitly; do not expect automatic inheritance."""
    },
    {
        "id": "python-029",
        "domain": "python",
        "instruction": r"Write an immutable CacheKey class for a dict key with namespace, item_id, and tags (a collection of strings). Normalize tags so ['a','b'] and ('b','a') produce equal keys with the same hash, reject mutation after creation, and explain why defining __eq__ alone can make instances unhashable and why hashing a mutable list is unsafe.",
        "reasoning": r"""goal: implement a value-based immutable cache key with normalized tags and a consistent hash/equality contract.
hash/equality contract: if a == b then hash(a) == hash(b), and equal objects must remain equal and keep the same hash for as long as they are dict keys. Python's data model sets __hash__ to None when a class defines __eq__ and does not explicitly provide __hash__, because keeping object identity hashing would let two equal keys land in different dict buckets. The class must base both equality and hashing on the same immutable state.
normalization: tags are conceptually a set for key identity: order and duplicates should not create different keys. Convert any iterable of strings into a sorted tuple of unique strings in a custom __init__. Sorting gives a deterministic order for both equality and hashing; deduplicating avoids ['a','a'] differing from ['a']. Reject a bare string and non-string elements so accidental character iteration does not silently produce tags ('a', 'b', 'c') from 'abc' or crash later in sorted with mixed types.
immutability: a frozen dataclass blocks normal attribute assignment and turns __setattr__ attempts into FrozenInstanceError (a subclass of AttributeError). Tags are stored as a tuple, so they cannot be mutated in place either. __init__ uses object.__setattr__ to install normalized fields during construction because the frozen setter is already active.
why mutable lists are unsafe as keys: a list is unhashable by itself (TypeError: unhashable type: 'list'), and a tuple containing a list is also unhashable because tuple hashing hashes its elements. Converting a list to a tuple at hash time would not solve mutability: if the underlying list changes after insertion, its hash changes, so the dict entry sits in the wrong bucket and lookups miss or duplicates appear. Capturing a canonical immutable snapshot at construction is the only safe approach.
implementation choice: @dataclass(frozen=True, init=False) generates value-based __eq__ over namespace, item_id and tags plus the frozen __setattr__. Setting init=False lets a custom __init__(namespace, item_id, tags=()) accept any Iterable[str] while the stored tags field is always tuple[str, ...]. The explicit __hash__ hashes the same normalized tuple of fields. Class access and isinstance validation are straightforward. Edge cases: empty tags normalize to (), duplicate tags collapse, order differences collapse, and keys with different namespaces or item_ids remain distinct even if tags match.""",
        "response": r"""```python
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True, init=False)
class CacheKey:
    namespace: str
    item_id: int
    tags: tuple[str, ...]

    def __init__(
        self, namespace: str, item_id: int, tags: Iterable[str] = ()
    ) -> None:
        if isinstance(tags, (str, bytes)):
            raise TypeError("tags must be a collection of strings, not a string")
        normalized = tuple(sorted(set(tags)))
        if not all(isinstance(tag, str) for tag in normalized):
            raise TypeError("tags must contain only strings")
        object.__setattr__(self, "namespace", namespace)
        object.__setattr__(self, "item_id", item_id)
        object.__setattr__(self, "tags", normalized)

    def __hash__(self):
        return hash((self.namespace, self.item_id, self.tags))


a = CacheKey("users", 42, ["beta", "alpha", "beta"])
b = CacheKey("users", 42, ("alpha", "beta"))
c = CacheKey("users", 43, ("alpha", "beta"))

assert a == b and hash(a) == hash(b)
assert a != c
assert a.tags == ("alpha", "beta")

cache = {a: "profile"}
assert cache[b] == "profile"        # canonical tags make the lookup work

try:
    a.namespace = "orders"           # raises FrozenInstanceError
except AttributeError:
    pass
```

Why each part matters:

- **Value equality needs a matching hash.** If a class defines `__eq__` but not `__hash__`, Python sets `__hash__ = None` and instances become unhashable. That is deliberate: the inherited identity hash would disagree with value equality (`a == b` while `hash(a) != hash(b)`), breaking dict and set invariants. Here both `__eq__` (generated by the dataclass) and `__hash__` use the same three fields.
- **Normalize tags at construction.** Treating tags as an unordered set makes `["beta", "alpha", "beta"]` and `("alpha", "beta")` the same key. Storing a sorted tuple of unique strings gives a deterministic, immutable representation. Rejecting a bare `str` prevents `"abc"` from turning into three tags; rejecting non-strings keeps sorting and hashing predictable.
- **Frozen plus tuple = immutable.** `@dataclass(frozen=True, init=False)` blocks attribute reassignment, and the tuple field cannot be modified in place. The custom `__init__` accepts any `Iterable[str]` (including a list), rejects a bare `str`/`bytes`, normalizes once, and uses `object.__setattr__` to install the fields while the frozen setter is active.
- **Why not hash a list or keep one?** A `list` is unhashable, and a tuple containing a list is unhashable too. Even if you manually hashed the current contents, mutating the list after using the object as a dict key would change its hash, stranding the entry in the wrong bucket. Hashing an immutable snapshot taken once is the only safe design.

One caveat: the dataclass-generated `__eq__` will compare a `CacheKey` with another `CacheKey`; it returns `NotImplemented` for unrelated types, which is the correct behaviour. If you need ordering or a custom string formatting, define those separately without weakening the immutability or hash contract."""
    },
    {
        "id": "code-009",
        "domain": "code",
        "instruction": r"Implement an LFU cache with get(key) and put(key, value), both O(1) average time. When multiple keys share the lowest frequency, evict the least recently used among them. Handle capacity 0 and updates to existing keys.",
        "reasoning": r"""goal: combine frequency buckets and LRU ordering to get O(1) average get, put and eviction.
structure: values maps key -> (value, frequency). freqs maps frequency -> OrderedDict of keys ordered from least recently used to most recently used. min_freq tracks the smallest non-empty frequency bucket.
access and touch: get returns -1 for a missing key. Otherwise it moves the key from bucket f to bucket f+1 and moves it to the end of the new OrderedDict. If the old bucket becomes empty, delete it and, when f == min_freq, increment min_freq. Existing-key put updates the value and performs the same touch, increasing frequency.
insert: if capacity is 0, return without storing anything. For a new key when full, the lowest frequency is min_freq; evict the first key in freqs[min_freq] (the least recently used in that frequency group), remove the bucket if it becomes empty, and delete the evicted key from values. Then insert the new key at the end of frequency-1 bucket and reset min_freq to 1.
why min_freq update is valid: frequencies never decrease, and a key's frequency only increases by one. If the old minimum bucket empties, the new minimum is exactly min_freq + 1 because a moved key now lives there. Resetting min_freq to 1 on insertion is always safe because a new key has frequency 1, which is now the minimum possible.
OrderedDict semantics: deleting a key and assigning it again in the frequency bucket moves it to the end, which marks it most recently used. popitem(last=False) removes the oldest entry in that bucket. Both operations are O(1) average. Eviction only examines min_freq, so no scan over frequencies is needed.
validation and complexity: negative capacity raises ValueError. Memory is O(capacity) keys across buckets. Every get/put touches one or two buckets, so expected time is O(1) with O(capacity) space. The tie-break is guaranteed because within one frequency bucket, access or update moves keys to the MRU end and eviction takes the LRU front.""",
        "response": r"""```python
from collections import OrderedDict


class LFUCache:
    def __init__(self, capacity: int):
        if capacity < 0:
            raise ValueError("capacity must be non-negative")
        self.capacity = capacity
        self.values: dict[int, tuple[int, int]] = {}
        self.freqs: dict[int, OrderedDict[int, None]] = {}
        self.min_freq = 0

    def _touch(self, key: int) -> None:
        value, freq = self.values[key]
        bucket = self.freqs[freq]
        del bucket[key]
        if not bucket:
            del self.freqs[freq]
            if self.min_freq == freq:
                self.min_freq += 1
        new_freq = freq + 1
        self.values[key] = (value, new_freq)
        self.freqs.setdefault(new_freq, OrderedDict())[key] = None

    def get(self, key: int) -> int:
        if key not in self.values:
            return -1
        self._touch(key)
        return self.values[key][0]

    def put(self, key: int, value: int) -> None:
        if self.capacity == 0:
            return
        if key in self.values:
            _, freq = self.values[key]
            self.values[key] = (value, freq)
            self._touch(key)
            return
        if len(self.values) == self.capacity:
            bucket = self.freqs[self.min_freq]
            evict_key, _ = bucket.popitem(last=False)
            if not bucket:
                del self.freqs[self.min_freq]
            del self.values[evict_key]
        self.values[key] = (value, 1)
        self.freqs.setdefault(1, OrderedDict())[key] = None
        self.min_freq = 1
```

How the O(1) operations fit together:

- **`values`** stores each key with its current value and frequency.
- **`freqs[f]`** is an `OrderedDict` of keys used exactly `f` times, ordered least-recently-used to most-recently-used.
- **`get` / existing `put`** bump the key's frequency by moving it from bucket `f` to bucket `f + 1`; reinserting at the end marks it MRU. If the old bucket empties and held `min_freq`, `min_freq` increments by one.
- **Eviction** happens in `put` when full: pop the front (LRU) key of `freqs[min_freq]`, then insert the new key at frequency 1 and reset `min_freq = 1`.
- **OrderedDict operations** (`del`, insert at end, `popitem(last=False)`) are O(1) average, and eviction touches one bucket, so get, put and eviction are all expected O(1) time with O(capacity) space.

Quick checks:

```python
c = LFUCache(2)
c.put(1, 10); c.put(2, 20)
assert c.get(1) == 10
c.put(3, 30)
assert c.get(2) == -1 and c.get(1) == 10 and c.get(3) == 30

c = LFUCache(2)
c.put(1, 1); c.put(2, 2); c.put(1, 10); c.put(3, 3)
assert c.get(1) == 10 and c.get(3) == 3 and c.get(2) == -1

c = LFUCache(0)
c.put(1, 1)
assert c.get(1) == -1
```"""
    },
    {
        "id": "code-010",
        "domain": "code",
        "instruction": r"Write an async function gather_limited(factories, limit) that runs awaitable factories with at most limit running concurrently, returns results in input order, validates limit >= 1, and cancels remaining work promptly if one factory raises. Factories are zero-argument callables returning awaitables.",
        "reasoning": r"""goal: bounded-concurrency gather with ordered results and deterministic cleanup on failure.
why not semaphore per task: wrapping every factory in asyncio.gather with a semaphore inside creates all tasks up front and still schedules them; using a fixed number of worker tasks is simpler and means at most limit tasks exist. Factories are only called by workers, so no coroutine work starts before a worker reaches it.
shared index: next_index is shared by workers. In asyncio's single-threaded event loop, reading next_index, checking bounds, and incrementing it happen with no await between them, so no lock is needed. Each worker claims the next index, then awaits factories[i]() outside the index update. Results are written to results[i], preserving input order regardless of completion order. When index reaches the end, workers return.
worker count: min(limit, len(factories)) avoids creating idle tasks when there are fewer factories than the limit. Validation runs before wrapping factories in a list; if limit < 1 raise ValueError. If factories is empty, return [] immediately. Materialising factories once handles generators of factories consistently.
error handling: asyncio.gather without return_exceptions propagates the first worker exception, but it does not cancel the other workers automatically. The except BaseException block cancels every worker that is not done, then awaits asyncio.gather(*workers, return_exceptions=True) so cancellation cleanup runs and no task is left pending, and finally re-raises the original exception. BaseException also covers external cancellation of gather_limited itself: siblings are cancelled and the CancelledError propagates. Awaiting workers in the cleanup is important; merely calling cancel() without awaiting can leave warnings and resources open.
complexity: at most limit tasks are created regardless of input size n. Time is bounded by scheduling and the sum of factory durations divided by available concurrency; memory is O(n) for results plus O(limit) worker tasks. A single slow factory can occupy one worker while other workers continue with later indices, which is expected for bounded scheduling.""",
        "response": r"""```python
import asyncio
from collections.abc import Awaitable, Callable, Iterable
from typing import TypeVar, cast

T = TypeVar("T")


async def gather_limited(
    factories: Iterable[Callable[[], Awaitable[T]]],
    limit: int,
) -> list[T]:
    if limit < 1:
        raise ValueError("limit must be at least 1")
    factories = list(factories)
    if not factories:
        return []

    results: list[T | None] = [None] * len(factories)
    next_index = 0

    async def worker() -> None:
        nonlocal next_index
        while True:
            i = next_index
            if i >= len(factories):
                return
            next_index += 1
            results[i] = await factories[i]()

    workers = [
        asyncio.create_task(worker())
        for _ in range(min(limit, len(factories)))
    ]
    try:
        await asyncio.gather(*workers)
    except BaseException:
        for task in workers:
            if not task.done():
                task.cancel()
        await asyncio.gather(*workers, return_exceptions=True)
        raise

    return cast(list[T], results)
```

Design notes:

- **Bounded concurrency with `min(limit, n)` workers.** Each worker claims the next index, calls the factory, and `await`s it. Results are written into the slot for that index, so completion order does not matter: the returned list always matches input order.
- **No lock around `next_index`.** The read/check/increment sequence contains no `await`, and asyncio runs one step at a time on the event loop, so the claim is atomic in practice. The actual wait happens after the index is reserved.
- **Failure cleanup.** If any worker raises, `asyncio.gather` propagates that exception. The `except BaseException` block cancels every unfinished worker, awaits all of them with `return_exceptions=True` so their cancellation cleanup completes, and then re-raises the original error. `BaseException` also handles cancellation of the caller: sibling work is cancelled rather than left orphaned.
- **Validation and empty input.** `limit < 1` raises `ValueError` before creating any tasks; an empty list of factories returns `[]` immediately.
- **Scale.** Only `min(limit, n)` worker tasks are created. Memory is O(n) for results and O(limit) for workers, instead of creating n simultaneous tasks.

Example:

```python
async def main():
    active = 0
    peak = 0

    def make(i):
        async def run():
            nonlocal active, peak
            active += 1
            peak = max(peak, active)
            try:
                await asyncio.sleep(0.01)
                return i * i
            finally:
                active -= 1
        return run()

    results = await gather_limited(
        [lambda i=i: make(i) for i in range(8)], limit=3
    )
    assert results == [0, 1, 4, 9, 16, 25, 36, 49]
    assert peak <= 3
```

One caveat: if a factory suppresses `CancelledError` and never returns, `await asyncio.gather(*workers, return_exceptions=True)` will wait for it. Well-behaved coroutine functions should let cancellation propagate after cleanup, which is the standard asyncio contract."""
    },
    {
        "id": "code-011",
        "domain": "code",
        "instruction": r"Implement a thread-safe token bucket rate limiter with acquire(tokens=1, timeout=None). It should allow bursts up to capacity, refill continuously at rate tokens per second, block until enough tokens are available or timeout expires, and reject invalid configuration or requests larger than the bucket capacity.",
        "reasoning": r"""goal: build a blocking token bucket that works from multiple threads and uses a monotonic clock.
state: tokens holds the current token count, updated is the last monotonic timestamp when tokens were refilled, rate is tokens added per second, capacity is the maximum burst. The bucket starts full, which allows an immediate burst up to capacity.
refill: on every operation, elapsed = max(0.0, now - updated); tokens = min(capacity, tokens + elapsed * rate); updated = now. Using time.monotonic avoids wall-clock jumps. Clamping elapsed at zero handles a custom clock or tiny non-monotonic adjustment defensively.
acquire path: validate tokens > 0, tokens <= capacity, and timeout is None or >= 0. Under a threading.Condition, loop: refill; if enough tokens, subtract and return True. Otherwise compute wait = (needed - tokens) / rate. With no timeout, wait that long. With a timeout, compute remaining = deadline - clock(); if <= 0 return False; otherwise wait min(wait, remaining). The Condition.wait releases the lock while sleeping, so other threads can acquire or attempt; the internal lock protects all bucket state.
why the loop is required: multiple waiting threads may wake at the same time or a spurious wakeup can occur. After waking, the thread must reacquire the lock, refill from the current timestamp, and re-check whether tokens are still sufficient, because another thread may have taken them first. There is no need to notify other waiters when tokens are consumed; they wake at their own timeout or blocked duration and recheck. New callers arriving when tokens become available acquire immediately.
timeout=0: deadline is now; the first refill sees current tokens; if insufficient, remaining <= 0 causes an immediate False instead of waiting. This is a non-blocking try-acquire.
complexity and fairness: each acquire is O(1) plus sleep. The bucket allows bursts up to capacity and smooth average rate. Condition wake order is not fair, so heavily contended threads can starve; strict FIFO fairness would need a queue of waiters with reservations, which is a different design. In a distributed system this in-process bucket only limits one process; a shared Redis/Lua limiter or gateway is needed across replicas.""",
        "response": r"""```python
import threading
import time


class TokenBucket:
    def __init__(self, rate: float, capacity: float, clock=time.monotonic):
        if rate <= 0 or capacity <= 0:
            raise ValueError("rate and capacity must be positive")
        self.rate = float(rate)
        self.capacity = float(capacity)
        self.clock = clock
        self.tokens = float(capacity)
        self.updated = clock()
        self.cond = threading.Condition()

    def _refill(self) -> None:
        now = self.clock()
        elapsed = max(0.0, now - self.updated)
        self.updated = now
        self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)

    def acquire(self, tokens: float = 1, timeout: float | None = None) -> bool:
        if tokens <= 0:
            raise ValueError("tokens must be positive")
        if tokens > self.capacity:
            raise ValueError("request exceeds bucket capacity")
        if timeout is not None and timeout < 0:
            raise ValueError("timeout must be non-negative")

        deadline = None if timeout is None else self.clock() + timeout
        with self.cond:
            while True:
                self._refill()
                if self.tokens >= tokens:
                    self.tokens -= tokens
                    return True
                need = (tokens - self.tokens) / self.rate
                if deadline is None:
                    wait = need
                else:
                    remaining = deadline - self.clock()
                    if remaining <= 0:
                        return False
                    wait = min(need, remaining)
                self.cond.wait(timeout=max(0.0, wait))
```

How it behaves:

- **Burst then sustained rate.** The bucket starts full at `capacity`, so a caller can immediately spend up to that many tokens. After that, tokens accrue at `rate` per second up to the cap.
- **Continuous refill.** `_refill()` computes elapsed monotonic time and adds `elapsed * rate` tokens, capped at `capacity`. Using `time.monotonic()` avoids issues when the wall clock jumps backwards.
- **Waiting loop.** If there are not enough tokens, the caller computes how long refill will take and waits on a `threading.Condition`, releasing the lock while sleeping. On wakeup it refills and rechecks, which handles spurious wakeups and competing threads that consumed tokens first.
- **Timeout handling.** With `timeout=0`, an insufficient bucket returns `False` immediately. With a positive timeout, the caller waits at most the remaining deadline and returns `False` if it still cannot acquire. With `timeout=None`, it waits as long as needed.
- **Validation.** Non-positive rate/capacity, non-positive requests, requests larger than capacity, and negative timeouts raise `ValueError` instead of hanging or silently misbehaving.

Example:

```python
bucket = TokenBucket(rate=10, capacity=5)
assert all(bucket.acquire() for _ in range(5))  # burst of 5
assert bucket.acquire(timeout=0) is False        # empty now
assert bucket.acquire(timeout=0.2) is True       # refills after ~0.1s
```

Limits: the condition's wake order is not fair, so one hot thread can win repeated races. This limiter also governs a single process only; multiple processes or servers need a shared store such as a Redis-backed limiter or a rate-limiting proxy."""
    },
    {
        "id": "code-012",
        "domain": "code",
        "instruction": r"Implement a MedianStream class with add(value), remove(value) and median(). It must support duplicates, raise ValueError when removing a missing value or taking the median of an empty stream, and run in O(log n) amortised time per add/remove and O(1) time for median.",
        "reasoning": r"""goal: maintain a dynamic median under insertions and deletions using two heaps with lazy deletion.
partition invariant: low is a max-heap (stored negated) containing the smaller half, high is a min-heap containing the larger half. Every active value in low is <= every active value in high, low_size is either equal to high_size or one larger, and low_size + high_size is the active stream size.
active counts vs heap contents: heaps contain both active values and lazily deleted stale values. delayed is a Counter of values scheduled for removal whose heap entries have not yet reached a heap top. counts is a Counter of currently active values, giving O(1) validation when remove is called for a value not in the stream. Sizes track active elements only and are decremented at removal time rather than waiting for pruning.
lazy pruning: _prune_low pops the top while delayed[-low[0]] > 0, decrementing delayed; _prune_high does the same with high[0]. Stale values below the top remain harmless until they surface, so each heap entry is pushed and popped at most once overall. Combining counts validation with delayed works correctly with duplicates because deleting any copy of an equal value is interchangeable; only active sizes and boundary ordering matter.
add: increment counts, insert into low if empty or value <= max(low) (the top of the max-heap), otherwise high, increment the matching size, then rebalance.
remove: validate counts[value] > 0, decrement counts, increment delayed[value], then decide the owning heap by comparing value with the current max of low. Every operation ends with pruning, so at the start of remove the top of low is active and the comparison is not misled by stale entries. If value <= max(low), decrement low_size and prune low; otherwise decrement high_size and prune high. Then rebalance. If value equals a boundary present in both heaps, removing either equal copy is equivalent; the heaps still represent the multiset after one copy is marked removed.
rebalance: prune both tops, then move top elements while low_size > high_size + 1 (pop low, push negated into high) or low_size < high_size (pop high, push into low), updating sizes and pruning before each move. Moving pops only active entries because pruning ran first; moving may expose more stale entries so prune again.
median: reject empty stream; prune tops; if low_size > high_size return -low[0] as float; otherwise both active halves are nonempty at the top and the median is (-low[0] + high[0]) / 2.
complexity: heap operations are O(log n) and each element is pushed once and lazily popped at most once, so amortised add/remove is O(log n); median is O(1) amortised (top pruning pops each stale entry at most once overall); space O(n).""",
        "response": r"""```python
import heapq
from collections import Counter


class MedianStream:
    def __init__(self):
        self.low: list[int] = []      # max-heap via negation
        self.high: list[int] = []     # min-heap
        self.low_size = 0             # active elements in low
        self.high_size = 0            # active elements in high
        self.delayed: Counter[int] = Counter()
        self.counts: Counter[int] = Counter()

    def _prune_low(self) -> None:
        while self.low and self.delayed[-self.low[0]] > 0:
            self.delayed[-self.low[0]] -= 1
            heapq.heappop(self.low)

    def _prune_high(self) -> None:
        while self.high and self.delayed[self.high[0]] > 0:
            self.delayed[self.high[0]] -= 1
            heapq.heappop(self.high)

    def _rebalance(self) -> None:
        self._prune_low()
        self._prune_high()
        while self.low_size > self.high_size + 1:
            self._prune_low()
            self._prune_high()
            heapq.heappush(self.high, -heapq.heappop(self.low))
            self.low_size -= 1
            self.high_size += 1
            self._prune_low()
            self._prune_high()
        while self.low_size < self.high_size:
            self._prune_low()
            self._prune_high()
            heapq.heappush(self.low, -heapq.heappop(self.high))
            self.high_size -= 1
            self.low_size += 1
            self._prune_low()
            self._prune_high()

    def add(self, value: int) -> None:
        self.counts[value] += 1
        if not self.low or value <= -self.low[0]:
            heapq.heappush(self.low, -value)
            self.low_size += 1
        else:
            heapq.heappush(self.high, value)
            self.high_size += 1
        self._rebalance()

    def remove(self, value: int) -> None:
        if self.counts[value] == 0:
            raise ValueError(f"{value} is not in the stream")
        self.counts[value] -= 1
        self.delayed[value] += 1
        if self.low and value <= -self.low[0]:
            self.low_size -= 1
            self._prune_low()
        else:
            self.high_size -= 1
            self._prune_high()
        self._rebalance()

    def median(self) -> float:
        if self.low_size + self.high_size == 0:
            raise ValueError("stream is empty")
        self._prune_low()
        self._prune_high()
        if self.low_size > self.high_size:
            return float(-self.low[0])
        return (-self.low[0] + self.high[0]) / 2
```

Why this works:

- **Two heaps partition the sorted order.** `low` holds the smaller half as a max-heap and `high` holds the larger half as a min-heap, with all active `low` values <= all active `high` values. Their active sizes differ by at most one, so the median is the top of `low` (odd total) or the average of both tops (even total).
- **Lazy deletion.** Removing a value does not search the heaps, since finding an arbitrary heap element is O(n). Instead it increments `delayed[value]`, decrements the active size for the side containing that value, and prunes only when the removed value reaches a heap top. `counts` tracks active values so removing something absent raises `ValueError` immediately. Duplicate values are handled by counting copies; removing any equal copy is interchangeable.
- **Ordering and rebalancing.** `_prune_low` and `_prune_high` discard stale tops before any comparison or heap move. `_rebalance` moves active tops between sides whenever their sizes drift, restoring the size invariant. Each element is pushed once and popped at most once over its lifetime, so `add` and `remove` are O(log n) amortised and `median` is O(1) amortised: top pruning pops each stale entry at most once overall.
- **Empty input.** Both `median()` on an empty stream and `remove(missing)` raise `ValueError`, so callers cannot silently read garbage.

Example:

```python
ms = MedianStream()
for x in [5, 1, 9]:
    ms.add(x)
assert ms.median() == 5.0
ms.add(3)                 # active: 1,3,5,9
assert ms.median() == 4.0
ms.remove(9)              # active: 1,3,5
assert ms.median() == 3.0
ms.remove(1)
assert ms.median() == 4.0  # active: 3,5
```"""
    },
    {
        "id": "code-013",
        "domain": "code",
        "instruction": r"Write topo_sort(nodes, edges) for string node names. Return the lexicographically smallest valid topological order, ignore duplicate edges, reject duplicate nodes, unknown edge endpoints and self-loops, and if a cycle exists raise ValueError containing one concrete cycle path. Aim for O((V + E) log V) time.",
        "reasoning": r"""goal: deterministic Kahn topological sort with lexicographic tie-breaking and a readable cycle witness when sorting fails.
setup and validation: copy the nodes list and check uniqueness with a set; duplicates raise ValueError. Build adjacency and indegree maps for every node. For each edge (u, v), check both endpoints exist, reject u == v as a self-loop, and skip duplicate edges via a seen_edges set so indegree is not double-counted. Sort each adjacency list so later DFS traversal is deterministic.
lexicographically smallest order: among all currently zero-indegree nodes, always choose the lexicographically smallest one next. Using a min-heap of ready nodes gives that choice in O(log V) and yields the lexicographically smallest topological order: at each position, any valid completion must start with some available zero-indegree node, and taking the smallest one can never make a later choice impossible because removing a source only relaxes constraints.
Kahn loop: pop the smallest ready node, append it to order, decrement each neighbour's indegree, and push neighbours that reach zero. If the number of popped nodes equals V, all edges are respected and the order is complete. If not, the remaining nodes with positive indegree contain at least one cycle. Note some remaining nodes may have indegree from a cycle member; all nodes in cycles and their downstream dependents remain unpopped, so restrict cycle search to remaining nodes.
cycle extraction: run iterative-in-spirit recursive DFS with three colours over remaining nodes in sorted order, following sorted adjacency edges only into remaining nodes. A grey neighbour (colour 1) is a back edge, so the current DFS stack from that neighbour onwards plus the neighbour again is a directed cycle. Build the message "cycle detected: " + " -> ".join(cycle). Colours and sorted traversal make the reported cycle deterministic. Nodes in remaining that are merely downstream of a cycle have colour 2 after exploration; a cycle must be found because the remaining induced subgraph is not a DAG. Consider limiting recursion for very deep graphs; for typical dependency graphs recursion depth is fine, and an explicit stack version avoids the caller's recursion limit.
complexity: heap operations over V nodes and E edges cost O((V + E) log V); adjacency sorting costs sum(deg log deg) <= O(E log V); cycle DFS costs O(V + E). Space is O(V + E).""",
        "response": r"""```python
import heapq


def topo_sort(nodes: list[str], edges: list[tuple[str, str]]) -> list[str]:
    node_list = list(nodes)
    node_set = set(node_list)
    if len(node_set) != len(node_list):
        raise ValueError("duplicate node names")

    adj: dict[str, list[str]] = {node: [] for node in node_list}
    indegree: dict[str, int] = {node: 0 for node in node_list}
    seen_edges: set[tuple[str, str]] = set()

    for source, target in edges:
        if source not in node_set or target not in node_set:
            raise ValueError(f"unknown node in edge {(source, target)}")
        if source == target:
            raise ValueError(f"self-loop at {source}")
        if (source, target) in seen_edges:
            continue
        seen_edges.add((source, target))
        adj[source].append(target)
        indegree[target] += 1

    for targets in adj.values():
        targets.sort()

    ready = [node for node in node_list if indegree[node] == 0]
    heapq.heapify(ready)
    order: list[str] = []

    while ready:
        node = heapq.heappop(ready)
        order.append(node)
        for target in adj[node]:
            indegree[target] -= 1
            if indegree[target] == 0:
                heapq.heappush(ready, target)

    if len(order) == len(node_list):
        return order

    remaining = {node for node in node_list if indegree[node] > 0}
    color = {node: 0 for node in remaining}
    stack: list[str] = []

    def visit(node: str) -> list[str] | None:
        color[node] = 1
        stack.append(node)
        for target in adj[node]:
            if target not in remaining:
                continue
            if color[target] == 0:
                cycle = visit(target)
                if cycle is not None:
                    return cycle
            elif color[target] == 1:
                start = stack.index(target)
                return stack[start:] + [target]
        stack.pop()
        color[node] = 2
        return None

    for node in sorted(remaining):
        if color[node] == 0:
            cycle = visit(node)
            if cycle is not None:
                raise ValueError("cycle detected: " + " -> ".join(cycle))
    raise ValueError("cycle detected")


assert topo_sort(
    ["d", "b", "a", "c"],
    [("a", "b"), ("a", "c"), ("b", "d"), ("c", "d"), ("a", "b")],
) == ["a", "b", "c", "d"]

try:
    topo_sort(["c", "b", "a"], [("a", "b"), ("b", "c"), ("c", "a")])
except ValueError as exc:
    assert str(exc) == "cycle detected: a -> b -> c -> a"
```

How it achieves both requirements:

- **Lexicographically smallest order.** Kahn's algorithm repeatedly removes a zero-indegree node. Choosing the smallest available name via a min-heap is optimal: every valid topological order must choose a zero-indegree node next, and picking the smallest one only removes constraints, so it can never block a valid completion. Duplicate edges are ignored with `seen_edges`, otherwise the target's indegree would be inflated and never reach zero.
- **Cycle witness.** If fewer than all nodes are emitted, the unpopped nodes contain a cycle. A three-colour DFS over the remaining induced subgraph finds a back edge to a grey node on the current stack; the stack slice from that node plus the repeated node is a concrete directed cycle, reported as `a -> b -> c -> a`. Sorting remaining nodes and adjacency lists makes the chosen cycle deterministic.
- **Validation.** Duplicate node names, edges referencing unknown nodes, and self-loops raise `ValueError` before sorting begins.
- **Complexity.** Heap operations take O((V + E) log V) time; adjacency sorting and cycle detection add at most O(E log V) and O(V + E). Space is O(V + E). Very deep graphs can hit Python's recursion limit in the DFS; replacing `visit` with an explicit stack avoids that without changing the algorithm."""
    },
    {
        "id": "code-014",
        "domain": "code",
        "instruction": r"Implement shortest_path(adj, start, goal) for a directed graph with strictly positive edge weights. Return (distance, path) for the shortest path or None if unreachable; reject non-positive weights with ValueError. If several shortest paths exist, return the lexicographically smallest tuple of node names. Nodes are strings.",
        "reasoning": r"""goal: Dijkstra shortest path with deterministic lexicographic tie-breaking and validation of positive weights.
weight validation: Dijkstra's greedy finalisation relies on edge weights being non-negative; zero weights can create infinitely many equal-cost walks when paths are compared lexicographically, so this contract requires strictly positive weights. Scan every edge once and raise ValueError for weight <= 0 before doing any search.
state: best_dist[node] is the best known distance, best_path[node] is a tuple of nodes representing the path achieving it. Start with distance 0, path (start,). The heap stores (distance, path_tuple, node); Python compares tuples lexicographically, so among equal distances the smaller path tuple pops first and node is a final tie-break only if both match (which cannot happen for distinct nodes with identical path tuples because path ends at node).
relaxation: pop the smallest entry. Skip stale entries by checking both distance and path match the current bests, because a node can be pushed multiple times with improvements. If node == goal, return its distance and path list: all prefixes of any path to goal have strictly smaller distance than the total due to positive weights, so every equal-distance candidate to goal has been generated before any goal entry with that distance is popped; the first goal popped therefore has the smallest path tuple among shortest paths. For each neighbour, compute new_dist and new_path = path + (neighbour,). Update if unseen, shorter, or equal distance with lexicographically smaller new_path. Push the updated state.
cycles: a positive-weight cycle always increases distance, so it can never improve distance for a node already on the path; no explicit visited-on-path check is required for correctness. start == goal returns (0, [start]) immediately (even if start has no adjacency entry). Unreachable goal returns None after the heap empties.
complexity: stale entries and heap operations are O((V + E) log V) for distances; storing and comparing path tuples adds O(V) copy cost per relaxation in the worst case, which makes this tie-breaking variant O(E * V) in pathological graphs. That is the cost of explicit lexicographic paths; without tie-breaking and paths, standard Dijkstra avoids the tuple copying. For ordinary graphs the deterministic tie-break is convenient and concise.""",
        "response": r"""```python
import heapq


def shortest_path(
    adj: dict[str, list[tuple[str, float]]],
    start: str,
    goal: str,
) -> tuple[float, list[str]] | None:
    for node, edges in adj.items():
        for neighbor, weight in edges:
            if weight <= 0:
                raise ValueError(f"non-positive weight on {node} -> {neighbor}")

    if start == goal:
        return 0, [start]

    best_dist: dict[str, float] = {start: 0}
    best_path: dict[str, tuple[str, ...]] = {start: (start,)}
    heap: list[tuple[float, tuple[str, ...], str]] = [
        (0, (start,), start)
    ]

    while heap:
        dist, path, node = heapq.heappop(heap)
        if dist != best_dist.get(node) or path != best_path.get(node):
            continue
        if node == goal:
            return dist, list(path)

        for neighbor, weight in adj.get(node, ()):
            new_dist = dist + weight
            new_path = path + (neighbor,)
            old_dist = best_dist.get(neighbor)
            if (
                old_dist is None
                or new_dist < old_dist
                or (
                    new_dist == old_dist
                    and new_path < best_path[neighbor]
                )
            ):
                best_dist[neighbor] = new_dist
                best_path[neighbor] = new_path
                heapq.heappush(heap, (new_dist, new_path, neighbor))

    return None
```

Why this is correct:

1. **Positive weights are validated up front.** Dijkstra requires non-negative weights; zero weights would also make lexicographic tie-breaking over walks ill-defined because loops could preserve cost. Any weight `<= 0` raises `ValueError`.
2. **Heap key is `(distance, path_tuple, node)`.** Equal-distance entries are ordered by path tuple, so the lexicographically smallest path is explored first. A path tuple compares node names left to right, exactly the requested tie-break.
3. **Stale entries are skipped.** A node can be pushed multiple times as better distances or lexicographically smaller equal-distance paths are found. Each popped entry is processed only if both its distance and path match the current bests.
4. **First goal pop is optimal.** Because every edge has strictly positive weight, every proper prefix of a path to the goal has smaller total distance than the path itself. Thus all equal-distance candidates to the goal are generated before any goal entry with that distance is popped, and the heap order guarantees the first one has the smallest path tuple.
5. **Edge cases.** `start == goal` returns `(0, [start])`. An unreachable goal returns `None` when the heap empties. Missing adjacency entries are treated as nodes with no outgoing edges.

Example:

```python
graph = {
    "A": [("B", 1), ("C", 1)],
    "B": [("D", 2)],
    "C": [("D", 2)],
    "D": [],
}
assert shortest_path(graph, "A", "D") == (3, ["A", "B", "D"])
assert shortest_path(graph, "A", "Z") is None
```

Complexity: distances and heap operations are O((V + E) log V), while storing and comparing whole path tuples adds a factor of O(V) in the worst case for this deterministic tie-breaking version. If tie-breaking by path name is not required, storing predecessor pointers alone avoids that copy cost."""
    },
    {
        "id": "code-015",
        "domain": "code",
        "instruction": r"Write evaluate(expression) that parses and evaluates arithmetic expressions with integers or decimals, parentheses, unary +/-, and binary + - * / using normal precedence. Return an exact fractions.Fraction, do not use eval, and raise ValueError for malformed input and ZeroDivisionError for division by zero.",
        "reasoning": r"""goal: implement a small recursive-descent expression evaluator with exact rational arithmetic and precise errors.
grammar: expression := term (('+' | '-') term)* ; term := factor (('*' | '/') factor)* ; factor := ('+' | '-') factor | number | '(' expression ')'. This grammar encodes precedence: parentheses and unary signs bind tightest, then multiplication/division, then addition/subtraction. Loops implement left associativity, so 10 - 3 - 2 means (10 - 3) - 2 and 8 / 4 / 2 means (8 / 4) / 2.
tokenizer: scan characters once. Whitespace is skipped. A number starts with a digit or '.' and consumes digits/dots; reject a lone '.' or multiple dots. Operators and parentheses become single-character tokens. Any other character raises ValueError. Using Fraction(number) parses integer and decimal strings exactly without binary floating point, so .5 is 1/2 and 0.1 is 1/10.
parser: maintain a position over the token list. parse_expression calls parse_term and loops on +/-, parse_term calls parse_factor and loops on */, parse_factor handles a leading unary sign by recursing, a number, or '(' expression ')'. After the root expression, if any tokens remain, raise ValueError for trailing input, which catches cases like "2 3" or an unmatched ')' at the end. take() raises ValueError if a token is missing, catching "2 +" and unclosed parentheses.
division and exactness: rhs == 0 is checked explicitly and raises ZeroDivisionError with a clear message; otherwise Fraction division yields an exact rational result. Fraction auto-reduces denominators, so 1/3 + 1/6 is 1/2 and 10/4 is 5/2.
error cases: empty input, a lone operator, mismatched parentheses, implicit multiplication like "2(3)" (not in the grammar), invalid characters and trailing tokens all raise ValueError. A unary sign chain like --2 is accepted by recursive factor parsing. An empty pair of parentheses fails because factor cannot parse ')'.
complexity: tokenisation and parsing each scan the input once, O(n) time; recursion depth is O(nesting depth + unary sign chain), and tokens take O(n) memory. The evaluator never executes arbitrary Python code, unlike eval.""",
        "response": r"""```python
from fractions import Fraction


def evaluate(expression: str) -> Fraction:
    tokens: list[tuple[str, str | Fraction]] = []
    i = 0
    n = len(expression)

    while i < n:
        c = expression[i]
        if c.isspace():
            i += 1
        elif c.isdigit() or c == ".":
            start = i
            while i < n and (expression[i].isdigit() or expression[i] == "."):
                i += 1
            number = expression[start:i]
            if number == "." or number.count(".") > 1:
                raise ValueError(f"invalid number {number!r}")
            tokens.append(("num", Fraction(number)))
        elif c in "+-*/()":
            tokens.append((c, c))
            i += 1
        else:
            raise ValueError(f"unexpected character {c!r}")

    if not tokens:
        raise ValueError("empty expression")

    pos = 0

    def peek() -> str | None:
        return tokens[pos][0] if pos < len(tokens) else None

    def take() -> tuple[str, str | Fraction]:
        nonlocal pos
        if pos >= len(tokens):
            raise ValueError("unexpected end of expression")
        token = tokens[pos]
        pos += 1
        return token

    def parse_factor() -> Fraction:
        kind, value = take()
        if kind == "num":
            return value  # Fraction
        if kind in ("+", "-"):
            result = parse_factor()
            return result if kind == "+" else -result
        if kind == "(":
            result = parse_expression()
            if take()[0] != ")":
                raise ValueError("missing closing parenthesis")
            return result
        raise ValueError(f"unexpected token {kind!r}")

    def parse_term() -> Fraction:
        result = parse_factor()
        while peek() in ("*", "/"):
            op = take()[0]
            rhs = parse_factor()
            if op == "*":
                result *= rhs
            else:
                if rhs == 0:
                    raise ZeroDivisionError("division by zero")
                result /= rhs
        return result

    def parse_expression() -> Fraction:
        result = parse_term()
        while peek() in ("+", "-"):
            op = take()[0]
            rhs = parse_term()
            result = result + rhs if op == "+" else result - rhs
        return result

    result = parse_expression()
    if pos != len(tokens):
        raise ValueError("unexpected trailing tokens")
    return result
```

Examples:

```python
assert evaluate("1 + 2 * 3") == 7
assert evaluate("(1 + 2) * 3") == 9
assert evaluate("1/3 + 1/6") == Fraction(1, 2)
assert evaluate("2 * -3 + 4") == -2
assert evaluate(".5 + .25") == Fraction(3, 4)
```

How it works:

- **Tokenizer first.** It scans once, skipping whitespace, parsing numeric literals as exact `Fraction` values, and turning operators/parentheses into single tokens. Invalid characters raise `ValueError`.
- **Recursive descent grammar.**
  `expression -> term (('+'|'-') term)*`,
  `term -> factor (('*'|'/') factor)*`,
  `factor -> ('+'|'-') factor | number | '(' expression ')'`.
  Each function parses its precedence level, so multiplication/division bind tighter than addition/subtraction, and loops make operators left-associative (`10 - 3 - 2 == 5`).
- **Exact rational arithmetic.** `Fraction("0.1")` is exactly `1/10`, so there are no binary floating-point surprises. Division checks for a zero denominator and raises `ZeroDivisionError`; all results are reduced fractions.
- **Malformed input.** Missing tokens, unclosed parentheses, trailing tokens (`"2 3"`), empty input and unexpected operators all raise `ValueError`. No `eval` is used, so the parser never executes arbitrary Python.

Complexity is O(n) time and O(n) token memory, with recursion depth proportional to parenthesis/sign nesting."""
    },
    {
        "id": "code-016",
        "domain": "code",
        "instruction": r"Write kth_smallest(a, b, k) where a and b are sorted lists of integers and k is 1-indexed. Return the kth smallest element in O(log min(len(a), len(b))) time and O(1) extra space, handling empty lists, duplicates, negative numbers, and invalid k.",
        "reasoning": r"""goal: find the kth element of two sorted arrays by binary searching the partition point in the shorter array.
partition idea: choose i elements from a and j = k - i elements from b for the left half of the merged prefix of length k. A valid partition satisfies i in [max(0, k - n), min(k, m)] and j in [0, n], with a[i-1] <= b[j] and b[j-1] <= a[i] (using -infinity/+infinity when an index falls outside the array). Once valid, max(a[i-1], b[j-1]) is the kth smallest element: the left partition contains exactly the k smallest values, and its largest is the kth.
swap for shorter array: if len(a) > len(b), swap so m <= n. Then the binary search range for i is within [0, m], so iterations are O(log min(m, n)), and j = k - i stays within bounds because of the range clamp for i: low = max(0, k - n) ensures j <= n; high = min(k, m) ensures j >= 0.
binary search conditions: compute a_left, a_right, b_left, b_right with float sentinels for out-of-range positions. If a_left > b_right, too many elements were taken from a, so move high = i - 1. If b_left > a_right, too few were taken from a, so move low = i + 1. Otherwise the partition is valid and max(a_left, b_left) is the answer.
validation and edge cases: k must be in [1, m + n], else raise ValueError. If one array is empty, the swap and sentinels still work: m = 0, low = high = 0, j = k, and the answer is max(-inf, b[k-1]) = b[k-1]. start==goal style edge cases are irrelevant here. Duplicates are fine because comparisons use <= / > on values; equal values may sit on either side without violating the conditions. Negative numbers compare normally. Both sentinels are only used for boundary checks and max returns the real integer from the non-empty side because k >= 1 ensures at least one left element exists.
complexity: each iteration halves the range of i, so O(log min(m,n)); only a constant number of indices and values are stored, so O(1) extra space. Slicing or merging would be O(m+n) or O(k) memory, which this avoids.""",
        "response": r"""```python
def kth_smallest(a: list[int], b: list[int], k: int) -> int:
    if len(a) > len(b):
        a, b = b, a

    m, n = len(a), len(b)
    if k < 1 or k > m + n:
        raise ValueError(f"k must be between 1 and {m + n}")

    low = max(0, k - n)
    high = min(k, m)
    neg_inf = float("-inf")
    pos_inf = float("inf")

    while low <= high:
        i = (low + high) // 2
        j = k - i

        a_left = a[i - 1] if i > 0 else neg_inf
        a_right = a[i] if i < m else pos_inf
        b_left = b[j - 1] if j > 0 else neg_inf
        b_right = b[j] if j < n else pos_inf

        if a_left > b_right:
            high = i - 1
        elif b_left > a_right:
            low = i + 1
        else:
            return int(max(a_left, b_left))

    raise RuntimeError("unreachable")
```

How it works:

- **Partition the first `k` elements.** Pick `i` elements from `a` and `j = k - i` from `b`. The prefix is valid when `a[i-1] <= b[j]` and `b[j-1] <= a[i]`; then the largest value in that prefix, `max(a[i-1], b[j-1])`, is exactly the kth smallest in the merged array.
- **Search the shorter array.** Swapping so `m <= n` bounds `i` in `[0, m]`. The lower bound `max(0, k - n)` prevents `j` from exceeding `n`; the upper bound `min(k, m)` prevents `j` from going negative. Each iteration narrows the range by half, giving O(log min(m, n)).
- **Sentinels.** When `i == 0`, `a_left = -inf`; when `i == m`, `a_right = +inf`; same for `j` and `b`. `k >= 1` guarantees at least one of the left values is a real integer, so `max(a_left, b_left)` is an `int`.
- **Direction of moves.** If `a_left > b_right`, `a` contributed too much to the left half, so decrease `i` (`high = i - 1`). If `b_left > a_right`, `b` contributed too much, so increase `i` (`low = i + 1`). Otherwise the partition is valid.
- **Edge cases.** Empty arrays, duplicates, negative values, and `k` at either end all work. `k < 1` or `k > m + n` raises `ValueError`; an impossible loop exit raises `RuntimeError` as a defensive guard.
- **Complexity.** O(log min(m, n)) time and O(1) extra space; no merged array is built.

Example:

```python
assert kth_smallest([1, 3, 5], [2, 4, 6], 1) == 1
assert kth_smallest([1, 3, 5], [2, 4, 6], 6) == 6
assert kth_smallest([], [1, 2, 3], 2) == 2
assert kth_smallest([1, 1, 1], [1, 1], 4) == 1
```"""
    },
    {
        "id": "quant-025",
        "domain": "quantitative",
        "instruction": r"Three coins are in a bag: two fair coins and one double-headed coin. You pick one at random and toss it three times; all three tosses are heads. What is the probability that you picked the double-headed coin? If you toss the same coin once more, what is the probability it lands heads?",
        "reasoning": r"""goal: update the prior over coin types using three observed heads, then predict the next toss.
define events: D = picked the double-headed coin; F = picked a fair coin. P(D) = 1/3, P(F) = 2/3. Let HHH mean three heads in three tosses. Likelihoods: P(HHH | D) = 1; P(HHH | F) = (1/2)^3 = 1/8.
Bayes denominator: P(HHH) = P(HHH | D)P(D) + P(HHH | F)P(F) = 1*(1/3) + (1/8)*(2/3) = 1/3 + 1/12 = 4/12 + 1/12 = 5/12.
posterior: P(D | HHH) = (1/3) / (5/12) = (4/12)/(5/12) = 4/5. The posterior that the chosen coin is fair is 1/5 (split as 1/10 for each specific fair coin).
next toss: condition on the coin type and use total probability. Given double-headed, P(head) = 1. Given fair, P(head) = 1/2. So P(next head | HHH) = (4/5)*1 + (1/5)*(1/2) = 4/5 + 1/10 = 9/10.
independent tosses nuance: the fair coin tosses are independent given the coin identity, so the only update is through the identity of the coin; there is no extra physical memory in a fair coin. Observing HHH raises the probability of the double-headed coin from 1/3 to 4/5, which is why the next-head prediction rises from the prior predictive probability (1/3*1 + 2/3*1/2 = 2/3) to 9/10.
verify via joint probabilities: P(D and HHH) = 1/3 = 4/12; P(F and HHH) = 1/12; ratio 4:1, posterior 4/5. For the next-toss joint check, P(HHH) = 5/12 = 10/24, while P(HHH and next H) = P(D)*(1) + P(F)*(1/2)^4 = 1/3 + (2/3)*(1/16) = 8/24 + 1/24 = 9/24 = 3/8. Conditional probability = (3/8)/(5/12) = (3/8)*(12/5) = 36/40 = 9/10. Consistent.""",
        "response": r"""The posterior probability that you picked the double-headed coin is **4/5**, and the probability the next toss is heads is **9/10**.

Let `D` be “picked the double-headed coin” and `F` be “picked a fair coin.” Before any tosses:

- `P(D) = 1/3`
- `P(F) = 2/3`
- `P(HHH | D) = 1`
- `P(HHH | F) = (1/2)^3 = 1/8`

Use Bayes' rule. First the total probability of three heads:

```text
P(HHH) = P(HHH | D) P(D) + P(HHH | F) P(F)
       = 1 * (1/3) + (1/8) * (2/3)
       = 1/3 + 1/12
       = 5/12
```

Then:

```text
P(D | HHH) = P(HHH | D) P(D) / P(HHH)
            = (1/3) / (5/12)
            = 4/5
```

So the chosen coin is double-headed with probability `4/5` and fair with probability `1/5`.

For the next toss, average over which coin you are holding:

```text
P(next head | HHH) = (4/5) * 1 + (1/5) * (1/2)
                    = 4/5 + 1/10
                    = 9/10
```

The three heads are evidence about the coin's identity, not a physical memory in the coin: conditional on the coin being fair, its next toss is still 50/50. The evidence simply makes the double-headed coin much more likely (4/5 instead of the prior 1/3), which pulls the next-toss prediction up to 90%."""
    },
    {
        "id": "quant-026",
        "domain": "quantitative",
        "instruction": r"A gambler starts with 10 chips and stops when reaching 25 chips or going broke at 0. Each round wins 1 chip with probability 0.45 or loses 1 chip with probability 0.55. What is the probability of reaching 25 before 0, and what is the expected number of rounds until either boundary is hit?",
        "reasoning": r"""goal: solve an asymmetric gambler's ruin problem for hitting probability and expected duration.
setup: let state i be current chips, boundaries 0 and N=25, start i=10, p=0.45, q=0.55. Let r = q/p = 11/9, which is greater than 1 because the game is unfavorable; q - p = 0.10.
hitting probability: P_i = probability of reaching N before 0. It satisfies P_i = p P_{i+1} + q P_{i-1} for 1 <= i <= N-1 with P_0 = 0, P_N = 1. The general solution is A + B r^i. Applying boundaries gives P_i = (r^i - 1) / (r^N - 1). Check: i=0 gives 0, i=N gives 1. For i=10, N=25: r^10 = (11/9)^10 ≈ 7.4387807, r^25 ≈ 150.9226398. So P_10 = (7.4387807 - 1)/(150.9226398 - 1) = 6.4387807 / 149.9226398 ≈ 0.04294735, about 4.29%.
expected duration: E_i = expected rounds until absorption. It satisfies E_i = 1 + p E_{i+1} + q E_{i-1} with E_0 = E_N = 0. A particular solution is i/(q - p) because 1 + p(i+1)/(q-p) + q(i-1)/(q-p) = 1 + i/(q-p) + (p-q)/(q-p) = i/(q-p). Adding homogeneous A + B r^i and fitting boundaries yields E_i = i/(q-p) + N/(q-p) * (1 - r^i)/(r^N - 1). Check boundary i=0: 0 + N/(q-p)*(0)/(...) = 0; i=N: N/(q-p) + N/(q-p)*(1-r^N)/(r^N-1) = N/(q-p) - N/(q-p) = 0. For i=10: 10/0.1 + 25/0.1 * (1 - 7.4387807)/(149.9226398) = 100 + 250 * (-6.4387807)/149.9226398. The second term is about -10.73684, giving 89.26316 rounds.
sanity check: the expected duration 89.263 is well below the fair-game value i(N-i) = 10*15 = 150 rounds, as expected from unfavorable drift; solving the tridiagonal linear system numerically gives the same value. With success only about 4.29%, ruin dominates, and the unfavorable drift shortens the expected game relative to the fair case.
verification: numerical linear solves for both systems match 0.04294735 and 89.26316. P_i is monotonically increasing in i and E_i is positive, as required.
reflect: the key formula distinction is the sign of q-p and whether r is above or below 1. Both expressions are algebraically valid for p != q; for p = q one takes limits to get P_i = i/N and E_i = i(N-i).""",
        "response": r"""The probability of reaching 25 before going broke is about **4.29%**, and the expected number of rounds is about **89.26**.

Let `N = 25`, current state `i = 10`, `p = 0.45`, `q = 0.55`, and `r = q/p = 11/9`.

**Probability of success `P_i`.** It satisfies:

```text
P_i = p P_{i+1} + q P_{i-1},   P_0 = 0,   P_N = 1
```

For `p != q`, the solution is:

```text
P_i = (r^i - 1) / (r^N - 1)
```

With `r^10 ≈ 7.4387807` and `r^25 ≈ 150.9226398`:

```text
P_10 = (7.4387807 - 1) / (150.9226398 - 1)
     = 6.4387807 / 149.9226398
     ≈ 0.042947
```

So there is roughly a **4.2947%** chance of reaching 25, and a **95.7053%** chance of ruin.

**Expected duration `E_i`.** It satisfies:

```text
E_i = 1 + p E_{i+1} + q E_{i-1},   E_0 = E_N = 0
```

For `p != q`:

```text
E_i = i/(q - p) + N/(q - p) * (1 - r^i)/(r^N - 1)
```

Here `q - p = 0.10`, so:

```text
E_10 = 100 + 250 * (1 - 7.4387807)/(150.9226398)
     = 100 - 10.73684
     ≈ 89.2632
```

So on average the game lasts about **89.26 rounds** from 10 chips.

A numerical linear solve of the two finite systems gives the same values, confirming the closed forms. The unfavorable drift (`p < q`) explains why success is only about 4.3%: ruin is far more likely, and the mean duration is much shorter than a fair game's `i(N - i) = 150` rounds would be."""
    },
    {
        "id": "quant-027",
        "domain": "quantitative",
        "instruction": r"Pick a point uniformly at random inside a unit square. What is the probability that the point is closer to the square's center than to any side? Express the answer exactly and approximately.",
        "reasoning": r"""goal: integrate the area of the region where distance to the center is less than distance to the nearest side of a unit square.
place coordinates: put the square at [-1/2, 1/2] x [-1/2, 1/2], center at (0,0). Uniform area probability equals region area divided by 1.
distance to nearest side: for a point (x,y), distance to the right/left vertical sides is 1/2 - |x|, and to top/bottom horizontal sides is 1/2 - |y|. The minimum is 1/2 - max(|x|, |y|). Distance to the center is sqrt(x^2 + y^2). The condition is sqrt(x^2 + y^2) < 1/2 - max(|x|, |y|). The right side is non-negative inside the square, so squaring is safe once restricted to the region.
symmetry: the condition is invariant under sign changes and swapping x and y, so the total area is 8 times the area in the first octant triangle 0 <= y <= x <= 1/2. There, max(|x|, |y|) = x.
boundary in the octant: sqrt(x^2 + y^2) < 1/2 - x. Square both sides: x^2 + y^2 < 1/4 - x + x^2, so y^2 < 1/4 - x, or x < 1/4 - y^2. Also x >= y. This region exists while y <= 1/4 - y^2, i.e. y^2 + y - 1/4 <= 0. The positive root is y* = (-1 + sqrt(2))/2 = (sqrt(2)-1)/2, approximately 0.20710678.
integral: area in one octant = integral from y=0 to y* of ((1/4 - y^2) - y) dy = [y/4 - y^3/3 - y^2/2]_0^{y*}. Substituting y* = (sqrt(2)-1)/2 gives exact octant area = (4*sqrt(2)-5)/24 ≈ 0.0273689. Multiplying by 8 gives total probability (4*sqrt(2)-5)/3 ≈ 0.2189514.
numeric check: evaluating the integral numerically gives 0.027368927 in one octant; times 8 is 0.218951416. A Monte Carlo sample of one million points gave about 0.2187, consistent within sampling noise.
bounds check: the region lies inside the inscribed disk because distance to the center must be less than distance to the nearest side, which is at most 1/2. The center is inside; the corner (0.5,0.5) is outside since center distance 0.707 exceeds side distance 0. An area of about 21.9% is plausible.
reflect: symmetry reduces a four-sided piecewise condition to one polynomial integral; squaring is valid because the boundary distance 1/2 - max is non-negative on the square.""",
        "response": r"""The exact probability is:

```text
P = (4√2 - 5) / 3 ≈ 0.218951
```

So about **21.90%**.

**Derivation.** Put the unit square at `[-1/2, 1/2]²` with center `(0, 0)`. For a point `(x, y)`:

- distance to the center: `√(x² + y²)`
- distance to the nearest side: `1/2 − max(|x|, |y|)`

We want the area where:

```text
√(x² + y²) < 1/2 − max(|x|, |y|)
```

By symmetry, compute the area in the first octant `0 ≤ y ≤ x ≤ 1/2` and multiply by 8. There the condition becomes:

```text
√(x² + y²) < 1/2 − x
x² + y² < 1/4 − x + x²
x < 1/4 − y²
```

Together with `x ≥ y`, this region exists while:

```text
y ≤ 1/4 − y²
y² + y − 1/4 ≤ 0
y ≤ (√2 − 1)/2
```

So the octant area is:

```text
∫₀^{(√2−1)/2} (1/4 − y² − y) dy
= [ y/4 − y³/3 − y²/2 ]₀^{(√2−1)/2}
= (4√2 − 5)/24
```

Multiplying by 8 gives:

```text
P = 8 · (4√2 − 5)/24 = (4√2 − 5)/3 ≈ 0.2189514
```

A quick sanity check: the center is in the region, corners are not, and the computed area is about 21.9% of the unit square."""
    },
    {
        "id": "quant-028",
        "domain": "quantitative",
        "instruction": r"Find the last three digits of 7^2026 (that is, 7^2026 mod 1000), showing the modular arithmetic.",
        "reasoning": r"""goal: compute 7^2026 mod 1000 by reducing the exponent with Euler's theorem and then using repeated squaring.
coprime check: 1000 = 2^3 * 5^3, and gcd(7,1000) = 1, so Euler's theorem applies: 7^phi(1000) ≡ 1 mod 1000.
phi(1000): phi(2^3) = 2^2 = 4; phi(5^3) = 5^3 - 5^2 = 125 - 25 = 100; phi(1000) = 4*100 = 400. Hence 7^400 ≡ 1 mod 1000.
reduce exponent: 2026 = 5*400 + 26, with 5*400 = 2000. Therefore 7^2026 = 7^(2000+26) = (7^400)^5 * 7^26 ≡ 1^5 * 7^26 ≡ 7^26 mod 1000.
repeated squaring mod 1000:
7^2 = 49.
7^4 = 49^2 = 2401 ≡ 401 mod 1000.
7^8 ≡ 401^2 = 160801 ≡ 801 mod 1000.
7^16 ≡ 801^2 = 641601 ≡ 601 mod 1000.
Now 26 = 16 + 8 + 2, so 7^26 ≡ 601 * 801 * 49 mod 1000.
601 * 801 = 481401 ≡ 401 mod 1000.
401 * 49 = 19649 ≡ 649 mod 1000.
verification: 7 ≡ -1 mod 8, so the even power 7^2026 ≡ 1 mod 8, and 649 = 8*81 + 1 ≡ 1 mod 8. Mod 125, 649 ≡ 24; repeated squaring of 7^26 mod 125 also gives 24. Since 8 and 125 are coprime, these two residues determine the value modulo 1000 uniquely, and pow(7, 2026, 1000) in Python returns 649.
conclusion: the last three digits are 649 (no leading zeros needed).""",
        "response": r"""The last three digits of `7^2026` are **649**, i.e. `7^2026 ≡ 649 (mod 1000)`.

**1. Reduce the exponent with Euler's theorem.**

Since `gcd(7, 1000) = 1` and `1000 = 2³ · 5³`:

```text
φ(1000) = φ(8) · φ(125)
        = 4 · 100
        = 400
```

So `7^400 ≡ 1 (mod 1000)`. Since `2026 = 5·400 + 26`:

```text
7^2026 = (7^400)^5 · 7^26 ≡ 1^5 · 7^26 = 7^26 (mod 1000)
```

**2. Compute `7^26 mod 1000` by repeated squaring.**

```text
7^2  = 49
7^4  ≡ 49^2  = 2401  ≡ 401 (mod 1000)
7^8  ≡ 401^2 = 160801 ≡ 801 (mod 1000)
7^16 ≡ 801^2 = 641601 ≡ 601 (mod 1000)
```

Since `26 = 16 + 8 + 2`:

```text
7^26 ≡ 601 · 801 · 49 (mod 1000)
```

Multiply step by step:

```text
601 · 801 = 481401 ≡ 401 (mod 1000)
401 · 49  = 19649  ≡ 649 (mod 1000)
```

Therefore:

```text
7^2026 ≡ 649 (mod 1000)
```

The last three digits are **649**. As a quick check, an even power of 7 is `1 mod 8`, and `649 = 8·81 + 1`; a direct modular exponentiation `pow(7, 2026, 1000)` also returns `649`."""
    },
    {
        "id": "quant-029",
        "domain": "quantitative",
        "instruction": r"A closed cylindrical can must hold 1000 cm³. The curved side material costs 1 per cm² and the top and bottom material costs 2 per cm². Find the radius and height that minimize total material cost, and the minimum cost.",
        "reasoning": r"""goal: minimize weighted surface area of a closed cylinder with fixed volume.
variables and constraint: radius r > 0, height h > 0, volume V = pi r^2 h = 1000 cm^3, so h = V/(pi r^2).
areas and cost: curved side area = 2 pi r h, cost rate 1. Top and bottom together have area 2 pi r^2, each costs 2 per cm², so combined cost is 2 * (2 pi r^2) = 4 pi r^2. Total cost C(r) = 2 pi r h + 4 pi r^2. Substitute h: 2 pi r * V/(pi r^2) = 2V/r, so C(r) = 2V/r + 4 pi r^2, with r > 0.
calculus: C'(r) = -2V/r^2 + 8 pi r. Set zero: 8 pi r^3 = 2V => r^3 = V/(4 pi) = 1000/(4 pi) ≈ 79.57747. Taking cube roots gives r ≈ 4.301270 cm. Check C''(r) = 4V/r^3 + 8 pi > 0 for r > 0, so this critical point is a minimum. As r -> 0+, 2V/r -> infinity; as r -> infinity, 4 pi r^2 -> infinity, so the local minimum is global.
height: V = pi r^2 h = 4 pi r^3 (by the optimality condition), so h = 4r ≈ 17.205080 cm. Thus the costlier caps push the optimal can to be relatively tall and narrow (h = 4r), compared with h = 2r when caps and sides cost the same.
minimum cost: at the optimum 4 pi r^2 = V/r, so C = 2V/r + V/r = 3V/r = 3000/4.301270 ≈ 697.4684 cost units (cm²-equivalent cost). Direct substitution of r and h gives side cost 2 pi r h ≈ 464.979 and caps cost 4 pi r^2 ≈ 232.489, sum ≈ 697.468, consistent.
units and rounding: V is 1000 cm³, r ≈ 4.301 cm, h ≈ 17.205 cm, minimum cost ≈ 697.47 in the currency/cost units attached to the per-cm² prices.
verify: testing r=4.25 or r=4.35 gives cost above 697.468; numerical derivative at r is near zero and second derivative positive.""",
        "response": r"""The minimum-cost can has **radius ≈ 4.301 cm**, **height ≈ 17.205 cm** (exactly `h = 4r`), and minimum total cost ≈ **697.47**.

**Set up the cost function.**

For radius `r`, height `h`, and volume `V = 1000 cm³`:

```text
π r² h = V        →        h = V / (π r²)
```

- Curved side area: `2πrh`, cost rate 1, so cost `2πrh`.
- Two circular caps: total area `2πr²`, cost rate 2, so cost `4πr²`.

```text
C(r) = 2πr · V/(πr²) + 4πr²
     = 2V/r + 4πr²
```

**Differentiate and solve.**

```text
C'(r) = -2V/r² + 8πr = 0
8πr³ = 2V
r³ = V/(4π)
```

With `V = 1000`:

```text
r = (1000/(4π))^(1/3) ≈ 4.30127 cm
```

The second derivative is:

```text
C''(r) = 4V/r³ + 8π > 0
```

for all `r > 0`, so this critical point is a minimum. Since `C(r) → ∞` as `r → 0⁺` or `r → ∞`, it is the global minimum.

**Find the height.**

Using `V = 4πr³` at the optimum:

```text
h = V/(πr²) = 4r ≈ 17.20508 cm
```

**Minimum cost.**

At the optimum `4πr² = V/r`, so:

```text
C_min = 2V/r + V/r = 3V/r = 3000/4.30127 ≈ 697.4684
```

So the optimal can is relatively tall and narrow (`h = 4r`) because the top and bottom material costs twice as much per cm² as the curved side. The minimum cost is about **697.47** in the same cost units as the per-cm² prices."""
    },
    {
        "id": "quant-030",
        "domain": "quantitative",
        "instruction": r"How many monotone lattice paths from (0,0) to (6,6), using only right and up steps, avoid both (2,2) and (4,4)? Show the inclusion-exclusion calculation.",
        "reasoning": r"""goal: count monotone paths avoiding two forbidden lattice points by inclusion-exclusion.
total paths: moving from (0,0) to (6,6) requires 6 right and 6 up steps in any order, so total = C(12,6) = 924.
paths through A=(2,2): from (0,0) to (2,2) requires C(4,2) = 6 paths. From (2,2) to (6,6) is a 4-by-4 displacement requiring C(8,4) = 70 paths. Product = 6*70 = 420.
paths through B=(4,4): from (0,0) to (4,4) is C(8,4) = 70; from (4,4) to (6,6) is C(4,2) = 6; product = 70*6 = 420.
paths through both A and B: any monotone path visiting both must visit (2,2) first, then (4,4). Counts: (0,0)->(2,2): C(4,2)=6; (2,2)->(4,4): C(4,2)=6; (4,4)->(6,6): C(4,2)=6. Product = 6^3 = 216.
inclusion-exclusion: avoid both = total - |through A| - |through B| + |through both| = 924 - 420 - 420 + 216 = 300.
verify: sanity check nonnegative and less than total. Alternative dynamic programming grid counts avoiding forbidden points also gives 300 (can verify by small table). No overcount: any path through A or B is removed; paths through both were subtracted twice, so add once.
reflect: forbidden points on a monotone route impose a partial order; the both-points count is the product over segments only if the visit order is forced, which it is because (2,2) precedes (4,4) coordinatewise.""",
        "response": r"""There are **300** such paths.

Let `A = (2,2)` and `B = (4,4)`. Number of monotone paths from `(0,0)` to `(m,n)` is `C(m+n, m)`.

**Total paths to `(6,6)`:**

```text
C(12, 6) = 924
```

**Paths through `A = (2,2)`:**

```text
(0,0) → (2,2): C(4,2) = 6
(2,2) → (6,6): C(8,4) = 70
Total: 6 · 70 = 420
```

**Paths through `B = (4,4)`:**

```text
(0,0) → (4,4): C(8,4) = 70
(4,4) → (6,6): C(4,2) = 6
Total: 70 · 6 = 420
```

**Paths through both `A` and `B`:**

A monotone path visiting both must pass through `(2,2)` first, then `(4,4)`:

```text
(0,0) → (2,2): C(4,2) = 6
(2,2) → (4,4): C(4,2) = 6
(4,4) → (6,6): C(4,2) = 6
Total: 6³ = 216
```

**Inclusion-exclusion:**

```text
avoid both = total − through A − through B + through both
           = 924 − 420 − 420 + 216
           = 300
```

The `+216` corrects for paths through both points having been subtracted twice. A direct dynamic-programming count on the `7 × 7` grid with `(2,2)` and `(4,4)` set to zero also produces **300**."""
    },
    {
        "id": "quant-031",
        "domain": "quantitative",
        "instruction": r"A fair coin is flipped repeatedly. What is the expected number of flips until the pattern HTH first appears? Show the state equations.",
        "reasoning": r"""goal: compute expected waiting time for the overlapping pattern HTH using a finite-state Markov chain.
states: track the longest suffix of the flips so far that is also a proper prefix of HTH. The prefixes are empty, H, and HT; the absorbing state is HTH. Let E0, EH, EHT be the expected additional flips from each non-absorbing state.
transitions from empty: a T leaves the longest matching suffix empty (T is not a prefix), a H moves to state H. E0 = 1 + (1/2) E0 + (1/2) EH. Rearranging: E0 = 2 + EH.
transitions from H: flipping H keeps the suffix H (HH ends in H), flipping T creates HT. EH = 1 + (1/2) EH + (1/2) EHT. Rearranging: EH = 2 + EHT.
transitions from HT: flipping H completes HTH and contributes 0 additional flips; flipping T produces HTT, whose longest suffix matching a prefix of HTH is empty (the final T matches nothing, and TT matches nothing). So EHT = 1 + (1/2) E0 + (1/2) * 0 = 1 + E0/2.
solve: substitute EHT into EH: EH = 2 + 1 + E0/2 = 3 + E0/2. Substitute into E0 = 2 + EH = 5 + E0/2. Thus E0/2 = 5 and E0 = 10. Then EH = 8 and EHT = 6.
cross-check: the general pattern waiting-time formula says expected flips for a pattern w of length L over an alphabet of size 2 is sum_{k in border lengths} 2^k, where border lengths are lengths l such that the prefix of length l equals the suffix of length l (including L). For HTH, borders: length 3 (HTH = HTH) gives 2^3 = 8; length 1 (H = H) gives 2^1 = 2; length 2 fails (HT vs TH). Sum = 10, matching the state solution.
interpretation: self-overlap raises the expectation above 8 (which is the waiting time for a non-overlapping pattern like HHT). From state HT, a T resets to empty while an H completes the pattern, and the border contribution of 2 accounts for the overlap at both ends.
verify: substituting E0=10, EH=8, EHT=6 into equations: 10 = 1+5+4 =10; 8 = 1+4+3=8; 6 = 1+5=6. Unique finite solution since the chain is absorbing with probability 1.
reflect: expected waiting times are not simply 2^length for patterns with self-overlap; the state equations catch the overlap automatically.""",
        "response": r"""The expected number of flips until **HTH** first appears is **10**.

Track only the longest suffix that is still a prefix of `HTH`: empty, `H`, or `HT`.

Let `E0`, `EH`, and `EHT` be the expected additional flips from each state.

- Using the symbol `T` for tails:

```text
E0  = 1 + (1/2)E0  + (1/2)EH     (T stays empty, H moves to state H)
EH  = 1 + (1/2)EH  + (1/2)EHT    (H keeps suffix H, T gives HT)
EHT = 1 + (1/2)E0  + (1/2)·0     (T resets to empty, H completes HTH)
```

Rearranging the first two:

```text
E0  = 2 + EH
EH  = 2 + EHT
EHT = 1 + E0/2
```

Substitute upward:

```text
EH = 2 + (1 + E0/2) = 3 + E0/2
E0 = 2 + (3 + E0/2) = 5 + E0/2
E0/2 = 5
E0 = 10
```

So `EH = 8` and `EHT = 6`, and the starting expectation is:

```text
E0 = 10 flips
```

As a cross-check, the standard pattern-waiting formula sums `2^k` over all border lengths `k`: `HTH` has borders of length 3 and length 1, giving `2³ + 2¹ = 8 + 2 = 10`. The self-overlap (`H` at both ends) is why the answer is larger than the `2³ = 8` flips a non-overlapping pattern like `HHT` would take."""
    },
    {
        "id": "quant-032",
        "domain": "quantitative",
        "instruction": r"Four points are chosen independently and uniformly at random on a circle. What is the probability that all four lie in some semicircle? Explain the general formula for n points.",
        "reasoning": r"""goal: derive the probability that n independent uniform points on a circle are contained in some semicircle, then evaluate n=4.
general setup: fix point 1 at angle 0 by rotational symmetry; other n-1 points are independent uniform on the circle. For a given point i, define event A_i: all other n-1 points lie in the clockwise semicircle of length pi starting at point i. Given point i, each other point independently falls in that semicircle with probability 1/2, so P(A_i) = (1/2)^{n-1}. The events are disjoint almost surely: if A_i and A_j both occurred with points distinct, starting from i clockwise to j must be <= pi (since j is in i's forward semicircle) and starting from j clockwise to i must be <= pi (since i is in j's forward semicircle); these two arc lengths add to 2 pi, so both must equal pi, meaning i and j are antipodal, an event of probability zero. For the same reason, if all points lie in some semicircle, there is exactly one point whose forward semicircle contains all the others: the clockwise-first point of the minimal containing arc (ties on boundaries have probability zero).
union probability: P(all in some semicircle) = sum_i P(A_i) = n * (1/2)^{n-1} = n / 2^{n-1}. The formula holds for all n >= 1 and gives 1 for n=1 and n=2, matching the fact that any two points lie in a semicircle. For n=3 it gives 3/4, the classic result.
n=4: 4 / 2^{3} = 4/8 = 1/2.
complement: the points fail to fit in any semicircle when they wrap around the circle so that no semicircle covers them all; for n=4 the complement has probability 1/2. For example, square vertices at 0, 90, 180, 270 degrees are not in a semicircle (a probability-zero exact configuration, though neighbourhoods around it contribute).
verify: total measure argument: integrating over choice of the "first" point gives n disjoint strips each of relative measure (1/2)^{n-1}; disjointness a.s. established above. For n=4 result 0.5 is between 0 and 1 and decreases toward 0 as n grows, consistent with requiring n points to cluster increasingly tightly.
reflect: the linearity/union trick works because the events are symmetric and mutually exclusive almost surely; overlapping boundaries have measure zero.""",
        "response": r"""For four random points, the probability is **1/2**.

In general, for `n` independent uniform points on a circle:

```text
P(all fit in some semicircle) = n / 2^(n-1)
```

**Why.** For each point `i`, let `A_i` be the event that all other `n − 1` points fall in the clockwise semicircle of length `π` starting at point `i`. Conditional on point `i`'s location, each other point independently lands in that half-circle with probability `1/2`, so:

```text
P(A_i) = (1/2)^(n-1)
```

The events `A_1, ..., A_n` are disjoint except on measure-zero boundary configurations. If both `A_i` and `A_j` held, the clockwise arc from `i` to `j` would be at most `π` and the clockwise arc from `j` to `i` would also be at most `π`; since those two arcs sum to `2π`, both must equal `π`, which has probability zero (antipodal points). Likewise, whenever all points fit in a semicircle, there is a unique clockwise-first point whose forward semicircle contains the others (almost surely).

Therefore:

```text
P = Σ_i P(A_i) = n · (1/2)^(n-1) = n / 2^(n-1)
```

For `n = 4`:

```text
P = 4 / 2^3 = 4/8 = 1/2
```

Sanity checks: `n = 2` gives `2/2 = 1` (any two points fit in a semicircle), `n = 3` gives `3/4`, and the probability tends to zero as `n` grows, matching the intuition that many random points rarely cluster inside one half-circle."""
    },
    {
        "id": "quant-033",
        "domain": "quantitative",
        "instruction": r"In an election, candidate A receives 10 votes and candidate B receives 8. If the 18 votes are counted in a uniformly random order, what is the probability that A is strictly ahead of B after every single vote counted? How many count orders satisfy that?",
        "reasoning": r"""goal: apply Bertrand's ballot theorem to strict lead at every prefix and convert the probability to a count.
total orders: there are 18 distinct vote slots; choosing which 10 belong to A determines the order, so total sequences = C(18,10) = 43758.
ballot theorem: for a > b, the number of sequences in which candidate A is strictly ahead of B at every prefix (including the first vote, and thus also at the final count) is (a - b)/(a + b) * C(a + b, a). The corresponding probability is (a-b)/(a+b) = (10-8)/(10+8) = 2/18 = 1/9.
reflection principle sketch: total paths from (0,0) with A as +1 and B as -1 to (18,2) difference; bad paths that touch difference 0 are reflected before first touch to paths from a different start, and the counts yield (a-b)/(a+b) fraction staying strictly positive. The theorem requires a > b and strict positivity at all nonempty prefixes; if "ahead or tied" were allowed, the count would differ.
count: 43758 / 9 = 4862. Check 4862 * 9 = 43758. Also directly (10-8)/(18) * 43758 = (1/9)*43758 = 4862.
verify: first vote must be A (probability 10/18 = 5/9), and the theorem's 1/9 is smaller, as expected because A must keep leading every step. Could verify small case: a=2,b=1: sequences total C(3,2)=3: AAB (leads 1-0,2-0,2-1) valid; ABA (1-0,1-1 tie at prefix 2) invalid; BAA starts behind invalid. 1 valid out of 3 = (2-1)/(3)=1/3, matches theorem.
conclusion: probability 1/9, count 4862 orders.""",
        "response": r"""The probability is **1/9**, and **4,862** of the 43,758 possible vote orders keep A strictly ahead after every vote.

By Bertrand's ballot theorem, when A has `a` votes and B has `b < a` votes, the fraction of count orders in which A is strictly ahead at every nonempty prefix is:

```text
(a − b) / (a + b)
```

Here `a = 10`, `b = 8`:

```text
P = (10 − 8) / (10 + 8) = 2/18 = 1/9
```

The total number of count orders is the number of ways to place the 10 A votes among 18 positions:

```text
C(18, 10) = 43,758
```

So the number of valid orders is:

```text
43,758 / 9 = 4,862
```

Thus:

```text
P = 1/9 ≈ 11.11%
Valid count orders = 4,862
```

A small check of the reflection argument: total lattice paths from `(0, 0)` to `(10, 8)` that climb by +1 for A and −1 for B number `C(18,10)`. Paths that touch zero before the end reflect to paths counted by a shifted binomial, leaving fraction `(a−b)/(a+b)` that stay strictly positive throughout. For a tiny case `a=2, b=1`, only `AAB` of the three orders qualifies, giving `1/3 = (2−1)/(2+1)`, as the theorem predicts."""
    },
    {
        "id": "quant-034",
        "domain": "quantitative",
        "instruction": r"Six people each put a hat in a pile and then each takes one at random without replacement. What is the probability that nobody gets their own hat? Give the exact fraction and approximate percentage.",
        "reasoning": r"""goal: compute the probability of a derangement of 6 items with inclusion-exclusion.
total outcomes: each assignment of 6 hats to 6 people is a uniformly random permutation, so there are 6! = 720 equally likely outcomes.
define events: E_i = person i gets their own hat. We want P(no E_i), the number of derangements divided by 6!.
inclusion-exclusion: |no E_i| = sum_{k=0}^6 (-1)^k * sum_{|S|=k} |intersection of E_i for i in S|. For a fixed set S of k people fixed to their own hats, the remaining 6-k hats can be assigned to the remaining people in (6-k)! ways. There are C(6,k) choices of S, so total = sum_{k=0}^6 (-1)^k C(6,k)(6-k)! = sum_{k=0}^6 (-1)^k 6!/k!.
compute integer counts: k=0: 720; k=1: -720; k=2: +360; k=3: -120; k=4: +30; k=5: -6; k=6: +1. Sum: 720-720=0; 0+360=360; 360-120=240; 240+30=270; 270-6=264; 264+1=265. So !6 = 265.
probability: 265/720 reduces by gcd 5: 53/144 ≈ 0.3680555556, or 36.8056%. Check sum of terms in probability form: 1 - 1 + 1/2 - 1/6 + 1/24 - 1/120 + 1/720 = 265/720 = 53/144.
interpretation: as n grows, !n/n! -> e^{-1} ≈ 0.367879; n=6 is already close at 0.368056. It is not 1/e exactly because the series is truncated at k=6, and the remainder alternates and is tiny.
verify: 53/144 * 720 = 53*5 = 265, consistent. Probability is between 1/3 and 0.4, plausible since expected fixed points = 1 but probability of zero fixed points approaches 0.368.
reflect: inclusion-exclusion is the clean tool for "avoid all of these overlapping properties"; fixing k hats leaves (6-k)! permutations regardless of which k people are chosen.""",
        "response": r"""The probability that nobody gets their own hat is:

```text
!6 / 6! = 265 / 720 = 53 / 144 ≈ 0.368056
```

That is about **36.81%**.

**Inclusion-exclusion.** Let `E_i` be the event that person `i` gets their own hat. There are `6! = 720` equally likely hat assignments. For any fixed set of `k` people, forcing each of them to get their own hat leaves `(6 − k)!` ways to assign the remaining hats. By inclusion-exclusion:

```text
!6 = Σ_{k=0}^{6} (−1)^k · C(6, k) · (6 − k)!
   = Σ_{k=0}^{6} (−1)^k · 6! / k!
```

Compute the terms:

```text
k=0:  +720
k=1:  −720
k=2:  +360
k=3:  −120
k=4:  +30
k=5:  −6
k=6:  +1
```

Summing:

```text
720 − 720 + 360 − 120 + 30 − 6 + 1 = 265
```

So there are `265` derangements, and:

```text
P = 265 / 720 = 53 / 144 ≈ 0.3680556
```

As a check, `53/144 × 720 = 265`. For large `n`, the derangement probability approaches `1/e ≈ 0.367879`, so six people are already very close to that limiting value."""
    },
    {
        "id": "concept-028",
        "domain": "concept",
        "instruction": r"What is the difference between snapshot isolation and serializable snapshot isolation, and why can snapshot isolation allow write skew? Give a concrete example and explain how SSI prevents it.",
        "reasoning": r"""goal: separate snapshot isolation's visibility guarantees from true serializability, exhibit write skew, and explain SSI's detection mechanism.
snapshot isolation (SI): each transaction reads from a consistent snapshot of committed data, typically taken at its start (or first read in some engines). It prevents dirty reads, non-repeatable reads and phantom reads within the snapshot. At commit, SI checks for write-write conflicts on the same row/item: if another concurrent transaction wrote the same row after the snapshot, one transaction aborts (first committer wins/first updater wins depending on engine). Transactions that modify disjoint rows do not conflict in this check.
write skew: two concurrent transactions can each read an overlapping set of rows, make a decision based on the invariant they observe, and then write disjoint rows. Because their write sets do not intersect, SI's commit check sees no conflict and allows both to commit. The individual transactions are valid against their snapshots, but no serial order of the two produces the final state, so the combined history is not serializable.
concrete example: a hospital schedule requires at least one doctor on call. Alice and Bob are both on call. Transaction T1 reads both rows, sees two doctors on call, and sets Alice to off-call. Concurrently T2 reads the same snapshot, sees two on call, and sets Bob to off-call. They write different rows, so SI commits both. The final table has zero doctors on call, violating an invariant that each transaction individually preserved. A classic accounting variant: two accounts with total balance >= 100; T1 checks total 200 then withdraws 100 from account A, T2 checks total 200 then withdraws 100 from account B; both commit, final total 0 violates the invariant.
how SSI prevents it: Serializable Snapshot Isolation (implemented for PostgreSQL's SERIALIZABLE level) keeps SI's snapshot reads and optimistic execution, but tracks rw-antidependencies: a dependency from T1 to T2 when T1 reads a version/item that T2 later overwrites (or T1's read would be invalidated by T2's write). A cycle in the serialization graph means non-serializable. SSI specifically detects dangerous structures: two consecutive rw-antidependencies T1 -rw-> T2 -rw-> T3 with a pivot T2, where the transactions overlap and the commit order makes the cycle possible. It aborts a transaction with a serialization failure (SQLSTATE 40001), and the application retries. SIREAD locks or predicate/version tracking record what was read; SSI can produce false positives (aborting some genuinely serializable executions) but is safe (does not allow nonserializable commit histories under its assumptions). It does not block transactions waiting for locks like two-phase locking; it detects conflicts and aborts optimistically.
other fixes: materialise the conflict by locking a common row (SELECT ... FOR UPDATE on both doctor rows or an invariant row), enforce the invariant with a database constraint/unique index where possible, or use an atomic conditional UPDATE whose WHERE clause checks the invariant. Application-level locking can work but only if all writers participate and locks are consistent.
reflect: SI prevents lost updates on the same row but not invariants spanning multiple rows. "Serializable" means there exists a serial order equivalent to the concurrent execution; SSI adds cycle detection to snapshot isolation to guarantee that property.""",
        "response": r"""**Snapshot isolation (SI)** gives each transaction a consistent snapshot of committed data and checks for write-write conflicts on the same rows at commit. It prevents dirty reads, non-repeatable reads and phantoms within a snapshot, but it is not serializable.

**Write skew** is the gap: two concurrent transactions read overlapping data, each preserves an invariant relative to its snapshot, and they write *different* rows. Because their write sets do not overlap, SI's commit check sees no conflict and both commit.

**Concrete example.** A hospital requires at least one doctor on call. Alice and Bob are both on call:

- `T1` reads the on-call table, sees Alice and Bob, and marks Alice off-call.
- `T2` concurrently reads the same snapshot, sees Alice and Bob, and marks Bob off-call.
- They write different rows, so both commit. Now nobody is on call, an invariant each transaction checked and preserved individually.

An accounting version: two accounts total 200 and an invariant says the total must stay at least 100. `T1` checks the total then withdraws 100 from account A; `T2` checks the total then withdraws 100 from account B; both write disjoint rows and commit, leaving total 0 and violating the invariant.

**How SSI fixes it.** Serializable Snapshot Isolation keeps SI's optimistic snapshot execution but adds dependency tracking. It records rw-antidependencies: `T1 →rw T2` means `T1` read something that `T2` later wrote (or would invalidate). A non-serializable execution creates a cycle in the serialization graph. SSI detects a dangerous structure of two consecutive rw-dependencies, `T1 →rw T2 →rw T3`, where `T2` is the pivot and transactions overlap/commit in a way that would close a cycle. It then aborts one transaction with a serialization failure (for PostgreSQL, SQLSTATE `40001`), and the application retries.

SSI is optimistic: it does not make readers block writers as two-phase locking does, and it can abort some transactions that would actually have been safe (false positives) to avoid missing real anomalies. Practical alternatives or complements are locking a shared row with `SELECT ... FOR UPDATE`, enforcing the rule with a database constraint/unique index, or using a single atomic conditional `UPDATE` that checks the invariant in its `WHERE` clause. The key distinction: SI protects individual rows from lost updates; SSI protects multi-row invariants by ensuring the committed history is equivalent to some serial order."""
    },
    {
        "id": "concept-029",
        "domain": "concept",
        "instruction": r"Explain covariance and contravariance for generic types and function types, using lists, read-only sequences, and Callable. Why are mutable lists invariant while function arguments are contravariant?",
        "reasoning": r"""goal: explain variance in subtyping for generic containers and functions, with read/write direction as the underlying rule.
subtyping setup: suppose Dog is a subtype of Animal. Variance describes how a generic type constructor F relates: covariant means Dog <: Animal implies F[Dog] <: F[Animal]; contravariant reverses the direction; invariant means neither holds. Sequence is covariant; list is invariant; Callable is contravariant in argument types and covariant in return types.
why mutable list is invariant: if list[Dog] were accepted as list[Animal], code holding the list as list[Animal] could append a Cat (also an Animal). The original alias typed list[Dog] would then read a Cat as a Dog, breaking type safety. Because list supports both reading (covariant position) and writing (contravariant position), the combined requirement is invariant. Python's type checkers treat list[T] as invariant even though runtime does not enforce annotations.
read-only Sequence: Sequence exposes indexed reads and iteration but no append or __setitem__. A Sequence[Dog] can safely be used wherever Sequence[Animal] is expected because every element read is a Dog, hence an Animal. It never accepts writes, so covariance is sound.
Callable direction: a function type Callable[[Arg], Ret] is a consumer of Arg (contravariant) and a producer of Ret (covariant). If code expects Callable[[Dog], Animal], it will pass a Dog to the function and expect an Animal back. A function handle_animal: Callable[[Animal], Dog] is safe to substitute: it accepts any Animal (so certainly a Dog) and returns a Dog (which is an Animal). Thus Callable[[Animal], Dog] <: Callable[[Dog], Animal]. The reverse substitution is unsound: a function accepting only Dog cannot handle a Cat that the caller may pass when expecting an Animal-accepting callable.
TypeVar declaration: class Box(Generic[T]) with covariant=True promises T is used only in output/read positions; contravariant=True for only input/consume positions; invariant is the default. Python's runtime does not enforce variance at runtime; static checkers (mypy, pyright) reject declarations that use a covariant TypeVar in an argument position or a contravariant TypeVar in a return position. Built-in protocols in typing/collections.abc follow these rules: Sequence covariant, MutableSequence invariant, Mapping invariant in key and covariant in value (key is used for both lookup input and keys output, so invariant), Callable contravariant in parameters and covariant in return.
metaphor and verify: producer = covariant (a supplier of Dogs can supply Animals), consumer = contravariant (a consumer of Animals can consume Dogs). Assigning a broader-input, narrower-output function where a narrower-input, wider-output function is expected is the sound direction. Think of the Callable assignment examples; writing a Cat into list[Dog] via an Animal-typed alias shows the failure of list covariance.
reflect: variance is about which direction data flows. If a type only outputs T, covariance is safe; if it only consumes T, contravariance is safe; if it does both, invariance is required.""",
        "response": r"""Variance describes how subtyping behaves inside a generic type. Suppose `Dog` is a subtype of `Animal`.

- **Covariant**: `F[Dog]` is a subtype of `F[Animal]` — safe when `F` only **produces/reads** values.
- **Contravariant**: `F[Animal]` is a subtype of `F[Dog]` — safe when `F` only **consumes** values.
- **Invariant**: neither direction holds — required when `F` both reads and writes values.

**Lists are invariant.** If `list[Dog]` were usable as `list[Animal]`, code with the `Animal` view could append a `Cat`:

```python
dogs: list[Dog] = [Dog()]
animals: list[Animal] = dogs       # rejected by type checkers
animals.append(Cat())              # would put a Cat into dogs
d: Dog = dogs[0]                   # unsound: it is a Cat
```

Because a mutable list both reads elements (covariant position) and accepts new elements (contravariant position), the two requirements combine into invariance.

**Read-only sequences are covariant.** `Sequence` exposes reads but no `append` or item assignment:

```python
from collections.abc import Sequence
dogs: Sequence[Dog] = [Dog()]
animals: Sequence[Animal] = dogs    # OK: every read yields a Dog, which is an Animal
```

No write path exists to inject a `Cat`, so covariance is sound. `MutableSequence` remains invariant.

**Function types are contravariant in arguments and covariant in returns.** A function is a consumer of its arguments and a producer of its result:

```python
from collections.abc import Callable

def handle_animal(a: Animal) -> Dog: ...
def handle_dog(d: Dog) -> Animal: ...

ok: Callable[[Dog], Animal] = handle_animal
# bad: Callable[[Animal], Dog] = handle_dog   # type error
```

`handle_animal` accepts anything `Animal` (so it can certainly handle a `Dog`) and returns a `Dog` (which is an `Animal`). That makes it safe wherever a `Callable[[Dog], Animal]` is expected. The reverse assignment is unsafe: `handle_dog` only promises to handle a `Dog`, but the `Callable[[Animal], Dog]` context may call it with a `Cat`.

**Variance declarations.** In Python's typing, a `TypeVar` can be declared `covariant=True` or `contravariant=True`:

```python
from typing import Generic, TypeVar

T_co = TypeVar("T_co", covariant=True)   # use only in return/read positions
T_contra = TypeVar("T_contra", contravariant=True)  # use only in argument positions
```

Checkers enforce that a covariant type variable is not used in parameter positions and a contravariant one is not used in return positions; invariant is the safe default. Built-in protocols follow this: `Sequence[T]` is covariant, `MutableSequence[T]` invariant, `Mapping[K, V]` invariant in `K` (keys are both accepted and returned) and covariant in `V`, and `Callable[[A], R]` is contravariant in `A` and covariant in `R`.

A useful intuition: **producers are covariant, consumers are contravariant**. A supplier of `Dog` is a valid supplier of `Animal`; a consumer of `Animal` is a valid consumer of `Dog`."""
    },
    {
        "id": "concept-030",
        "domain": "concept",
        "instruction": r"Explain the safety argument behind Raft's leader election and log replication. Why does majority intersection plus the up-to-date voting rule preserve committed entries, and why does a leader only commit entries from its current term?",
        "reasoning": r"""goal: give a precise safety sketch for Raft (single leader per term, log matching, leader completeness, current-term commit rule) without hand-waving.
terms and single leader: time is divided into terms with monotonically increasing term numbers; each server is follower, candidate or leader. To become leader, a candidate must receive votes from a majority of servers, and each server votes at most once per term. Two majorities of the same cluster intersect in at least one server, so two candidates in the same term cannot both get a majority. Thus at most one leader exists per term. Election safety follows.
log structure and log matching: each entry stores its term and an index; the leader appends entries and replicates them via AppendEntries. AppendEntries includes the previous entry's index and term; a follower rejects if its log does not match, otherwise it appends new entries. Raft also never overwrites an entry at a given index with one from a different term in a way that breaks consistency. Induction on index gives the log matching property: if two logs contain an entry with the same index and term, then the logs are identical up to that index. In particular, a leader never changes entries it already has.
leader completeness: if an entry e is committed in term t, then e is present in the log of every leader of every later term s > t. Proof sketch by contradiction with the smallest later term s whose leader L lacks e. e was committed in term t, so it was replicated to a majority of servers in term t. Any election majority in term s intersects that committed majority, so at least one voter holds e (by the inductive hypothesis for terms between t and s, or directly because entries are never removed once replicated to that voter without leader authority). The RequestVote rule only grants a vote if the candidate's log is at least as up-to-date as the voter's, where up-to-date compares last entry term first, then last entry index. Lacking e, candidate L cannot have a log that is at least as up-to-date as a voter whose log contains e: if that voter's last term > L's last term, L is behind; if equal last term, L's last index must be smaller or its log would match the voter's up to that term by log matching and include e. So L cannot get that voter's vote, contradicting its election majority. Hence every later leader contains e and retains it (leaders only append to their own logs; entries are replicated in order).
commit rule: a leader knows an entry from its current term is committed once it is stored on a majority of servers (equivalently, leader's commit index advances to that entry's index once a majority has replicated up to it). It does not mark an entry from a prior term as committed merely because it is replicated on a majority; doing so is unsafe as shown by the Raft Figure 8 scenario, where an old-term entry can sit on a majority yet be overwritten by a future leader that wins with a different log. By only advancing commitIndex based on a current-term majority, Raft ensures a committed current-term entry drags all preceding entries in the leader's log (which match committed history by log matching) into committed state. Once a current-term entry is committed, earlier entries become committed indirectly.
safety conclusion: leaders are unique per term, logs agree by index/term and never rewrite committed prefixes, and every future leader contains committed entries. Applying committed entries in index order to a deterministic state machine yields identical states (state machine safety) across servers.
liveness nuance: safety does not depend on timeouts; timeouts/randomized election timeouts only affect liveness (electing a leader). Network partitions can block progress but cannot create two leaders in one term or erase committed entries.
reflect: the three interlocking pieces are quorum intersection (at most one leader per term and majority replication), the voting restriction (a candidate missing a committed entry cannot win), and the current-term commit rule (avoid committing old-term entries based on possibly stale majority replicas, which could still be overwritten).""",
        "response": r"""Raft's safety rests on three interlocking pieces: **quorum intersection**, the **up-to-date voting rule**, and the **current-term commit rule**.

**1. At most one leader per term.** A candidate needs votes from a majority, and each server votes at most once per term. Any two majorities in the same cluster intersect, so two candidates in one term cannot both gather a majority. Terms are strictly increasing, so a stale leader from an older term can never act as leader for a newer term.

**2. Log matching.** Each log entry carries an index and the term in which it was created. A leader sends `AppendEntries` with the previous entry's index and term; a follower rejects the request if its own log does not have the same entry there. Inductively, if two logs contain an entry with the same index and term, then their prefixes up to that index are identical. A leader never overwrites or deletes entries in its own log.

**3. Leader completeness.** If an entry `e` was committed in term `t`, every leader in every later term contains `e`. Suppose for contradiction that term `s > t` is the first later term whose leader `L` lacks `e`.

- Committing `e` in term `t` required `e` on a majority of servers.
- `L`'s election majority intersects that committed majority, so at least one voter in `L`'s election holds `e` (by induction, intermediate leaders also preserved it).
- A server grants a vote only if the candidate's log is **at least as up-to-date**, compared first by the term of its last entry and then by the index of that last entry.
- `L`, missing `e`, cannot be at least as up-to-date as a voter whose log contains `e`: if that voter's last entry has a higher term, `L` is behind on term; if the last terms match, `L`'s last index is smaller (otherwise log matching would force `L` to contain the committed prefix including `e`).
- Therefore that voter cannot vote for `L`, contradicting `L`'s majority.

So every later leader includes `e`, and because leaders only append and replicate in order, `e` remains in committed prefixes.

**4. Why commit only current-term entries by counting replicas.** A leader advances its commit index when an entry **from its current term** is stored on a majority. It must not conclude that an entry from an earlier term is committed just because it observes it on a majority; Raft's Figure 8 scenario shows an old-term entry replicated on a majority can still be overwritten by a future leader elected with a different log. Once a current-term entry reaches a majority, it is genuinely committed, and log matching means all earlier entries in the leader's log are committed with it (the leader's log contains the committed prefix).

**Putting it together:** unique leaders per term, matching logs, leader completeness, and the current-term commit rule guarantee that once an entry is committed it is never lost or overwritten, and all servers apply the same committed entries in index order to their state machines. Randomized election timeouts matter only for liveness (eventually electing a leader); they are not needed for these safety properties. Network partitions can delay progress, but cannot produce two leaders in one term or erase a committed entry."""
    },
    {
        "id": "concept-031",
        "domain": "concept",
        "instruction": r"What is the difference between linearizability and sequential consistency for a shared register? Give a concrete execution that is sequentially consistent but not linearizable.",
        "reasoning": r"""goal: separate sequential consistency's program-order total order from linearizability's real-time constraint, with a witness execution.
sequential consistency (SC): every operation appears to execute atomically in some total order that is consistent with each process's program order. There is no requirement that the order respect real time across different processes: an operation that completes before another starts on a different process may still be ordered after it if per-process program order permits.
linearizability: every operation appears to take effect atomically at some instant between its invocation and response, and the resulting total order extends the real-time (happens-before) order: if operation A completes before operation B begins, A must come before B in the order. It also respects per-process program order, which is a special case of real-time because operations in one process do not overlap. Linearizability is therefore stronger and adds the "local" or real-time constraint.
witness, single atomic read/write register initially 0:
Process P1 performs write(1). The call is invoked and returns (write completes).
After that completion, process P2 starts and performs read(), which returns 0. (They do not overlap in real time.)
sequential consistency check: construct the total order read() returning 0 first, then write(1). This respects P1's program order (only one op) and P2's program order (only one op), and the register semantics are valid: read before write sees initial 0, then write sets 1. The execution is therefore SC-consistent.
linearizability check: no linearization exists. The write completed before the read was invoked, so real-time order forces write(1) before read(). But write(1) sets the register to 1 and no other write occurs, so a read after it must return 1 (or any later written value), not 0. There is no instant within the read's interval where it could see 0 after the write took effect. The execution is therefore not linearizable.
variation with overlapping operations: if P1's write and P2's read overlapped, read returning 0 or 1 could both be linearizable by placing read before or after write within overlap; the violation requires non-overlap (write completes before read starts).
composability: linearizability is compositional: a history of a composite object is linearizable if each subobject's history is linearizable, because local real-time orders can be combined into a global one consistent with real time (with standard caveats about simultaneous events). SC is not compositional: two objects can each be SC but their composition may admit no single SC order consistent with all processes. This is why linearizable registers are the usual building block for distributed protocols.
other examples: stale read after completed write (above); or processes seeing writes in different orders under weak memory. Sequential consistency allows the stale read in the total order read-then-write, while linearizability forbids it. Conversely every linearizable execution is sequentially consistent because real-time order includes program order.
reflect: the one-sentence distinction: SC = some total order respecting each process's program order; linearizability = some total order respecting real time (and hence program order), with each operation taking effect inside its invocation-response interval.""",
        "response": r"""**Sequential consistency (SC)** requires a total order of operations that respects each process's program order. **Linearizability** requires a total order that additionally respects **real time**: if operation A completes before operation B starts, A must come before B, and each operation must appear to take effect at some instant between its invocation and response. Linearizability is strictly stronger.

**Concrete SC-but-not-linearizable execution.** Start with a single read/write register `x = 0`.

```text
P1: write(1) ── completes
P2:                read() ── starts after the write completed, returns 0
```

The write returns before the read is invoked, so the operations do not overlap.

- **It is sequentially consistent.** No cross-process real-time rule applies in SC. The total order `read() → write(1)` respects each process's program order (each has only one operation), and it explains the result: the read sees the initial 0, then the write sets 1.
- **It is not linearizable.** The write completed before the read began, so any linearization order must put `write(1)` before `read()`. After a completed write of `1` with no other writes, a subsequent read must return `1`, never `0`. There is no point inside the read's execution interval where it could legitimately see the old value.

If the write and read overlapped in time, the read returning 0 could be linearized before the write; the violation specifically needs the real-time ordering `write precedes read`.

**Why the distinction matters in distributed systems.** Linearizability is **compositional** (local): if each component object is linearizable, a history built from them is linearizable with respect to real-time order, which is what lets you build correct higher-level primitives from linearizable registers, locks and CAS objects. Sequential consistency is not compositional; individually SC objects can compose into an execution with no global SC order. Also, every linearizable execution is sequentially consistent, because program order is a special case of real-time order.

A simple memory hook: **SC = some total order consistent with each thread's program order; linearizability = some total order consistent with real time.** The stale read after a completed write is legal under SC but impossible under linearizability."""
    },
    {
        "id": "debug-030",
        "domain": "debugging",
        "instruction": r"My query is: SELECT c.id, o.id FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.status = 'paid'. Customers with no paid orders disappear completely, as if the LEFT JOIN were an INNER JOIN. Why does this happen, and how do I keep every customer while still returning only their paid orders?",
        "reasoning": r"""goal: explain null rejection after an outer join and give correct alternatives.
logical evaluation order: SQL evaluates FROM/JOIN with its ON condition first, then WHERE, then SELECT. For a LEFT JOIN, every row from the left table is produced. If a matching right row exists, it is extended with right columns; if no row matches, the right columns are filled with NULL. Only after that extension does WHERE filter rows.
the bug: for a customer with no matching order, o.status is NULL. The predicate o.status = 'paid' evaluates to UNKNOWN for NULL (three-valued logic). WHERE keeps only rows whose predicate is TRUE, so UNKNOWN rows are discarded. For a customer with only unpaid orders, matching order rows exist but each has status != 'paid', so those rows are filtered too. The result keeps only rows where a matching paid order exists, which is exactly INNER JOIN behaviour. Any null-rejecting predicate on the right table in WHERE (e.g. o.status = ..., o.amount > 10) converts a LEFT JOIN into an effective inner join.
fix 1: put the right-table filter in the ON clause: LEFT JOIN orders o ON o.customer_id = c.id AND o.status = 'paid'. Now the join either matches a paid order or produces the NULL extension for the customer, and WHERE has no right-table predicate to discard it. Customers with no paid orders remain with NULL o.id / NULL status.
fix 2: if you must keep the predicate in WHERE, explicitly allow the NULL-extension rows: WHERE o.status = 'paid' OR o.id IS NULL. Be careful with rows where o.id is non-null but status is unpaid: they fail both branches as desired. However, moving the predicate to ON is clearer and avoids confusion with composite conditions. If SELECT * is a concern, a matched orders row cannot have o.id NULL because orders.id is a primary key; more generally use the join key or another non-null right column for the IS NULL check.
if the intent is only customers who have at least one paid order: use INNER JOIN ... WHERE o.status='paid', or EXISTS (SELECT 1 FROM orders o WHERE o.customer_id=c.id AND o.status='paid'). EXISTS avoids duplicate customer rows when multiple paid orders exist.
duplicates note: even with LEFT JOIN fixed, multiple paid orders produce multiple rows per customer. If one row per customer is wanted, aggregate (e.g. COUNT(o.id) FILTER (WHERE ...)) or use EXISTS/LEFT JOIN LATERAL with LIMIT 1.
verify mentally: customers with zero orders -> one NULL-extended row kept; customer with one paid -> one matched row; customer with two paid -> two rows; customer with only unpaid -> one NULL-extended row with no matched order because ON requires paid. Good.""",
        "response": r"""Because `WHERE` is evaluated **after** the `LEFT JOIN`, and `o.status = 'paid'` is null-rejecting. When a customer has no matching order, the `LEFT JOIN` produces a row with `o.status = NULL`. The predicate becomes `NULL = 'paid'`, which is `UNKNOWN`, and `WHERE` keeps only rows that evaluate to `TRUE`. So every customer without a paid order is filtered out, turning the outer join into an effective inner join. Customers with only unpaid orders also vanish because their matched rows fail the filter.

**Fix: move the right-table condition into the `ON` clause.**

```sql
SELECT c.id, o.id
FROM customers c
LEFT JOIN orders o
  ON o.customer_id = c.id
 AND o.status = 'paid';
```

Now the join itself decides whether an order matches. A customer with no paid orders still gets a row with `o.id` and `o.status` as `NULL`, and there is no `WHERE` predicate to discard it. With multiple paid orders, that customer simply appears once per paid order.

**Alternative if you must keep it in `WHERE`:**

```sql
SELECT c.id, o.id
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.id
WHERE o.status = 'paid' OR o.id IS NULL;
```

That also preserves the NULL-extended rows, but moving the condition into `ON` is clearer: filtering right-side rows is part of choosing what the join matches, not a post-join row filter.

Two related notes:

- If you actually want **only** customers who have at least one paid order, then an inner join (`JOIN ... WHERE o.status = 'paid'`) is correct. `EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id AND o.status = 'paid')` does the same without duplicating customers when there are several paid orders.
- Avoid `SELECT *` with the `OR o.id IS NULL` style: use a non-null join key or primary-key column for the null test so you do not accidentally keep matched rows whose tested column happens to be nullable.

General rule: a `LEFT JOIN` turns into an inner join whenever `WHERE` contains a predicate on the right table that is false or `UNKNOWN` for the NULL-extended row. Put right-table filters in `ON` unless you deliberately want to filter out unmatched rows."""
    },
    {
        "id": "debug-031",
        "domain": "debugging",
        "instruction": r"My Python regex call re.findall(r'(\d+)-(\d+)', text) returns tuples like ('12', '34') instead of the full matches '12-34', and when I change it to one capturing group I get only that group. Why does findall change its return shape, and how do I return full matches while still extracting the two numbers?",
        "reasoning": r"""goal: explain re.findall's group-dependent return format and show alternatives for full matches and captured fields.
rule: re.findall(pattern, string) returns a list of matches, but the element type depends on capturing groups in the pattern. Zero capturing groups: list of full matched substrings. Exactly one capturing group: list of strings matched by that group (not the full match). Two or more capturing groups: list of tuples, one string per capturing group. Non-capturing groups (?:...) and lookarounds do not count as capturing groups. Empty matches still appear if the pattern can match empty, which can produce surprising '' entries.
why the user sees tuples: (\d+)-(\d+) has two capturing groups, so findall reports the group contents, dropping the surrounding full match. With one capturing group around only the first number, findall returns just that group. This is documented behaviour, not a bug.
fix 1 for full matched strings only: remove capturing groups with non-capturing groups: re.findall(r'\d+-\d+', text) or re.findall(r'(?:\d+)-(?:\d+)', text) both return full matches ['12-34', '56-78'].
fix 2 to get both full match and pieces: iterate over re.finditer(r'(\d+)-(\d+)', text). Each match object m has m.group(0) = full match, m.groups() = ('12','34'), and m.group(1), m.group(2). List comprehension [m.group(0) for m in re.finditer(...)] gives full matches; [m.groups() for ...] gives pairs. Named groups (?P<first>\d+)-(?P<second>\d+) are still capturing, so findall returns tuples of named group values too; with finditer use m.group('first') / m.groupdict().
other subtlety: if the pattern has one group plus the full match desired, use m.group(0) via finditer instead of findall. Don't use re.findall and reassemble full match from groups unless you know the separator/format; the original separator may vary.
verify with sample text: text = 'ids: 12-34, 56-78'. re.findall(r'(\d+)-(\d+)', text) -> [('12','34'), ('56','78')]. re.findall(r'\d+-\d+', text) -> ['12-34','56-78']. list(re.finditer(...)) -> [m.group(0), ...] -> ['12-34','56-78']; m.groups() -> pairs.
reflect: re.findall is a convenience wrapper whose output flattens to groups when groups exist; use finditer when you need structured match objects or mixed full match and group data.""",
        "response": r"""`re.findall` changes its output shape based on how many **capturing groups** the pattern contains:

- **0 capturing groups**: returns a list of full-match strings.
- **1 capturing group**: returns a list of strings matching that group (the full match is not included).
- **2 or more capturing groups**: returns a list of tuples, one value per group.

Your pattern `(\d+)-(\d+)` has two capturing groups, so `findall` returns `[('12', '34'), ...]`. If you keep only one group, it returns just that group's text. That is documented behaviour: non-capturing groups `(?:...)` do not count, but ordinary parentheses do.

**Return the full matches while still extracting the parts.** Use `re.finditer`, which gives match objects:

```python
import re

text = "ids: 12-34, 56-78"
pattern = re.compile(r"(\d+)-(\d+)")

full_matches = [m.group(0) for m in pattern.finditer(text)]
pairs = [m.groups() for m in pattern.finditer(text)]

assert full_matches == ["12-34", "56-78"]
assert pairs == [("12", "34"), ("56", "78")]

for m in pattern.finditer(text):
    print(m.group(0), m.group(1), m.group(2))
```

If you only need the full matched substrings and not the pieces, use a pattern with no capturing groups:

```python
assert re.findall(r"\d+-\d+", text) == ["12-34", "56-78"]
assert re.findall(r"(?:\d+)-(\d+)", text) == ["34", "78"]  # one group: only group 1
```

Named groups are still capturing groups, so `(?P<left>\d+)-(?P<right>\d+)` also makes `findall` return tuples. With `finditer`, use `m.group("left")`, `m.group("right")` or `m.groupdict()` to read them by name.

Rule of thumb: use `re.findall` when a flat list of full matches (or group tuples) is enough; use `re.finditer` when you need the full match and captured groups together, positions, or named fields."""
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

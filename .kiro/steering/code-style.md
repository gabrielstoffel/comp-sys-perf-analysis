# Code style: clean, human-readable, simple

Write code a person reads top to bottom and understands without decoding it.
Favour clarity over cleverness and over brevity. More lines is fine when the
lines are plainer. Keep to a **simple, beginner-level Python** so anyone on the
project can see what each step does.

This is the house style for all Python in this repository (the `pipeline/`
package and its tests). It was distilled from rewriting
`etapa2/src/pipeline/run_harness.py`; use that file as the worked example.

## Principles

- **One step per line, with a name.** Give each intermediate value a plain
  variable name instead of chaining calls. `lines = text.splitlines()` then
  `last = lines[-1]`, not `text.splitlines()[-1]`.
- **Plain `if`/`else` instead of ternaries.** Write `if resuming: mode = "a"`
  / `else: mode = "w"`, not `"a" if resuming else "w"`. Never bury a ternary
  inside a function call argument.
- **No boolean variable passed as a flag.** Don't write
  `mkdir(exist_ok=resuming)`. Branch with `if resuming:` so the reader sees
  both cases.
- **Loops over comprehensions when there is a condition.** A `for` loop with an
  `if` and `.append()` is clearer than a comprehension with a filter. Keep a
  comprehension only when it is a trivial one-to-one map with no condition.
- **Avoid advanced idioms.** No `iter(callable, sentinel)`, no walrus `:=`, no
  one-liner `a = b = 0` (write `a = 0` then `b = 0`), no clever `or` fallbacks
  (`x or default`) when an `if x is None:` is clearer.
- **Short comment on each phase, saying _why_.** Above each block, one plain
  sentence explaining the intent, not restating the code. The code says what;
  the comment says why.
- **Small, flat functions.** Group a function into a few labelled phases. Don't
  over-decompose into one-line helpers, and don't thread closures through
  helpers. A longer, readable function beats a maze of tiny ones.
- **Group many parameters into a small frozen dataclass** when the same cluster
  of values is passed around together (see `Campaign` in `run_harness.py`).
- **Plain-sentence error and log messages.** `raise RuntimeError(f"nix build
  {attr} failed: ...")`, not a templated `X != Y`.

## Docstrings and comments

- Docstrings on public functions and modules, and only where they add meaning.
- Comments explain the non-obvious *why*. Delete comments that just echo the
  line below them.
- Do not write self-referential docstrings ("Logs x.started then ...") or
  numbered-step docstrings that restate a short body.

## Logging

- Log every code path that is **not** the measured run, using the `Logger`
  (`pipeline/logger.py`): `log.info/warn/error("<step>.<phase>", **data)`.
- The one exception: emit nothing during the timed solve in the executor, so
  logging never perturbs a measurement — log setup and teardown only.
- Functions take `log: Logger | None = None` and default to `NullLogger()`.

## What good looks like (from run_harness.py)

```python
# Open the event log. A fresh campaign starts a new file ("w"); a resumed one
# appends to the existing file ("a") so earlier events are kept.
events_path = run_dir / "events.jsonl"
if resuming:
    log_mode = "a"
else:
    log_mode = "w"
log_file = events_path.open(log_mode, encoding="utf-8")
```

Not this (dense, hard to scan):

```python
with (run_dir / "events.jsonl").open("a" if resuming else "w", encoding="utf-8") as log_file:
```

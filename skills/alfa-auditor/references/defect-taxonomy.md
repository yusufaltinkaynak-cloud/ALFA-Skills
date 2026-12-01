# Defect taxonomy

Patterns worth checking in every audit. Each line: pattern -> what to look for.

## Boundaries and arithmetic
- Off-by-one in loops/slices -> `range(len(x) - 1)`, `x[1:]`, `<=` vs `<`.
- Empty / singleton input -> division by zero on `len(x)`, `max([])`, `x[0]`.
- Integer division / rounding -> `//` where a float was meant, banker's rounding.
- Overflow / precision -> money in floats, `==` on floats, accumulation drift.
- Inclusive vs exclusive end dates and ranges.

## Control flow
- Inverted condition or wrong operator (`>` vs `>=`, `is` vs `==`).
- `and`/`or` precedence, `not a == b`.
- Early `return`/`break`/`continue` skipping required work.
- Loop variable captured late in closures / lambdas.
- Fall-through or missing default branch.

## Data handling
- Mutable default arguments (`def f(x=[])`).
- Aliasing: returning internal lists/dicts that callers then mutate.
- Mutating the caller's input in place unexpectedly.
- Shallow vs deep copy.
- Iterating over a collection while modifying it.
- Dictionary key mistakes, wrong field name, wrong index.
- Sorting stability / wrong sort key / sorting strings that should be numbers.

## Errors
- `except:` / `except Exception:` that hides real failures.
- Returning `None`/`-1` on error and callers not checking.
- Partial writes left behind on failure; no rollback.
- Retry loops with no limit or no backoff.
- Error messages that leak secrets.

## Resources
- `open()` without `with`; connections/cursors not closed; locks not released
  on exceptions; temp files not removed.

## State, time, caching
- Cache never invalidated / keyed on the wrong thing.
- Naive vs timezone-aware datetimes; DST; `datetime.now()` vs UTC.
- Order of updates leaving inconsistent state if interrupted.

## Concurrency
- Check-then-act (TOCTOU), unsynchronised counters, double-checked locking.

## API and units
- Wrong argument order, ms vs s, bytes vs str, encoding defaults on Windows.

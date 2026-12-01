# Optimisation playbook

## Typical hot spots and fixes
| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| Time grows quadratically | Nested loops, `x in list` inside loop, repeated `list.index`, string `+=` in loop | dict/set lookup, precompute index, `''.join` |
| Same value computed repeatedly | Missing memoisation, recomputation inside loop | hoist out of loop, `functools.lru_cache` |
| Sorting inside a loop | Re-sorting per query | sort once, `bisect`, heap |
| Many small DB/HTTP calls (N+1) | Query per item | batch query, join, bulk endpoint |
| High RAM | Loading whole file/table | stream/iterate, chunks, generators, smaller dtypes (`float32`, categoricals) |
| Python loop over numbers | Interpreter overhead | numpy/pandas vectorisation |
| Disk heavy | Many small writes, repeated reads | buffer writes, read once, memory-map |
| GPU idle / OOM | Tiny batches, CPU-bound loader, fp32 everywhere | larger batches, more loader workers, mixed precision, gradient checkpointing |
| Slow startup | Heavy imports | lazy import |

## Measuring
- Wall time: `time.perf_counter`, median of >=5 runs after a warm-up.
- CPU profile: `python -m cProfile -s cumtime script.py | head -40`.
- Memory: `tracemalloc` (peak), `/usr/bin/time -v` (max RSS), `memory_profiler`.
- GPU: `nvidia-smi dmon`, `torch.cuda.max_memory_allocated()`.
- Disk: `iostat`, Windows Resource Monitor, count of read/write calls.

## Complexity reminders
- `list.__contains__` O(n), `set/dict` O(1) average.
- `list.pop(0)` O(n); use `collections.deque`.
- `sorted` O(n log n); `heapq.nsmallest(k)` O(n log k).

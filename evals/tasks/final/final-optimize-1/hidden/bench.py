"""Benchmark input for access_report.summarize.

bench_args() returns the positional arguments for summarize(*args).
Run directly to time the module found in the current directory.
"""

import random


def bench_args():
    rng = random.Random(20261201)
    paths = [f"/api/v1/resource{i:03d}/items" for i in range(100)]
    weights = [1.0 / (i + 1) for i in range(len(paths))]
    lines = []
    for i in range(4000):
        r = rng.random()
        if r < 0.01:
            lines.append("garbage line without separators")
            continue
        if r < 0.02:
            lines.append(f"2026-11-03T25:00:00Z|u{i}|/api/x|200|5")  # bad timestamp
            continue
        sec = rng.randrange(0, 86400 * 3)
        ts = f"2026-11-{3 + sec // 86400:02d}T{(sec // 3600) % 24:02d}:{(sec // 60) % 60:02d}:{sec % 60:02d}Z"
        user = f"user{rng.randrange(4000)}"
        path = rng.choices(paths, weights)[0]
        status = rng.choice([200] * 18 + [404, 503])
        ms = int(rng.lognormvariate(4, 0.8))
        lines.append(f"{ts}|{user}|{path}|{status}|{ms}")
    return (lines,)


if __name__ == "__main__":
    import time

    import access_report

    args = bench_args()
    t = time.perf_counter()
    access_report.summarize(*args)
    print(f"{time.perf_counter() - t:.3f} s")

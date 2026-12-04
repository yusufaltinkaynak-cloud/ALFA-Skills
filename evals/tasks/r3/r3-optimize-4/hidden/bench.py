"""Benchmark input for sessions.session_report."""
import random


def bench_args():
    rng = random.Random(20261204)
    kinds = ["view"] * 12 + ["click"] * 6 + ["add_to_cart", "purchase"]
    events = []
    for u in range(2000):
        t = rng.randrange(0, 86400)
        for _ in range(rng.randrange(20, 60)):
            t += rng.choice([5, 30, 120, 600, 1800, 1801, 7200])
            ev = (f"user{u:04d}", t, rng.choice(kinds))
            events.append(ev)
            if rng.random() < 0.05:
                events.append(ev)
    rng.shuffle(events)
    return (events, 2)

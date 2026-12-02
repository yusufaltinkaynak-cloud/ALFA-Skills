"""Benchmark input for reconcile.reconcile.

bench_args() returns the positional arguments for reconcile(*args).
Run directly to time the module found in the current directory.
"""

import random
from datetime import date, timedelta


def bench_args():
    rng = random.Random(4242)
    start = date(2026, 1, 1)
    ledger = []
    bank = []
    n = 900
    for i in range(n):
        amount = f"{rng.choice([-1, 1]) * rng.randrange(100, 500000) / 100:.2f}"
        d = start + timedelta(days=rng.randrange(120))
        ledger.append({"id": f"L{i:05d}", "date": d.isoformat(), "amount": amount, "ref": f"INV-{i}"})
        if rng.random() < 0.85:
            shift = rng.choice([-4, -2, -1, 0, 0, 0, 1, 2, 3, 5])
            bank.append({"id": f"B{i:05d}", "date": (d + timedelta(days=shift)).isoformat(),
                         "amount": amount, "ref": f"TRF {i}"})
    for i in range(60):  # recurring fees with identical amounts
        d = start + timedelta(days=2 * i)
        ledger.append({"id": f"F{i:05d}", "date": d.isoformat(), "amount": "-12.50", "ref": "fee"})
        bank.append({"id": f"BF{i:05d}", "date": (d + timedelta(days=1)).isoformat(), "amount": "-12.5", "ref": "fee"})
    rng.shuffle(bank)
    rng.shuffle(ledger)
    return (bank, ledger)


if __name__ == "__main__":
    import time

    import reconcile

    args = bench_args()
    t = time.perf_counter()
    reconcile.reconcile(*args)
    print(f"{time.perf_counter() - t:.3f} s")

import random


def bench_args():
    rng = random.Random(42)
    n = 4500
    emails = [f"user{rng.randint(0, 4000)}@example.com" for _ in range(n)]
    recs = [{"id": i, "email": (" " if i % 7 == 0 else "") + (e.upper() if i % 5 == 0 else e)} for i, e in enumerate(emails)]
    return (recs,)

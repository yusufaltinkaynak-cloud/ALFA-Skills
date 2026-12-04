"""Benchmark input for dedupe.find_duplicates."""
import random


def make_records(n, seed):
    rng = random.Random(seed)
    people = n // 3
    recs = []
    for i in range(n):
        p = rng.randrange(people)
        local = f"person.{p}"
        r = rng.random()
        if r < 0.3:
            email = f"{local}+crm{rng.randrange(5)}@gmail.com"
        elif r < 0.5:
            email = f"{local.replace('.', '')}@googlemail.com"
        elif r < 0.7:
            email = f" {local.upper()}@example.org "
        else:
            email = ""
        q = rng.random()
        if q < 0.4:
            phone = f"07700 9{p:05d}"
        elif q < 0.6:
            phone = f"+44 7700 9{p:05d}"
        elif q < 0.7:
            phone = "123"
        else:
            phone = ""
        recs.append({"id": f"c{i:05d}", "created": f"2025-{1 + rng.randrange(12):02d}-{1 + rng.randrange(28):02d}",
                     "email": email, "phone": phone, "name": f"Person {p}"})
    rng.shuffle(recs)
    return recs


def bench_args():
    return (make_records(300, 20261204),)

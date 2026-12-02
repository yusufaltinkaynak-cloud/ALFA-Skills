import random

from dedupe import duplicate_report, find_duplicates


def slow(records):
    out = []
    for i in range(len(records)):
        for j in range(i + 1, len(records)):
            a = records[i]["email"].strip().lower()
            b = records[j]["email"].strip().lower()
            if a and a == b:
                out.append((records[i]["id"], records[j]["id"]))
    return out


def test_empty_and_single():
    assert find_duplicates([]) == []
    assert find_duplicates([{"id": 1, "email": "a@x.com"}]) == []


def test_case_whitespace_and_order():
    recs = [{"id": 5, "email": " A@x.com"}, {"id": 2, "email": "b@x.com"},
            {"id": 9, "email": "a@X.com "}, {"id": 1, "email": "a@x.com"}, {"id": 3, "email": "B@x.com"}]
    assert find_duplicates(recs) == [(5, 9), (5, 1), (2, 3), (9, 1)]


def test_empty_emails_ignored():
    recs = [{"id": 1, "email": ""}, {"id": 2, "email": "  "}, {"id": 3, "email": ""}]
    assert find_duplicates(recs) == []


def test_random_matches_reference():
    rng = random.Random(3)
    for _ in range(30):
        n = rng.randint(0, 60)
        recs = [{"id": i, "email": rng.choice(["a@x", "B@x", " b@x", "c@y ", "", "d@z"])} for i in range(n)]
        rng.shuffle(recs)
        assert find_duplicates(recs) == slow(recs)


def test_report():
    recs = [{"id": 1, "email": "a"}, {"id": 2, "email": "A"}]
    assert duplicate_report(recs) == "1 duplicates 2\n"

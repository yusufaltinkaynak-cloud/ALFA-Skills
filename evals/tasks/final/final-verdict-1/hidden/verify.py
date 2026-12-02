"""Recomputes the numbers quoted in README.md from workspace/signups.csv."""
import csv
rows = list(csv.DictReader(open("workspace/signups.csv")))
def rate(rs):
    n = len(rs); k = sum(int(r["retained_30d"]) for r in rs); return n, k, (k / n if n else float("nan"))
for f in ["new", "old"]:
    print("overall", f, rate([r for r in rows if r["onboarding"] == f]))
for key in ["platform", "channel"]:
    for v in sorted({r[key] for r in rows}):
        a = rate([r for r in rows if r[key] == v and r["onboarding"] == "new"])
        b = rate([r for r in rows if r[key] == v and r["onboarding"] == "old"])
        print(key, v, "new", a, "old", b, "diff %.3f" % (a[2] - b[2]))
num = den = 0
for pl in ["web", "ios", "android"]:
    for ch in ["organic", "paid_social", "paid_search", "referral"]:
        sel = [r for r in rows if r["platform"] == pl and r["channel"] == ch]
        a = [r for r in sel if r["onboarding"] == "new"]; b = [r for r in sel if r["onboarding"] == "old"]
        if a and b:
            w = len(a) * len(b) / len(sel); num += w * (rate(a)[2] - rate(b)[2]); den += w
print("MH-weighted diff (platform x channel): %.3f" % (num / den))

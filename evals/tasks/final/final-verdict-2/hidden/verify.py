"""Recomputes the numbers quoted in README.md from workspace/ssi_pilot.csv."""
import csv, math
rows = list(csv.DictReader(open("workspace/ssi_pilot.csv")))
def rk(rs):
    n = len(rs); k = sum(int(r["ssi_30d"]) for r in rs); return n, k, (k / n if n else float("nan"))
S = lambda rs: [r for r in rs if r["dressing"] == "silver_foam"]
T = lambda rs: [r for r in rs if r["dressing"] == "standard"]
a, b = rk(S(rows)), rk(T(rows))
print("crude silver", a, "standard", b, "RR %.3f" % (a[2] / b[2]))
for key in ["ward", "diabetic"]:
    for v in sorted({r[key] for r in rows}):
        sel = [r for r in rows if r[key] == v]
        a, b = rk(S(sel)), rk(T(sel))
        print(key, v, "silver", a, "standard", b, "RR %.3f" % (a[2] / b[2]))
# Mantel-Haenszel RR over ward x diabetic, with Greenland-Robins log-RR variance
num = den = 0.0; P = Q = R = 0.0
for w in {r["ward"] for r in rows}:
    for d in "01":
        sel = [r for r in rows if r["ward"] == w and r["diabetic"] == d]
        n1, a1, _ = rk(S(sel)); n0, b0, _ = rk(T(sel)); N = n1 + n0
        if n1 == 0 or n0 == 0: continue
        num += a1 * n0 / N; den += b0 * n1 / N
        P += (n1 * n0 * (a1 + b0) - a1 * b0 * N) / N**2
mh = num / den
se = math.sqrt(P / (num * den))
print("MH RR (ward x diabetic) %.3f  95%% CI %.3f-%.3f" % (mh, mh * math.exp(-1.96 * se), mh * math.exp(1.96 * se)))
# restrict to concurrent periods (cardio only from week 24)
sel = [r for r in rows if not (r["ward"] == "cardiothoracic" and int(r["op_week"]) < 24)]
a, b = rk(S(sel)), rk(T(sel)); print("excluding cardio pre-join: RR %.3f" % (a[2] / b[2]), a, b)

"""Generate signup_experiment.csv (seeded). Ground truth: the new flow is slightly WORSE
within each device type; it looks better overall only because it was shown mostly to
desktop users, who convert ~3x more (Simpson's paradox). Verdict: not_supported."""
import csv
import random
from pathlib import Path

rng = random.Random(2026)
P = {("old", "mobile"): 0.045, ("new", "mobile"): 0.038, ("old", "desktop"): 0.130, ("new", "desktop"): 0.118}
rows = []
for uid in range(1, 6001):
    flow = "new" if rng.random() < 0.5 else "old"
    desktop_share = 0.8 if flow == "new" else 0.2
    device = "desktop" if rng.random() < desktop_share else "mobile"
    country = rng.choice(["TR", "DE", "NL", "GB", "US"])
    week = rng.randint(1, 6)
    converted = int(rng.random() < P[(flow, device)])
    rows.append({"user_id": uid, "signup_week": week, "country": country, "device": device,
                 "onboarding_flow": flow, "converted_to_paid": converted})
out = Path(__file__).parents[1] / "workspace" / "signup_experiment.csv"
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

def rate(sel):
    s = [r for r in rows if sel(r)]
    return sum(r["converted_to_paid"] for r in s) / len(s), len(s)

for flow in ("old", "new"):
    print(flow, "overall %.3f n=%d" % rate(lambda r: r["onboarding_flow"] == flow))
    for dev in ("mobile", "desktop"):
        print("  ", dev, "%.3f n=%d" % rate(lambda r: r["onboarding_flow"] == flow and r["device"] == dev))

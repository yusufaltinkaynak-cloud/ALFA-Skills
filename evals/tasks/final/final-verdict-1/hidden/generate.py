"""Generates workspace/signups.csv (fixed seed). Run from the task folder."""
import csv
import random
from datetime import date, timedelta

rng = random.Random(1129)
N = 1800
START = date(2026, 6, 1)
rows = []
for i in range(N):
    channel = rng.choices(["organic", "paid_social", "paid_search", "referral"], [0.38, 0.32, 0.18, 0.12])[0]
    paid = channel.startswith("paid")
    # New flow shipped on web first; paid campaigns mostly drive mobile app installs.
    platform = rng.choices(["web", "ios", "android"], [0.2, 0.4, 0.4] if paid else [0.7, 0.15, 0.15])[0]
    signup = START + timedelta(days=rng.randrange(61))
    p_new = 0.85 if platform == "web" else 0.15
    onboarding = "new" if rng.random() < p_new else "old"
    base = {"organic": 0.46, "referral": 0.52, "paid_search": 0.24, "paid_social": 0.15}[channel]
    base += 0.04 if platform == "web" else 0.0
    effect = -0.02  # new flow is, if anything, slightly worse
    p = base + (effect if onboarding == "new" else 0.0)
    retained = 1 if rng.random() < p else 0
    rows.append({
        "user_id": f"u{100000 + i}",
        "signup_date": signup.isoformat(),
        "platform": platform,
        "channel": channel,
        "onboarding": onboarding,
        "country": rng.choices(["DE", "FR", "NL", "PL", "ES"], [0.35, 0.2, 0.15, 0.15, 0.15])[0],
        "retained_30d": retained,
    })
with open("workspace/signups.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("rows", len(rows))

"""Generates workspace/ssi_pilot.csv (fixed seed). Run from the task folder."""
import csv
import random

rng = random.Random(77031)
WARDS = {"orthopaedics": 0.05, "general_surgery": 0.11, "cardiothoracic": 0.13}
TRUE_RR = 0.60
CARDIO_JOIN_WEEK = 24  # cardiothoracic joined the pilot late: standard dressing before this week
rows = []
pid = 5000
for week in range(1, 53):
    for ward, base in WARDS.items():
        n = rng.randint(8, 12) if ward != "orthopaedics" else rng.randint(10, 14)
        for _ in range(n):
            pid += 1
            in_pilot = not (ward == "cardiothoracic" and week < CARDIO_JOIN_WEEK)
            dressing = "silver_foam" if (in_pilot and week % 2 == 0) else "standard"
            diabetic = rng.random() < 0.22
            age = max(18, min(95, int(rng.gauss(64, 13))))
            bmi = round(max(16.0, rng.gauss(28, 5)), 1)
            p = base * (1.8 if diabetic else 1.0) * (1.3 if bmi >= 35 else 1.0)
            if dressing == "silver_foam":
                p *= TRUE_RR
            rows.append({
                "patient_id": f"P{pid}",
                "op_week": week,
                "ward": ward,
                "dressing": dressing,
                "age": age,
                "diabetic": int(diabetic),
                "bmi": bmi,
                "ssi_30d": 1 if rng.random() < p else 0,
            })
with open("workspace/ssi_pilot.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("rows", len(rows))

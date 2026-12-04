"""Descriptive repair-pilot report. One repetition does not justify inference."""
from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path


def report(records: list[dict]) -> str:
    seen = set()
    for r in records:
        key = (r["model"], r["task"], r["arm"], r["rep"])
        if key in seen:
            raise ValueError(f"duplicate observation: {key}")
        seen.add(key)
    out = ["# Repair pilot: recorded results", "",
           "Descriptive only: one repetition, six tasks, two per skill. No significance claims.", "",
           "| Requested model | Arm | Fully passing / scored | Mean check score | Mean tokens | Mean seconds | Skill read / runs | Excluded |",
           "|---|---|---|---|---|---|---|---|"]
    for model in sorted({r["model"] for r in records}):
        for arm in ("control", "skill"):
            rows = [r for r in records if r["model"] == model and r["arm"] == arm]
            scored = [r for r in rows if r.get("grade", {}).get("score") is not None]
            attempted = [r for r in rows if not r.get("grade", {}).get("excluded")]
            full = sum(bool(r["grade"].get("all_passed")) for r in scored)
            def avg(field):
                values = [r[field] for r in attempted if r.get(field) is not None]
                return f"{statistics.fmean(values):,.1f}" if values else "n/a"
            for r in attempted:
                # Missing usage at timeout is unknown, not free inference.
                r["total_tokens"] = (r["input_tokens"] + r["output_tokens"]
                                     if r.get("input_tokens") and r.get("output_tokens") is not None else None)
            score = f"{statistics.fmean(r['grade']['score'] for r in scored):.3f}" if scored else "n/a"
            loaded = sum(bool(r.get("skills_used")) for r in attempted)
            out.append(f"| {model} | {arm} | {full}/{len(scored)} | {score} | {avg('total_tokens')} | {avg('wall_s')} | {loaded}/{len(attempted)} | {len(rows)-len(scored)} |")
    out += ["", "Tokens include cached input as reported by the CLI. Missing usage is excluded from token means.",
            "Wall time includes CLI startup and concurrent host load. USD, if present in raw data, is an API-equivalent estimate, not a subscription charge.",
            "", "## Per-task checks", "", "| Model | Task | Control | Skill |", "|---|---|---|---|"]
    for model in sorted({r["model"] for r in records}):
        for task in sorted({r["task"] for r in records if r["model"] == model}):
            cells = []
            for arm in ("control", "skill"):
                rows = [r for r in records if (r["model"], r["task"], r["arm"]) == (model, task, arm)]
                if not rows:
                    cells.append("missing")
                    continue
                parts = []
                for r in rows:
                    g = r["grade"]
                    parts.append(f"{g['passed']}/{g['total']}" if "passed" in g else str(g.get("excluded", g.get("score"))))
                cells.append(", ".join(parts))
            out.append(f"| {model} | {task} | {' | '.join(cells)} |")
    out += ["", "## Execution audit", ""]
    for model in sorted({r["model"] for r in records}):
        rows = [r for r in records if r["model"] == model]
        names = sorted({m for r in rows for m in r.get("models_reported", [])})
        out.append(f"- {model}: reported models {names}; timeouts {sum(bool(r.get('timed_out')) for r in rows)}; permission denials {sum(len(r.get('permission_denials', [])) for r in rows)}.")
    for r in records:
        g = r["grade"]
        if g.get("excluded") or g.get("score") != 1 or r.get("is_error"):
            out.append(f"- {r['model']} / {r['task']} / {r['arm']}: "
                       f"{g.get('excluded') or g.get('failures') or g.get('errors') or g.get('grader_failure') or g.get('score')}")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--md", required=True)
    a = ap.parse_args()
    records = [json.loads(line) for p in a.files for line in Path(p).read_text(encoding="utf-8").splitlines() if line.strip()]
    Path(a.md).write_text(report(records), encoding="utf-8")
    print(a.md)


if __name__ == "__main__":
    main()

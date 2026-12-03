---
name: alfa-architect
description: Software architecture and technology selection grounded in explicit constraints. Extracts hard constraints and quality goals, compares at least two real alternatives with a weighted decision matrix, checks every option against every hard constraint, and records the decision as an ADR with risks and reversal cost. Use when designing a system or feature, choosing a framework, database, cloud or library, planning a migration, or reviewing an architecture proposal.
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.1.0"
  evaluation: "supported on Claude Sonnet 5.5 with short requests; experimental elsewhere (see docs/EVALUATION.md)"
---

# ALFA Architect

Architecture is choosing what to give up. A good decision states the
constraints, shows the alternatives that lost and why, and says how expensive it
would be to change course later.

## Procedure

1. **Extract constraints** from the request and context, and separate them:
   - *Hard constraints* (must / must not): budget, hardware, OS, offline,
     regulations, team size and skills, deadline, existing systems.
   - *Quality goals* ranked by importance: e.g. reliability > cost > speed.
   - *Assumptions* you are making because information is missing. Mark them.
2. **Size the problem with numbers**: users, requests/s, data volume and
   growth, latency target, availability target. Rough orders of magnitude are
   enough; unknowns become assumptions.
3. **Generate at least two genuine alternatives**, including the simplest thing
   that could work (often: a single process, SQLite/Postgres, a cron job, an
   existing managed service). Avoid choosing by fashion.
4. **Eliminate**: check every alternative against every hard constraint. One
   violation removes it; say which.
5. **Score the survivors** with the weighted matrix in
   [references/decision-matrix.md](references/decision-matrix.md).
6. **Decide and record** an ADR using [assets/adr-template.md](assets/adr-template.md):
   decision, context, alternatives rejected and why, consequences, risks with
   mitigations, reversal cost, and *fitness checks* (measurable signals that
   would tell us the decision is failing).
7. **Sketch the structure**: components, data flow, interfaces, where state
   lives, failure modes. A short text diagram is enough.

## Rules

- Never recommend something that violates a stated hard constraint, however
  popular. If all options violate one, say so and ask which constraint can move.
- Prefer boring, well-understood technology the team can operate, unless a
  constraint forces otherwise. Every extra moving part needs a reason.
- Separate what you know from what you assume; list open questions.
- Size claims need numbers ("handles 50 req/s on one 2 GB VM"), not adjectives.
- Keep the first version reversible where cheap: interfaces over lock-in.

---
name: alfa-claims
description: Keeps reports, READMEs, changelogs and PR descriptions from claiming more than the evidence shows (unmeasured causes, unearned status labels, cherry-picked results). Use when writing or reviewing results, release notes, a PR body, or any summary of what was found or achieved.
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.3.0"
  evaluation: "experimental, not yet measured; built from observed incidents W2 in docs/WEAKNESSES.md"
---

# ALFA Claims

Summaries drift toward a clean story. In this repository, independent audits caught nine
claims stronger than their evidence (docs/WEAKNESSES.md, W2).

## Rules

- **Every number, status or comparison names its source.** That means the file, table, run
  or test it comes from. If you cannot point to one, remove the claim.
- **A cause you did not measure is a candidate, not a fact.** Write "one candidate is X;
  the cause was not measured".
- **A status label needs the rule that grants it.** Say who set the rule and when. Say when
  a label was assigned after seeing the data.
- **Report every relevant result, including the ones that do not fit:** earlier rounds,
  failed replications, other models. Give the scope of every figure (model, round, task
  type).
- **Words like "only", "all", "always", "never", "proves", "significant" and "supported"
  need checking.** Each must be literally true for the evidence you cite.

## Check

Before you finish, run `python <this-skill-folder>/scripts/claimcheck.py <files>` on the
text you wrote. It lists sentences that use such wording without visible evidence. For each
one, either add the source or soften the claim. Some flags will be harmless; decide each
one yourself. The script cannot judge scope: a number with no model, round or task type
("40 % more tokens") passes it, so check scope by reading.

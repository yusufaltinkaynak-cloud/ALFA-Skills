---
name: alfa-migrator
description: Migrate a dependency, API, data schema or configuration between explicit versions while preserving behavior and data, with rollback. Use for version upgrades and compatibility transitions.
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.3.0"
  evaluation: "experimental; see docs/EVALUATION_REPAIR.md"
---

# ALFA Migrator

Move from a known source state to a known target state without losing the
information or behavior the user needs. A fresh installation is not a test of
an upgrade.

## Define the transition

- Inspect the current version, representative stored data, readers, writers,
  deployment order and target contract. For dependency/API changes, consult
  the applicable version's authoritative migration notes when needed.
- Identify invariants: record identities, relationships, values and precision,
  defaults, unknown fields, permissions and supported old callers. Define the
  precedence when old and new forms coexist; missing, null and false differ.
- Distinguish reversible transformations from lossy ones. Decide whether a
  transaction, staged copy, compatible intermediate state or backup is needed.
  Do not promise rollback after information has been discarded. Verify a
  recovery approach on a disposable copy before depending on it.

## Implement and verify

- Validate the source before destructive changes. Keep mutation within the
  intended transaction or staged replacement; a version marker must not say
  "complete" while the data conversion is incomplete.
- Make a completed migration safe to invoke again, or reject the repeat
  explicitly if that is the required contract. Handle interrupted work without
  duplicating records or reapplying conversions. Do not claim support for an
  unrecognized future version.
- Exercise old-state to new-state conversion with representative data, a second
  invocation, and a deliberate failure during conversion. Check values and
  relationships, not merely the presence of new columns or files.
- Verify both the target reader and any old reader that must remain supported.
  Test recovery when recovery is provided. A non-mutating preflight should not
  alter the original input, including nested objects.

Summarize the source and target versions, preserved invariants, checks run,
and the recovery limits. Preparing and testing a migration does not itself
authorize applying it to production data.

## Keep it proportionate

Keep the reading and the write-up in proportion to the task. Read only the files the
task needs and do not re-read a file that has not changed. Never skip the behavior and data checks and the rollback path.

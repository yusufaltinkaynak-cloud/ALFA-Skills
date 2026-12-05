---
name: alfa-integrator
description: Connect components and fix failures at their interfaces (payloads, units, identifiers, pagination, configuration, errors). Use when separately working modules must work together or an end-to-end flow breaks at a boundary.
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.2.0"
  evaluation: "experimental; see docs/EVALUATION_REPAIR.md"
---

# ALFA Integrator

Make the complete user flow work across its real interfaces. Passing component
tests does not prove that the components agree with each other.

## Establish the boundary contract

- Identify the producer, adapter, consumer and owner of persisted state. Read
  their actual types, fixtures, configuration and call sites before changing an
  interface. Distinguish a public contract from an incidental implementation.
- Follow one representative value through the entire flow. At each boundary,
  establish names and types, identity scope, units and precision, timezone,
  ordering, missing versus null, and the distinction between empty and failed.
  Inspect only the dimensions that can affect this task.
- Decide where normalization belongs. Prefer one explicit adapter to changing
  every producer or silently accepting incompatible shapes throughout the app.
  Keep already supported callers working unless a breaking change was requested.

## Connect and exercise

- Implement the smallest coherent integration. Preserve unknown fields when
  forwarding them is part of the contract. Do not invent defaults that turn bad
  upstream data into apparently valid output.
- For multi-step flows, check continuation, repeated records, partial failure
  and retries. Treat opaque identifiers and cursors as opaque; do not infer
  completion from an empty page if a continuation token is still present.
- Exercise the public entry point through the real components. Use local fakes
  only for external services; model their error responses and awkward valid
  payloads as well as their happy path. Avoid mocks that already perform the
  conversion the adapter is supposed to do.
- Check that integration failures propagate according to the contract and that
  unsuccessful work cannot be mistaken for a complete result. Verify a current
  consumer as well as the newly connected one.

Report which boundaries changed, the end-to-end checks run, and any external
connection that remains unverified. Additional rollout or live-system changes
require their own task authorization; local integration does not imply them.

## Keep it proportionate

Keep the reading and the write-up in proportion to the task. Read only the files the
task needs and do not re-read a file that has not changed. Never skip checking the boundary contract on both sides.

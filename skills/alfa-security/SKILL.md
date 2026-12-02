---
name: alfa-security
description: Use this skill whenever you are asked for a security review, vulnerability check, pentest-style code review, threat model, or whether code is safe to expose to users or the internet - and whenever reviewed code handles logins, sessions, user input, files, shell commands, SQL, secrets or access control. Provides a threat model, a sink scanner, source-to-sink tracing, an object-level authorisation sweep (IDOR) and a CWE checklist so that missing-authorisation and logic flaws are not overlooked.
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.1.0"
  evaluation: "experimental (see docs/EVALUATION.md)"
---

# ALFA Security

Find vulnerabilities an attacker could actually use, prove the path, and give a
fix. This skill is for defending code you are authorised to review.

## Procedure

1. **Threat model (5 minutes, not a document).** Fill the short form in
   [assets/threat-model.md](assets/threat-model.md): assets worth stealing or
   breaking, who the attackers are, entry points (HTTP handlers, CLI args,
   files, env, queues, webhooks), trust boundaries.
2. **Find sinks quickly.** Run
   [scripts/scan_sinks.py](scripts/scan_sinks.py) on the code to list
   dangerous calls (SQL strings, shell, eval, deserialisation, file paths,
   templates, redirects, crypto, secrets). The scan is a map, not a verdict:
   every hit must be traced, and many real bugs (missing authorisation, logic
   flaws) are not visible to pattern matching at all.
3. **Trace source -> sink.** For each entry point follow untrusted data to each
   sink. A vulnerability needs: attacker-controlled input, reaching a sink,
   without adequate validation/encoding. Write the path down.
4. **Authorisation sweep.** For every action that reads or changes data, ask:
   who is allowed? Is it checked on the server, on this code path, against the
   object's owner (not just "logged in")? Missing object-level checks (IDOR) are
   the most common serious flaw and no scanner finds them.
5. **Secrets and config.** Hard-coded keys, tokens, passwords, debug modes,
   permissive CORS, verbose errors, weak hashing, predictable tokens.
6. **Report** each issue: location, CWE, attack scenario (concrete request or
   input), impact, likelihood, fix. Use the checklist in
   [references/checklist.md](references/checklist.md) to make sure no class was
   skipped.

## Rules

- Exploitability over theory: show the input that triggers it. If you cannot
  show a path, label the item "hardening" rather than "vulnerability".
- Rate severity by impact x reachability; an admin-only, local-only issue is not
  critical.
- Never exfiltrate, print or commit real secrets you find; reference the file
  and line and say "rotate".
- Do not run exploits against systems you are not explicitly authorised to test.
  Static review and local tests are the default.
- Fixes must address the root cause (parameterised queries, allow-lists,
  ownership checks), not add a blocklist.
- If the user asks for a specific output format, use it.

## Bundled scripts

Scripts live in this skill's own `scripts/` folder (next to this file). Run them with `python <this-skill-folder>/scripts/<name>.py ...` from the project directory; they need only the Python standard library.

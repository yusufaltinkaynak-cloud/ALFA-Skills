# Prior art and positioning

Surveyed 2026-12-01 (GitHub topic listings `agent-skills`, `claude-skills`;
Anthropic's `anthropics/skills`; the agentskills.io specification; OpenAI Codex
skills documentation). Star counts are as shown on the listings that day.

| Project | What it is | Measured with/without-skill evals published? |
|---------|-----------|------------------------------------------------|
| anthropics/skills | Anthropic's example and document skills, Apache-2.0 for many skills | Not on the README |
| addyosmani/agent-skills | Engineering skills for coding agents | Not seen on listing |
| garrytan/gstack | Review, QA and safety tooling for agents | Not seen on listing |
| wshobson/agents | Large multi-tool collection; description mentions "evals" | Not verified |
| K-Dense-AI/scientific-agent-skills | 177 science/research skills described as "validated" | Not quantified on listing |
| alirezarezvani/claude-skills | 400+ skills across many domains | Not seen on listing |
| VoltAgent/awesome-agent-skills, ComposioHQ/awesome-claude-skills | Curated lists | n/a |

## What we do and do not claim

- Role-based engineering skills (auditor, security, tester, architect…) are
  **not new**; several large collections cover similar ground.
- Our contribution is narrower: a small set of skills, each shipped with a
  **controlled, reproducible evaluation** (same model, tools, context and budget
  with and without the skill; held-out final tasks; blind, mostly automatic
  grading; raw results published), run on more than one agent (Claude Code and
  Codex).
- We did not open every repository above; some may publish evaluations we did
  not see. If you know of one, please open an issue and we will cite it.

## Licensing

No third-party code or text is copied into this repository. The skill format
follows the open Agent Skills specification (agentskills.io).

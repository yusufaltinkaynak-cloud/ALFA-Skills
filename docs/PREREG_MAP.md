# Pre-registration: does alfa-map save work in later sessions?

Written 2026-12-04, before the evaluation tasks or the multi-session harness exist and
before any run. The skill text is in `skills/alfa-map/`. If anything below must change
before the first run, the change goes in a dated "Amendments" section at the end with
its reason. Nothing is changed after the first run.

## Why, and what prior work says

The CEO's question: instead of re-scanning a project in every task, can the agent keep
a map and reuse it, so it spends fewer tokens and less time?

Prior work points the other way for generic context files. Gloaguen et al. 2026
(arXiv:2602.11988) tested AGENTS.md/CLAUDE.md files on SWE-bench Lite (300 tasks) and
a new benchmark of 138 tasks, using Claude Code (Sonnet 4.5), Codex (GPT-5.2 and
GPT-5.1 mini) and Qwen Code, among others. LLM-generated files did not raise success
(−0.5 % and −2 %, not significant) and raised cost by over 20 %, with more steps.
Files written by developers did slightly better, though the difference was not
significant against no file. Repository overviews did
not shorten the way to the relevant files. Persistent code-graph tools for agents also exist
(Aider's repo map; MCP servers such as code-review-graph or codebase-memory-mcp,
which re-index changed files by hash). We did not find an independent controlled
measurement of their savings.

alfa-map differs in three ways that we can test:
1. **No overview.** The map holds only non-obvious facts learned while working.
2. **Selective reading** (`show --for`, `--grep`) instead of a file loaded every turn.
3. **Staleness detection by content hash.** Each note is updated one at a time.

We make no novelty claim. The question is only whether this combination saves
work in our setting.

## Design

* **Tasks:** 2 synthetic Python projects of realistic size (≥ 50 files, ≥ 3,000 lines).
  Each contains facts that cost effort to discover and are not stated in its README:
  a misleading module name that owns a behaviour, a test command that needs a
  specific flag or environment variable, a generated file that must not be edited,
  and a coupling between two files. Each project gets a **sequence of 3 tasks** (bug
  fix or small feature) that each need some of these facts. Hidden tests grade each task.
* **Sessions:** each task is a fresh agent session (no chat history) on the workspace
  as the previous session left it. Between session 2 and 3 the harness makes one
  scripted code change that turns one previously useful fact false (the **staleness
  probe**). Session 3 needs the new fact.
* **Arms** (same model, tools, time limit and prompts; the prompts never mention maps or notes):
  * **control:** no skills, no context file.
  * **notes:** a `CLAUDE.md` that asks the agent to keep short notes in it for later
    sessions. It gets the same guidance as the skill on *what* is worth noting (non-obvious
    facts learned while working, no overview, one fact per note; copied from SKILL.md
    steps 6–7). It has no hashes, no staleness check and no selective reading. This
    isolates the skill's mechanism from its advice.
  * **map:** alfa-map installed. The optional hook is not installed, so the skill
    text alone is tested.
* **Agents:** Claude Code. `claude-sonnet-5-5` (primary) with 5 repetitions per project and
  arm, which is 2 × 3 × 5 sequences or 90 sessions. `claude-haiku-5-5` (secondary)
  with 3 repetitions. Time limit 1800 s per session. Codex is optional, only with
  approved credits.
* **Isolation and provenance:** as in earlier rounds (uuid workspaces, skills only in
  the skill arm, `repo_commit`, `skills_sha256`). Task files are committed before any run.

## Metrics

* **Work:** input + output tokens and wall time of sessions 2 and 3, summed per
  sequence. All tokens count, including those spent reading or maintaining the map.
* **Total work:** the same over sessions 1–3, so the cost of building the map counts too.
* **Activation:** per session, whether the skill was loaded and whether `map.py` was
  called (map arm), and whether `CLAUDE.md` was edited (notes arm). The analysis is
  intention-to-treat: sessions where the skill was not used stay in the map arm.
* **Quality:** hidden tests passed per session (0/1).
* **Staleness probe:** in session 3, whether the agent acted on the falsified fact.
  This is graded programmatically: the hidden test for the probe fails if the old
  fact was used.
* **Descriptive:** session-1 overhead (tokens and time spent creating notes), number of
  file reads before the first edit, map size, number of stale notes left at the end.

## Hypotheses

Effect = mean over projects of (mean map − mean comparison arm). Token and time effects
are on the log scale. Two-sided permutation test within project (4000 draws), bootstrap CI,
Holm over H1, H1b and H2.

* **H1 (primary):** Sonnet, map vs control: tokens in sessions 2–3 are **lower**, i.e.
  the effect on log(tokens) is < 0 at α = 0.05.
* **H1b:** Sonnet, map vs control: total tokens over sessions 1–3 are lower (log scale).
* **H2:** Sonnet, map vs notes: tokens in sessions 2–3 are lower (log scale; α = 0.05, Holm).
* **H3 (non-inferiority, quality):** Sonnet, map vs control: the session pass rate is not
  lower by more than 0.10. One-sided bootstrap: the lower 95 % bound of the difference
  must be > −0.10.
* **Secondary:** wall time; staleness-probe error rate per arm; Haiku for H1–H3;
  session-1 overhead; activation rates.

## What would change the conclusions

* H1 and H3 hold, and total tokens over sessions 1–3 are not higher (H1b point estimate
  ≤ 0) → alfa-map is reported as "saves tokens in later sessions on Sonnet, at equal
  quality". Its status becomes *supported for that setting*. If H1 holds but sessions 1–3
  in total cost more, it is reported as "pays off only after more than three sessions"
  and stays experimental. If H2 fails, the
  report also says that plain notes in `CLAUDE.md` did about as well.
* H1 fails or tokens go up (as in Gloaguen et al.) → reported as such. The skill stays
  experimental, and we look at where the tokens went before changing anything.
* Map arm more often misled by the stale fact than control → reported as a harm, even
  if tokens fell.
* All outcomes are published.

## Limitations and threats to validity

* **The tasks suit the skill.** The projects are seeded with exactly the kinds of fact
  the skill tells the agent to keep. Real repositories may hold fewer such facts, and
  then a map saves less. A positive result shows that the mechanism can work, not that
  it typically does.
* **Activation differs by arm.** `CLAUDE.md` loads automatically, while the skill must
  trigger from its description. A null result with low activation means "did not
  trigger", not "does not work". Activation is reported for that reason.
* **Power.** Each comparison rests on 2 projects × 5 sequences per arm. The design can
  detect only large effects, roughly 25–30 % fewer tokens given the run-to-run spread
  seen in rounds 2–3. Smaller savings may be missed, and a non-significant result is
  not evidence of no effect. H3 can pass only if nearly all sessions pass in both arms.
  This round is the first confirmatory test, not the last word.
* **Synthetic projects.** Two projects cannot represent all codebases.

## Work needed before the first run

1. Multi-session support in `evals/harness/run.py`: a sequence of tasks on one
   workspace, plus the scripted change between sessions.
2. The two projects, 6 tasks, hidden tests, and staleness probes, with a check that a
   reference solution passes every hidden test.
3. Activation logging (skill loaded, `map.py` called, `CLAUDE.md` edited).
4. A pilot of 1 sequence per arm on a third, throw-away project to check the harness.
   It is excluded from results.

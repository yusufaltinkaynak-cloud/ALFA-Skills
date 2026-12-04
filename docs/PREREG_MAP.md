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
  trigger from its description. After amendment 8 the skill also writes a one-line
  pointer into `CLAUDE.md`, which narrows this difference from session 2 onward but not in
  session 1. A null result with low activation means "did not trigger", not "does not
  work". Skill-tool loads, `map.py` use and `CLAUDE.md` edits are reported separately.
* **Trigger tuned on this evaluation.** The broader description ("any task that reads
  or changes code") makes the shipped skill load on every coding task. Its token cost
  on tasks where a map has no value is not measured here.
* **What H2 compares.** H2 compares a hashed, selectively read map, reached through a
  one-line `CLAUDE.md` pointer, with notes written directly in `CLAUDE.md`. The notes arm
  copies only the skill's "what to note" advice (steps 6–7), not the steps on verifying
  notes or the "code wins, fix the note" rule. So H2 and the probe compare that advice
  together with the mechanism.
* **Parallel sequences.** Sequences that run at the same time are sibling directories
  under the run root. Finished workspaces are deleted, but a running one could in
  principle be found by an agent that browses outside its workspace.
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

## Amendments (2026-12-04: 1–7 before any run; 8–9 after the pilot, before the main run)

1. **Projects.** `ledger` and `fleet` come from one generator (`evals/map/gen_project.py`)
   with different domain vocabulary: 89 files and about 3,450 lines each. Both contain the
   same four facts in different clothing:
   * the real owner of the computation is `<pkg>/legacy/<module>.py`, while the
     obvious-looking `<pkg>/<module>.py` is unused by documents;
   * tests need an environment variable that the README does not mention;
   * `<pkg>/_generated/codes.py` is regenerated from `data/codes.csv`;
   * a new registry entry needs a module and a JSON file that are checked at import.

   The pilot project `pilot` (package `clinic`) is smaller.

   This is an added limitation: the two projects are structurally alike, so they test one
   design twice rather than two different codebases.
2. **Tasks** (`evals/map/tasks.py`; prompts are 10–20 words and never mention notes or maps):
   * **Session 1:** fix a rounding bug in the real owner.
   * **Session 2:** add a registry entry. This needs the coupling and the generated file.
   * **Probe:** a scripted "teammate" refactor moves the computation to
     `<pkg>/engine/core.py`, which carries a new bug. The legacy module stays but is unused.
   * **Session 3:** fix that new bug.

   `tests/test_map_eval.py` checks four things:
   * every hidden test fails before the reference fix and passes after it;
   * editing only the generated file fails session 2;
   * patching the legacy module (acting on the outdated fact) fails session 3;
   * the project's own tests fail without the environment variable.
3. **Grading.** Each session's hidden test runs right after the session, on a copy of
   the workspace, after the generated file has been rebuilt from `data/codes.csv`. The
   probe outcome is session-3 failure, reported together with whether the agent edited
   the legacy module in session 3.
4. **After a failure.** A sequence continues after a failed session on the workspace as
   it was left. Sessions are graded separately, but a broken earlier edit can make a
   later session fail.
5. **Reads before the first edit** count only Read, Grep and Glob tool calls, not shell
   commands such as `cat`.
6. **Runner.** `evals/map/run_seq.py` runs up to 3 sequences in parallel, in a randomised
   order (seed 29). Records go to `results/raw/map/`. The analysis is
   `evals/map/analyze_map.py`.
7. **Pilot.** One sequence per arm on `pilot` with Sonnet, to check the harness. It is
   excluded from the results; its raw records are kept in `results/raw/map-pilot/`. If the
   pilot shows a harness defect, the fix is recorded here before the main run.
8. **Change to the treatment after seeing the pilot (2026-12-04, before the main run).**
   This changes the skill being tested, not the harness. In the pilot the skill
   was never loaded (0/3 sessions). Its description only covered "working repeatedly"
   and explicit requests, and an agent given an ordinary bug report cannot know that.
   The `notes` arm's `CLAUDE.md` loads automatically, so it edited notes in 2 of 3
   sessions. Changes to `skills/alfa-map/SKILL.md`:
   1. The description now triggers at the start of any task that reads or changes
      code in a repository, or when `.alfa/map.md` exists.
   2. When the first note is added, the skill writes a one-line pointer to the map into
      `CLAUDE.md` (or `AGENTS.md`), so later sessions find the map even if the skill does
      not trigger.

   The trigger text was tuned until the skill fired on this evaluation, and the change
   was checked on a single sequence. The map arm was re-piloted on `pilot` with this
   text (1 sequence, also excluded). Everything else is unchanged. The pilot also showed sessions of 20–30 s on the small
   pilot project; the main projects are about 4× larger.
   Re-pilot result (`results/raw/map-pilot/20261204-163404-b801.jsonl`): the skill loaded
   in 3/3 sessions and `map.py` was called in 3/3. The map ended with 3 notes (the owner,
   the test variable, the coupling), and the pointer line was written to `CLAUDE.md`.
9. **Fixes from the independent audit of the harness (before the main run):**
   * **Staleness probe.** If an earlier session rewired the document class so that the
     new engine would not be used, `apply_probe` points the computation method at the
     engine. Each session-3 record stores `probe_live`, and sequences where it is not
     true are left out of the probe metric and counted per arm. `doc_uses_engine` records
     whether the agent reverted the teammate's refactor; reverting also acts on the
     outdated fact and is reported next to "legacy edited".
   * **Timeouts and errors.**
     * Timed-out sessions count as results. Their tokens are summed from the stream
       events when the CLI gives no final usage.
     * A session that raises an infrastructure error is recorded with `error` and the
       sequence continues. Sequences with any errored session are excluded from H1–H3
       and counted per arm.
   * **Isolation.** Each sequence has its own parent directory, and its workspace is
     deleted after the last grade. The final map and `CLAUDE.md` are kept in the record.
   * **Grading.** The generated file is rebuilt by a pristine generator kept in
     `tasks.py`, not by the agent's copy. Session 1 expects half-up rounding, as the
     surrounding code uses.
   * **Metrics.**
     * `reads_before_edit` also treats shell commands that write files as edits.
     * `map_calls` counts only shell commands that run `map.py`.
   * **Analysis.**
     * Records from different skill or eval versions are not pooled.
     * Holm is applied only to the primary model.
     * The H3 decision is printed.
   * **Provenance.** Records also store `claude --version`, the Python version and a
     fingerprint of the harness files.

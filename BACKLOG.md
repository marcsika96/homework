# Backlog

Things that are known and not done, each with the reason. When one is done, move the result to `notes.md` and delete the entry here.

## From 6.3 (dev runs of prompt version 2, finished 2026-11-25)

**Why not done (all entries of this section):** the midterm is on Monday (2026-11-30); I continue that afternoon, in the order of the entries.

State: both systems have all 26 dev units under prompt version 2, no unit failed (agent units of I3 `database/classes.py` to `usecases/add_class.py` ran on 2026-11-25). The runs are stored and committed in `data/runs-colab-qwen3.5-9b-think-false-verify-low-p2/` (housekeeping done on 2026-12-01, see the update of that day in `notes.md`).

First numbers (counted only, no finding checked yet):

| | version 1 | version 2 | version 3 |
|---|---|---|---|
| Baseline findings | 35 | 44 | 13 (12 false) |
| Baseline latency median / p95 | 14.6 / 40.7 s | 12.0 / 90.2 s | 9.0 / 17.6 s |
| Agent kept / dropped by the self-check | 11 / 12 | 11 / 14 | 7 (6 false) / 10 |
| Agent latency median / p95 | 89.5 / 397.6 s | 95.7 / 398.5 s | 160.8 / 422.4 s |

The unit-by-unit agent comparison is done for version 3 (2026-12-02, section "Agent dev run, prompt version 3" in `notes.md`), which replaces the planned comparison of version 2 with version 1. The wasted calls on `app/studio/models.py` are down to one unit.

### Decide the prompts of 6.3 and freeze them

- **What:** after the agent comparison above: keep version 2, go back to version 1, or a version 3 that keeps the self-check rules of version 2 and drops the reviewer's "concrete case" rule. Decide whether experiment 3 (look up the callers before reporting a missing check) is needed: it depends on whether group D findings still appear. Then freeze
- **Baseline result (2026-12-01, section "Baseline dev run, prompt version 2" in `notes.md`):** the rise 35 → 44 is entirely group A (4 → 13), the model reasoning inside `explanation` and concluding "no defect" while the item stays. D fell 9 → 5 but did not vanish; C rose 4 → 7. A further option there: let the model write the concrete case before it commits to `severity` (a schema change of both systems). the prompts, add the judge examples
- **Update 2026-12-01:** prompt version 3 (section "Prompt version 3" in `notes.md`) takes that option and rewrites all prompts; it needs its dev runs (baseline about 8 minutes, agent about 1 hour on the T4, folder `-p3`) before the decision. The agent comparison of version 2 above is still useful as the reference for version 3. (see "The judge prompt has no examples" below), run the judge (notebook section 10) on the frozen dev runs, and only after that the test set.
- **Version 3 results (2026-12-02):** both systems have the fewest false findings of the three versions (baseline 12, agent 6 kept); the self-check's drop reasons are right in 9 of 10. What the agent still keeps is C and D, which its prompt already asks about, and the same claim is kept at one line and dropped at another: the limit of the model, not of the wording. **Claude's recommendation: freeze version 3 as it is**, because another prompt version costs a whole T4 session (about 1.5 hours for the agent) and dev cannot show a gain in precision (no valid defect) or a loss in recall.
- **Decided 2026-12-02: version 3 is frozen** (Decisions in `notes.md`; `tests/test_prompt_freeze.py` fails on any change of the frozen texts). Left of this entry: the judge examples (below), the judge (notebook section 10) on the frozen dev runs `-p3`, then the test units.

### Explanations cut off before a quote character

- **What:** 5 of 44 baseline explanations of version 2 (2 of 35 in version 1) stop in the middle of a sentence, each right before a quote character in code (`F(`, `response[`, `request.POST.get(`, `subscription[`). The `fix` fields of the same findings keep their quotes. One of them is the `DurationField` finding, so the judge would see only half a sentence.
- **Why not done:** found while sorting the findings on 2026-12-01; the cause is not known. The stored records have only the parsed `Finding`, not the raw answer, so it needs a rerun of one affected unit with the raw Ollama output (I1 `sign_in.py` is the fastest, 7 s on the T4).
- **If it is done later:** before the freeze, because a cut-off explanation changes what the judge rates.
- **Likely cause (2026-12-01, not confirmed):** an unescaped `"` inside a JSON string, which the decoding grammar accepts as the end of the string. Prompt version 3 tells the model to write code with single quotes and never a double quote in a text field. If the version 3 runs still have cut-off explanations, the rerun with the raw output above is still needed. **Version 3 baseline (2026-12-02):** 1 cut-off text field of 26 candidates (the `check` of the rejected I1 `access.py` candidate, after `)[`), against 5 of 44 in version 2; that text also has double quotes in it. Rarer, not gone; the raw-output rerun is still the way to find the cause.
- **Version 3 agent (2026-12-02): cause as good as confirmed without the rerun.** The one cut-off is a self-check reason of the same spot (I1 `access.py` 49), and it stops after `` `[ ``; the source line is `redirect_to_login(...)["Location"]`, so both version 3 cut-offs stop at the same `"`. The version 2 cut-offs also stop right before a double quote in the code (`F("starts_at")`, `response["HX-Redirect"]`, `subscription["keys"]`). No kept finding of version 3 is cut off, so it does not change what the judge sees on dev. Candidate failure case for `EVALUATION.md`.

### The reason of the dropped `DurationField` verdict of `bench_local.py`

- **What:** point 4 of the plan of 2026-11-25: the reason the self-check gave in the `bench_local.py` run of 2026-11-24.
- **Why not done:** `bench_local-<tag>.jsonl` is not in the Drive export; it may not have been copied to Drive.

## From Exercise 6.2 (the judge)

### The judge prompt has no examples

- **What:** the plan asks for one short example per label (`valid`, `minor`, `invalid`) in the judge prompt, taken from the dev units. `JUDGE_SYSTEM_PROMPT` defines the three labels but has no examples.
- **Why not done:** the examples have to be real findings of the dev units whose label I have checked myself. Invented examples would not be "taken from the dev units", and a wrong example would teach the judge the wrong thing.
- **State (2026-11-24):**
  - `minor`: there is a hand-checked example, the `DurationField` finding of dev unit 20 (I3 `database/classes.py`, lines 52-54). The declared type is wrong, but on PostgreSQL the code behaves correctly; the project's test passes (decision of 2026-11-24 in `notes.md`).
  - `invalid`: there are candidates in the failure groups A to E of the dev runs (sections "Baseline dev run" and "Agent dev run" in `notes.md`). Claude checked them; I still have to check the chosen one myself.
  - `valid`: the dev set has no known valid defect, so there is no example yet. The commits before I1 are design steps without code, so they are no source either (decision of 2026-11-24 in `notes.md`).
- **If it is done later:** in 6.3, after the prompt freeze of 2026-12-02 and before the judge runs: pick one finding per label, check each by hand, add them to `JUDGE_SYSTEM_PROMPT` and bump `JUDGE_PROMPT_VERSION`. Without a `valid` example the prompt either gets only two examples, or waits until a valid defect is found.

### The judge has never run against a real model

- **What:** `judge_runs` and the prompt are tested with the scripted model only. Whether `gemini-3.5-flash` follows the label definitions, and how long and expensive one judgement is, is not known. The judge sees the whole file plus the diff plus `AGENTS.md`, roughly 6,000 to 10,000 input tokens per finding (my estimate from the baseline's token counts).
- **Why not done:** there are no stored dev runs to judge yet, and the Gemini quota of 2026-11-16 is used up.
- **If it is done later:** after the first dev runs, `reviewgraph eval --judge --limit 3`. One request per finding.

### Verdicts of removed findings stay in the file

- **What:** when a unit is reviewed again with a new prompt, its findings get new ids. The verdicts of the old findings stay in `data/verdicts.jsonl`.
- **Why not done:** the file is append-only on purpose, so nothing is ever lost, and the later stages look up verdicts by the ids of the current findings, so old lines are ignored. Cleaning up would need a rewrite of the file.

## From Exercise 6.1 (resumable runner)

### The judge does not stop when the model is overloaded

- **What:** `reviewgraph eval` stops when the model is overloaded (503 or 504 after the retries), without storing that unit. `eval --judge` (`judge_runs`) stops only for the daily quota; an overloaded judge model would record one failure per finding and use up the quota.
- **Why not done:** the judge has not run against Gemini yet, and the runner was the urgent case.
- **If it is done later:** the same check (`hit_overload` in `runner.py`) in `judge_runs`.

### The checkpoint has not been run with a real model

- **What:** the plan's checkpoint is: both systems on three dev units, stop the second run with Ctrl+C, start again, finished units are skipped. This is shown by the offline tests only (`tests/test_runner.py`, with the scripted model).
- **Why not done:** three dev units with both systems are about 3 + 30 Gemini requests against 20 per day (used up on 2026-11-16), or more than an hour with a local model.
- **If it is done later:** `reviewgraph eval --limit 3 --system baseline` costs 3 requests and already shows the skipping on a second start. The agent part needs a day with quota or the Colab plan.

### A changed model or prompt version replaces the stored run

- **What:** `run_units` runs a unit again when its stored record has another model or `PROMPT_VERSION`, and overwrites the file. The runs of the earlier prompt version are then only in the Git history.
- **Why not done differently:** one folder per prompt version would keep them, but every later stage (judge, metrics, `--cached`) would have to know which folder is the current one. For the tuning log of 6.3 it is enough to commit `data/runs/` before each prompt change.
- **Risk to remember:** a forgotten `LLM_PROVIDER=ollama` in the terminal would rerun and replace Gemini runs. Check the model name in the first progress lines.

## From Exercise 5.4 (local path)

### The agent has not run with the default local model

- **What:** `OLLAMA_MODEL` defaults to `qwen2.5-coder:7b`, the example of the specification. Only its baseline has run (559 s on dev unit 20). The agent has run with `phi4-mini` and `qwen3.5:4b` only.
- **Why not done:** one agent review with this model is an estimated 20 to 30 minutes of full CPU load on the laptop, and long local runs are started by me, overnight.
- **If it is done later:** `LLM_PROVIDER=ollama`, then `python scripts/try_agent.py 20 2`. If it is no better than `phi4-mini` and slower, make `phi4-mini:3.8b-q4_K_M` the default in `config.py` and `.env.example` and update the example in the specification.

### A whole commit has not been reviewed with Gemini

- **What:** the checkpoint of Exercise 5.2 (`reviewgraph review` on the I2 commit with `--verbose`) has run with `phi4-mini` only (result in `notes.md`, "5.2 checkpoint with a local model"). That run shows the command and the reports, but not tool use or finding quality, because the local model made no tool calls.
- **Why not done:** the Gemini agent needs about 130 requests for the 13 files, against 20 per day.
- **If it is done later:** when there is a source of requests for the evaluation (Colab or another one), the same command without the `$env:` lines.

### A cut-off answer of a local model is not counted

- **What:** when a local model reaches `OLLAMA_NUM_PREDICT`, Ollama stops the answer and marks it with `done_reason: "length"`. Since 2026-11-23 a structured answer that is cut off while thinking is asked again without thinking, and a failed one says `stop reason length` in its error. A cut-off **look-up** turn is still not recorded: it has no tool calls, so the look-up just ends, and the report says "Reviewed, no findings" like for any other file. In the 5.2 checkpoint three `lookup` answers were cut off; on 2026-11-23 the last look-up turn of dev unit 20 was.
- **Why not done:** the run stats (LLM calls, tokens) show it indirectly, and the evaluated configuration on Colab now uses a thinking level, which should make it rare.
- **If it is done later:** count the answers with `done_reason == "length"` in `UsageCallback` (`llm.py`) as a new field of `RunStats`, and show the number in the report and in `eval --cached`.

## From Exercise 5.3 (error cases)

### An unexpected error still ends with a traceback

- **What:** `main` in `cli.py` catches `GitError`, `ConfigError` and `OllamaError` only. Any other exception that escapes (a bug in the code) prints a Python traceback instead of one line.
- **Why not done:** on purpose. These three are the mistakes a user can make and fix. Anything else is a bug, and the traceback is what is needed to find it. A catch-all `except Exception` would hide the place where it happened.
- **If it is done later:** catch everything in `main`, print one line, and show the traceback only with `--verbose`.

### A real Gemini failure has not been run through the command line

- **What:** the rows "API error or rate limit" and "structured output invalid twice" are tested with the scripted model only. The same is true for a wrong API key. What a real Gemini error looks like in the `FAILED:` line and in the report has not been seen.
- **Why not done:** the free tier allows 20 requests per day and they were used up on 2026-11-16. Every failed request counts against the quota as well, so a run that fails on purpose costs requests that the open checkpoints need.
- **If it is done later:** one run of `reviewgraph review` on a commit with a single small file and a broken `GEMINI_API_KEY` costs one request per file. It can be combined with the open 4.4 checkpoint, which also asks for a run with a broken key.

### Ctrl+C loses the files reviewed so far (`review` command only)

- **Update after 6.1:** `reviewgraph eval` does not have this problem, it stores every unit when it finishes. The entry below is still true for `reviewgraph review`.

- **What:** the reports are written once, after the last file. If a run is stopped with Ctrl+C (or the laptop goes to sleep and the run is killed), the results of the files that were already reviewed are not written anywhere.
- **Why not done:** it is not in the error table of Exercise 5.3, and the proper answer is already planned: the resumable runner of Exercise 6.1 writes one file per unit and skips the units that exist. Solving it a second time in the command line would be duplicate code.
- **Why it still matters:** a review with a local model takes hours, so a stopped run is expensive. Until then: let a run finish, or use `--verbose` with the output sent to a log file, where at least the progress lines survive.
- **If it is done later:** catch `KeyboardInterrupt` in `run_review`, write the reports for the results so far, and exit with 3.

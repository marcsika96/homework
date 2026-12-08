# AI usage

I built ReviewGraph with a lot of AI help. This file covers four things:
- each AI tool, what I used it for and how I checked the result;
- who wrote which part of the code;
- the models the system itself runs on;
- the dated log of every session.

I kept the log in `notes.md` from the first day and moved it here on 2026-12-07.

## Before the project started

- **AI coding agents wrote the reviewed application.** The dance-studio web app (`marcsika96/dance-studio-webapp`) is my project for another course, and AI coding agents wrote almost all of it. Here it is only the data under review, cloned by `scripts/get_target.py`.
- **The implementation guide is AI-generated.** Claude Code wrote `implementation-plan.html`, the exercise-by-exercise guide I followed (Parts 0 to 7), from my specification on 2026-11-11.

## Tools

### Claude Code (Anthropic's coding agent)

What I used it for:
- most of the code, the tests, the scripts and the Colab notebook, written exercise by exercise at my request (next section);
- reviewing and explaining the part of the agent I wrote myself;
- the prompts of the reviewer, the self-check and the judge (by version in the next section);
- during the prompt tuning, checking the stored findings against the reviewed code and sorting them into failure groups;
- the eight seeded defects;
- drafts of `DATA.md`, `EVALUATION.md`, `README.md`, this file, and many sections of `notes.md`.

How I checked the result:
- **Code:** the offline tests (353 at the end) cover the code. Each exercise of the guide has a checkpoint; the ones not yet run with a real model are listed in `BACKLOG.md`. Everything the evaluation uses ran with the real model on Colab.
- **Prompts:** I reviewed version 2 and approved it unchanged. Version 3 was compared with versions 1 and 2 on the dev runs before I decided to freeze it.
- **Analyses:** the decisions and labels are mine (see "My decisions"). Where a claim decided a label, I checked it myself. For example, I ran the target's test for the `DurationField` finding.
- **Seeded defects:** each one names the published source of its bug pattern (`data/seeded/defects.json`). I labelled the findings at them myself.
- **Documents:** I read the drafts against the stored data and the notes.

The log does not record which Claude model each session ran on, except for the Sonnet subagent below.

### Claude Sonnet 5.5, as a Claude Code subagent at medium effort

What I used it for: a second LLM rater of the 31 judged test findings. It saw none of the other labels (mine, Gemini's drafts, the judge's verdicts), and it had read access to the target at each reviewed commit.

How I checked the result: it is not used as ground truth. It is reported next to my labels as an LLM rater. It agrees with me on 27 of 31 findings, and on every question of `valid` (`EVALUATION.md`).

### Gemini 4 Hydrogen (Gemini app, high setting)

What I used it for: drafting a label with a reason for each of the 31 judged test findings, from a reading copy of the findings and their diffs. The prompt is in `notes.md`, decision "How the hand check of 6.4 was done".

How I checked the result: I checked each draft label against the code and kept all 31. Agreeing with a draft is easier than disagreeing (anchoring). `EVALUATION.md` lists this as a threat to validity, and Sonnet, which saw no draft, is the check on it.

## Who wrote the code

| Part | Written by |
|---|---|
| `src/reviewgraph/graph.py` above the line `# --- Exercise 4.4: one entry function`: `ReviewState`, `build_graph` with the six nodes, the routing functions, the wiring and the retry policy | **Me**, reviewed by Claude Code, except the lines listed below |
| `graph.py` below that line: `recursion_limit`, `review_agent`, `_review_with_graph`, `checks_in_draft_order` | Claude Code, at my request |
| The rest of `src/`, and all of `tests/`, `scripts/` and `notebooks/` | Claude Code, at my request, exercise by exercise as in the guide |
| The prompts in `prompts.py` | Claude Code; by version below the table |
| The three judge examples in `prompts.py` | Labels by me, reasons drafted by Claude Code and accepted |
| Seeded defects (`data/seeded/`) | Chosen and written by Claude Code. The idea of seeded defects is mine. |
| Hand labels (`my_label` in `data/handcheck.csv` and `data/handcheck_rest.csv`) | Me, starting from Gemini's drafts |

The prompts, by version:
- **Version 1:** Claude Code, replacing my drafts. My `LOOKUP_REQUEST` (experiment 1) was added to it.
- **Version 2:** drafted by Claude Code, approved by me unchanged.
- **Version 3**, the frozen one: rewritten by Claude Code at my request.

In my part of `graph.py`, these lines are not mine:
- **2026-11-16:** the five lines in `verify_finding` that cut and number the excerpt. Claude gave them as a snippet in the chat, and I copied them.
- **2026-11-23:** the three lines that pass the looked-up code to the self-check: `looked_up = render_lookups(...)` and the `"looked_up"` key of the `Send` payload in `fan_out`, and `payload["looked_up"]` in `verify_finding`. After reviewing my own attempt, Claude gave them in the chat, and I typed them in.
- **2026-11-23:** the handling of an unreadable answer in `lookup`: the `try`/`except` with `is_unreadable_reply`, the `AIMessage` and the trace entry `unreadable_reply`. Claude gave the code in the chat with an explanation of each part, and I typed it in.
- **2026-12-01**, edited by Claude Code directly at my request:
  - the constants `LOOKUP_UNREADABLE_REPLY`, `UNKNOWN_TOOL` and `TOOL_BUDGET_USED_UP` in `lookup` and `run_tools` (the texts did not change), and the import line for them;
  - the state key `rejected`, `write_findings` returning `output.rejected`, and the import of `Candidate`.

Design advice from Claude's reviews that I adopted is in the log, for example that `after_lookup` does not check the budget (2026-11-16).

## My decisions

Each entry under "Decisions" in `notes.md` says whose decision it is, and whether it followed a recommendation of Claude's. Mine:
- **Every label:** the hand labels, the labels of the judge examples, the `DurationField` finding as `minor`, and the agent's S8 line 58 finding as `valid`.
- **Thinking:** the review without thinking, the self-check with thinking (2026-11-23).
- **The prompt freeze:** freezing prompt version 3, on Claude's recommendation (2026-12-02).
- **Seeded defects:** the idea of a dev set with seeded defects (2026-12-02).
- **The judge model:** `qwen3.5:9b` instead of Gemini, **against** Claude's recommendation (2026-12-04).
- **Hand labels for all findings:** labelling every judged test finding by hand after the judge failed the hand check, on Claude's recommendation (2026-12-07).

## AI models inside the system

These are components of the system, not help in building it. They are listed for attribution.

| Model | From | Where it is used |
|---|---|---|
| `qwen3.5:9b` | Qwen (Alibaba Cloud), through Ollama | The evaluated configuration on Colab: reviewer, self-check and judge |
| `gemini-3.5-flash` | Google, through the Gemini API | The default provider. The early dev checkpoints ran on it; other Flash models were tried once each. |
| `qwen2.5-coder:7b` | Qwen, through Ollama | The default local model on the laptop |
| `phi4-mini`, `qwen3.5:4b`, `qwen3:14b`, `qwen2.5-coder:14b`, `llama3.2:1b` | Microsoft, Qwen and Meta, through Ollama | Tried for the local path and for choosing the Colab model. They are not in the results. |

## Log

One row per session, written at the time. The rows are unchanged since the move, so where a row says "this file", it means `notes.md`.

| Date | Tool | Used for |
|------|------|----------|
| 2026-11-11 | Claude Code | Wrote `implementation-plan.html`, the exercise-by-exercise guide I follow for this project. |
| 2026-11-12 | Claude Code | Exercise 0.1: initialised the git repository, wrote `.gitignore` and started this file. |
| 2026-11-12 | Claude Code | Exercise 0.2: created the venv, found why the lab constraints were ignored on my machine, produced `requirements.txt`. |
| 2026-11-12 | Claude Code | Exercise 0.3: package skeleton, `pyproject.toml`, `.env.example`, filled in `get_settings()` in `config.py`, wrote `tests/test_config.py`. |
| 2026-11-12 | Claude Code | Exercise 0.4: wrote `scripts/get_target.py`, worked out which of the 12 commits in the range are the eight increment commits. |
| 2026-11-12 | Claude Code | Exercise 1.1: filled in `GitRepo` in `gitrepo.py`, wrote the tiny-repository fixture and `tests/test_gitrepo.py`. |
| 2026-11-12 | Claude Code | Exercise 1.2: `Unit`, `is_reviewable` and `build_units` in `schemas.py`, `scripts/build_units.py`, `tests/test_units.py`. |
| 2026-11-12 | Claude Code | Exercise 1.3: checksum test in `tests/test_dataset.py`, first version of `DATA.md`, searched the target's history for committed secrets. |
| 2026-11-12 | Claude Code | Exercise 2.1: finding and result schemas and `clean_findings` in `schemas.py`, `tests/test_schemas.py`. |
| 2026-11-12 | Claude Code | Exercise 2.2: `llm.py` (model factory, `call_structured`, `add_usage`), `scripts/check_llm.py`, `tests/test_llm.py`. |
| 2026-11-12 | Claude Code | Exercise 2.3: `prompts.py` (system prompt, `render_diff`, `load_rules`), `baseline.py`, their tests; found that `gemini-3.8-flash` was unavailable and compared the other Gemini models. |
| 2026-11-12 | Claude Code | Exercise 3.1: `tools.py` with `read_file`, `search_code`, `list_files` and `is_readable`; `scripts/try_baseline.py`; first tests in `tests/test_tools.py`. |
| 2026-11-12 | Ollama (`qwen2.5-coder:7b`) | Ran the baseline on one dev unit with `scripts/try_baseline.py` to try the key-free path. |
| 2026-11-12 | Claude Code | Exercise 3.2: hardening tests for the tools in `tests/test_tools.py`; binary files are now reported instead of shown. |
| 2026-11-12 | Claude Code | Exercise 4.1: reviewed my load_context (found two calls with missing arguments), explained how to run a single node. |
| 2026-11-16 | Claude Code | Exercise 4.2: I wrote `lookup`, `run_tools`, `after_lookup`, `after_tools` and the wiring in `graph.py`. Claude reviewed each version and explained the concepts I got wrong (a node returns only its changes and does not mutate the state, what a trace entry is for, routing functions and `add_conditional_edges`). It recommended that `after_lookup` does not check the budget, which I adopted. |
| 2026-11-16 | Claude Code | Wrote `scripts/try_graph.py`, which streams the graph on one dev unit for the checkpoint, and ran it once on unit 20. |
| 2026-11-16 | Claude Code | Exercise 4.3 (in progress): I wrote `write_findings`, `verify_finding` and a first `finalize` in `graph.py`. Claude explained what the self-check is for and its steps, and reviewed each version (tuple returned by `call_structured`, arguments of `clean_findings`, `Finding` is an object and not a dict, wrong schema in the verifier, what a lambda is). The five lines in `verify_finding` that cut and number the excerpt are a snippet Claude gave in the chat, which I copied. |
| 2026-11-16 | Claude Code | Wrote `FINAL_INSTRUCTION`, `VERIFICATION_SYSTEM_PROMPT`, `VERIFICATION_REQUEST` and `build_verification_request` in `prompts.py`, replacing my drafts. Measured `AGENTS.md` at the eight increment commits. |
| 2026-11-16 | Claude Code | Wrote `LOOKUP_INSTRUCTIONS` and `build_agent_system_prompt` in `prompts.py` with a test, extended `scripts/try_graph.py` for the 4.3 nodes, and ran a small offline LangGraph experiment (toy graph, no model) to check what happens to `checked`, `messages` and `trace` without their reducers. |
| 2026-11-16 | Claude Code | Exercise 4.4, retries: I put the `RetryPolicy` on the three model nodes in `graph.py` and set `max_retries=0` in `llm.py`; Claude reviewed it, read LangGraph's default `retry_on` and wrote `is_transient_error` in `llm.py` with its tests. |
| 2026-11-16 | Claude Code | Exercise 4.4, the rest, written by Claude Code at my request: `review_agent`, `_review_with_graph` and `recursion_limit` at the end of `graph.py` (below a comment line that marks them), `UsageCallback` in `llm.py`, `scripts/draw_graph.py` and the generated `docs/architecture.md`, `scripts/try_agent.py`, the scripted chat model in `tests/conftest.py` and `tests/test_agent.py` (15 offline tests of the whole graph). Everything above the marker line in `graph.py` (state, the six nodes, routing, wiring, retry policy) is mine. |
| 2026-11-16 | Claude Code | Gave the baseline the same retry rule as the agent: retry loop in `baseline.py`, the shared numbers `RETRY_MAX_ATTEMPTS`, `RETRY_INITIAL_INTERVAL`, `RETRY_BACKOFF_FACTOR` and `retry_wait` in `llm.py`, four tests in `tests/test_baseline.py`. |
| 2026-11-16 | Claude Code | Exercise 4.5, written by Claude Code at my request: `tests/test_graph.py` with 11 tests. Layer 1 calls `after_lookup`, `after_tools` and `fan_out` as plain functions; layer 2 is the scripted run of the plan (three tool calls, two findings, one supported and one not) with a budget of 8 and of 2. |
| 2026-11-16 | Claude Code | Wrote `scripts/bench_local.py` and ran it with three local Ollama models on dev unit 20 to look for a free model for the evaluation (results under Problems). |
| 2026-11-16 | Ollama (`phi4-mini`, `qwen3.5:4b`, `qwen3.5:9b`) | The local models of that benchmark: baseline and agent on one dev unit. |
| 2026-11-16 | Claude Code | Exercise 5.1, written by Claude Code at my request: `cli.py` (the `review` command), `__main__.py`, `tests/test_cli.py` (10 offline tests), and the `on_step` argument of `review_agent` in the part of `graph.py` below the marker line, which `--verbose` uses. |
| 2026-11-16 | Claude Code | Exercise 5.2, written by Claude Code at my request: `report.py` (`render_markdown`, `write_reports`), the call in `cli.py`, `tests/test_report.py` (9 tests) and one more test in `tests/test_cli.py`. |
| 2026-11-16 | Claude Code | Exercise 5.3, written by Claude Code at my request: `OllamaError` and `check_ollama` in `llm.py`, `one_line` in `report.py`, the handling in `cli.py`, and 7 more tests in `tests/test_cli.py` (with the three from 5.1, every row of the plan's error table has a test). |
| 2026-11-16 | Claude Code | Wrote `BACKLOG.md` (what 5.3 leaves open and why) and committed 5.1 to 5.3. |
| 2026-11-16 | Claude Code | Exercise 5.4, written by Claude Code at my request: the tool-support check in `check_ollama` (`llm.py`) with 3 tests, `ollama show` for the installed models, the section "Local path" in this file. No new model run; the numbers are from the benchmark of the same day. |
| 2026-11-16 | Claude Code | Exercise 6.1, written by Claude Code at my request: `evaluation/runner.py` (`run_units`, `RunRecord`, the stored files), the `eval` command in `cli.py`, `tests/test_runner.py` (11 offline tests). No run with a real model. |
| 2026-11-16 | Claude Code | Exercise 6.2, written by Claude Code at my request: `evaluation/judge.py` (`JudgeVerdict`, `select_for_judging`, `finding_id`, `judge_finding`, `judge_runs`), `JUDGE_SYSTEM_PROMPT`, `JUDGE_REQUEST` and `build_judge_request` in `prompts.py`, `eval --judge` in `cli.py`, `tests/test_judge.py` (11 offline tests). The judge prompt has not run against a real model and has no examples yet. |
| 2026-11-16 | Claude Code | Tried `eval` and `eval --judge` on one dev unit with `llama3.2:1b` into a scratch folder, fixed the Git warnings in `code_version`, wrote `runbooks/6.3-dev-runs.md` and the status section of Parts 5 and 6, and started the overnight run of the 5.2 checkpoint at my request. |
| 2026-11-16 | Ollama (`llama3.2:1b`, `phi4-mini`) | The trial of `eval` on one dev unit, and the overnight review of the I2 commit. |
| 2026-11-18 | Claude Code | Went through the result of the overnight run with me (checked the two dropped findings against the commit, worked out from the call counts which call hit the output limit), wrote the section "5.2 checkpoint with a local model" and updated `BACKLOG.md`. |
| 2026-11-18 | Claude Code | Wrote `notebooks/colab_dev_runs.ipynb` at my request (the dev runs of 6.3 with a larger Ollama model on a Colab GPU) and Option C in `runbooks/6.3-dev-runs.md`. Found why the first Gemini baseline run failed (503 from Google). |
| 2026-11-18 | Claude Code | Tested which Gemini models answer (one request each, only `gemini-3.5-flash-lite` did). Went through my Colab results with `qwen2.5-coder:14b` and `qwen3:14b`, gave me the tool-calling check, checked the dropped findings against the code and wrote the section "Colab: choosing an open model". |
| 2026-11-18 | Claude Code | At my request: the output limit of local models as the setting `OLLAMA_NUM_PREDICT` (`config.py`, `llm.py`, `.env.example`, 3 tests), the notebook now uses `qwen3.5:9b` with a limit of 16,384. |
| 2026-11-18 | Ollama on Colab (`qwen2.5-coder:14b`, `qwen3:14b`, `qwen3.5:9b`) | Bench on dev unit 20 and `try_graph.py` on units 17, 20 and 25. |
| 2026-11-18 | Claude Code | 6.3 experiment 1 (commit `6c67ee6`): I wrote `LOOKUP_REQUEST` in `prompts.py` and added it as a third message in `load_context`, following Claude's instructions. Claude reviewed the change (list format, trailing spaces), checked the findings of units 17 and 25 against the code, and analysed the before/after runs: the look-ups happen now, unit 20 then failed in `write_findings` (likely the 16k context window) and unit 25 lost 4 of 8 calls to paths without `app/`. |
| 2026-11-18 | Claude Code | At my request: the context window of local models as the setting `OLLAMA_NUM_CTX` (Colab: 32,768), and the tools read a path without `app/` under `app/` instead of returning an error (`tools.py`), with tests. |
| 2026-11-18 | Claude Code | At my request: tested `gemini-3.5-flash`, then 3.6, 3.7 and 3.8 one by one (all overloaded: 503 or 504), and ran a watcher that started the dev baseline run when 3.5-flash answered (20:38). The run stopped on its first unit at the daily quota; nothing stored. Found that failed requests count against the quota. |
| 2026-11-18 | Claude Code | At my request: `eval` stops when the model is overloaded (`hit_overload` in `runner.py`, the message in `cli.py`, 3 tests). |
| 2026-11-23 | Ollama on Colab (`qwen3.5:9b`) | `try_graph.py` on dev units 20 and 25 with the fixes of 2026-11-18; one direct `/api/chat` call per thinking level. |
| 2026-11-23 | Claude Code | Went through the two runs with me: found from the Ollama log that unit 20 failed on runaway thinking, not on the context window, checked the finding of unit 25 against the code (false), gave me the thinking-level test, and wrote the section "Thinking level". |
| 2026-11-23 | Claude Code | At my request: the thinking setting `OLLAMA_REASONING` (`config.py`, `llm.py`, `.env.example`), the retry without thinking for a cut-off answer and the stop reason in the error of `call_structured` (`llm.py`), 11 tests; the notebook with `REASONING`, `NUM_PREDICT = 8192` and section 7b. |
| 2026-11-23 | Claude Code | Found why 1 to 3 baseline tests failed on Colab but not on the laptop: the test fixture `waits` replaced `time.sleep` for the whole process, and on Linux `subprocess` sleeps while git runs. The baseline now has its own `sleep` name, and only that is replaced. |
| 2026-11-23 | Ollama on Colab (`qwen3.5:9b`) | `try_graph.py` and `try_baseline.py` on dev units 20 and 25 with thinking "low", "medium" and off. |
| 2026-11-23 | Claude Code | Analysed these runs with me (the Ollama log, the stats of the baseline run, the false findings checked against the code) and wrote them into "Thinking level". At my request, for the thinking self-check: the setting `OLLAMA_VERIFY_REASONING`, `verifier_model(model)` in `llm.py`, the verifier mode in the agent's model name (`model_name(verifier=True)`, also in `is_done`), the notebook setting `VERIFY_REASONING`, 9 tests. The two lines in `graph.py` that use it are mine. |
| 2026-11-23 | Claude Code | At my request, so that the self-check sees what the agent looked up: `render_lookups` (each executed tool call with its answer, without the reviewer's own messages), the new section "Code the reviewer looked up" in `VERIFICATION_REQUEST`, step 3 in `VERIFICATION_SYSTEM_PROMPT` (check claims about other code against the looked-up code) and the 4th argument of `build_verification_request` (all `prompts.py`); 4 tests in `test_prompts.py`, and the two tests in `test_graph.py` that expected the old design. |
| 2026-11-23 | Me, with Claude Code | The wiring in `graph.py`: the import, the renamed `verify_model` and its comment are mine. After my own attempt in `fan_out` (building the text from the messages by hand) Claude reviewed it and gave me the three lines in the chat that I typed in: `looked_up = render_lookups(...)` and the `"looked_up"` key of the `Send` payload in `fan_out`, and `payload["looked_up"]` as the 4th argument in `verify_finding`. |
| 2026-11-23 | Ollama on Colab (`qwen3.5:9b`) | `try_graph.py` on dev units 20 and 25 with the look-ups in the self-check, and unit 25 again with the fix of `lookup` (points 14 to 16 of "Thinking level"). |
| 2026-11-23 | Claude Code | Found the cause of the crash of unit 25 (a broken tool call that Ollama could not parse) and at my request wrote `is_unreadable_reply` in `llm.py` with 5 tests, and the graph test for a broken look-up answer in `test_graph.py`. |
| 2026-11-23 | Me, with Claude Code | The change of `lookup` in `graph.py` (catch the unreadable answer, end the look-up with an `AIMessage` and a trace entry `unreadable_reply`): Claude gave the code in the chat with an explanation of each part, and I typed it in. |
| 2026-11-23 | Ollama on Colab (`qwen3.5:9b`) | `eval --system baseline` on the 26 dev units (thinking off). |
| 2026-11-23 | Claude Code | Checked the 35 baseline findings against the reviewed code one by one and grouped the false ones (section "Baseline dev run"); proposed the candidate prompt changes, none made yet. |
| 2026-11-23 | Ollama on Colab (`qwen3.5:9b`) | `eval --system agent` on the 26 dev units (review without thinking, self-check "low"). |
| 2026-11-23 | Claude Code | Checked the 23 draft findings of the agent (11 kept, 12 dropped) against the code, compared with the baseline and computed the latency numbers (section "Agent dev run"). |
| 2026-11-23 | Claude Code | At my request: the self-check's verdicts with their reasons in the result (`Check` and `ReviewResult.checks` in `schemas.py`, `checks_in_draft_order` below the marker in `graph.py`, the reasons of dropped findings in `review.md`), and `read_file` answering a directory or a missing `x.py` next to a package `x/` with the file list (`tools.py`); 5 tests. |
| 2026-11-23 | Claude Code, reviewed by me | At my request Claude drafted prompt version 2 from the failure groups of the dev runs ("What is not a finding" and the concrete case in `REVIEW_SYSTEM_PROMPT`, step 4 and one answer rule in `VERIFICATION_SYSTEM_PROMPT`); I reviewed the wording and approved it unchanged. Claude also put the prompt version into the notebook's run folder, with a check against the code. |
| 2026-11-24 | Ollama on Colab (`qwen3.5:9b`) | `bench_local.py` on dev unit 20 with prompt version 2: the baseline kept the `DurationField` finding, the agent's self-check dropped it. |
| 2026-11-24 | Claude Code | Checked whether the `DurationField` finding is a real defect (Django's handling of `output_field` on PostgreSQL, the project's test of the end time); I ran the test, which passes on every commit. I decided the label (true, low severity, `minor` in the judge's scheme); Claude wrote the decision into this file. |
| 2026-11-24 | Claude Code | At my request: reworded sections 7 and 7b of `notebooks/colab_dev_runs.ipynb` for the new label (no longer "the known defect", and lines 52-54 no longer decide whether a model is usable), and updated the judge-examples entry in `BACKLOG.md` (a `minor` example, `invalid` candidates, no `valid` example yet). |
| 2026-11-24 | Claude Code | Wrote down my two decisions of that day: minor findings count in the precision denominator, and the dev set has no source of real defects (the commits before I1 are design steps). The choice of the denominator was Claude's recommendation, which I accepted. |
| 2026-11-27 | Claude Code | Counted the finished version 2 dev runs against version 1 (findings, kept and dropped, latency), read the self-check's reason on unit 20, and at my request wrote the next steps into `BACKLOG.md`. No finding checked yet. |
| 2026-12-01 | Claude Code | Housekeeping of the version 2 runs (the first entry of `BACKLOG.md`): checked that the two Drive exports and the later zip are identical and that the earlier zip is a subset of them, moved the runs to `data/runs-colab-qwen3.5-9b-think-false-verify-low-p2/`, deleted the duplicates, corrected the status in this file and committed. |
| 2026-12-01 | Claude Code | At my request: checked the 44 baseline findings of prompt version 2 against the code, sorted them into groups A to E as for version 1 and compared them with version 1 (section "Baseline dev run, prompt version 2"). |
| 2026-12-01 | Claude Code | At my request ("act as a senior prompt engineer"): prompt version 3. Rewrote every prompt in `prompts.py` using lecture 08 (reasoning before the answer, delimiters, schema-constrained output, examples, one sub-task per call), added `Candidate` and the reason-first field order in `schemas.py` and `judge.py`, `select_rules` for AGENTS.md, updated the tests and the notebook's `PROMPT_VERSION`. `graph.py` is unchanged. Section "Prompt version 3". |
| 2026-12-01 | Claude Code | At my request: searched the code for prompts outside `prompts.py`. Moved the retry request of `call_structured` (`llm.py`) and the three tool descriptions (`tools.py`, passed with `@tool(description=...)`) into `prompts.py`, added a test. Explained the three model-facing texts in my part of `graph.py`, which I change myself. |
| 2026-12-01 | Claude Code | At my request, in my part of `graph.py`: replaced the three model-facing texts in `lookup` and `run_tools` (unreadable look-up answer, unknown tool, budget used up) with the constants `LOOKUP_UNREADABLE_REPLY`, `UNKNOWN_TOOL` and `TOOL_BUDGET_USED_UP` from `prompts.py`, and extended the import line. The texts are unchanged. |
| 2026-12-01 | Claude Code | At my request: rewrote the moved prompts by the rules of version 3 (tool descriptions, format retry, unknown tool, budget used up, unreadable look-up answer) and pointed the tests at the constants. `graph.py` did not change for it. Section "Prompt version 3". |
| 2026-12-01 | Claude Code | At my request: section 7c of `notebooks/colab_dev_runs.ipynb` (check of prompt version 3 on dev unit 20 with `try_graph.py`, what to look at, when to stop, the log saved to Drive). `scripts/try_graph.py` now prints the look-up's plan line and every candidate of the reviewer's answer with its check and verdict (`CandidatePrinter`, a callback on the raw answer; `graph.py` unchanged). Dry run with the scripted model on dev unit 20. |
| 2026-12-01 | Claude Code | At my request: the candidates the reviewer found to be no defect are stored in `ReviewResult.rejected` (`ReviewOutput.rejected` in `schemas.py`, `baseline.py`, `_review_with_graph`). In my part of `graph.py`: the state key `rejected` in `ReviewState`, `write_findings` returns it, and the import of `Candidate`. Two tests; the 104 stored records of versions 1 and 2 still load. |
| 2026-12-02 | Claude Code | At my request: put the version 3 baseline runs from the Drive zip into `data/`, checked them as records, then checked the 13 findings and 13 rejected candidates against the code and compared them with versions 1 and 2 (section "Baseline dev run, prompt version 3"). |
| 2026-12-02 | Claude Code | At my request: put the version 3 agent runs from the Drive zip into `data/` (26 records, all version 3, code `f08fd4e`), checked the 7 kept findings and the reasons of the 10 dropped ones against the code, compared with versions 1 and 2 and the version 3 baseline, and recommended the next step (section "Agent dev run, prompt version 3"). |
| 2026-12-02 | Claude Code | At my request: `search_code` searches the module `x.py` when the directory `x` does not exist (`as_module` in `tools.py`, three tests in `tests/test_tools.py`), and the freeze of prompt version 3 as a test (`tests/test_prompt_freeze.py`, a SHA-256 over the reviewer, look-up, tool and self-check texts). The decision to freeze is mine (Decisions, 2026-12-02). |
| 2026-12-02 | Claude Code | At my request: the two judge examples in `JUDGE_SYSTEM_PROMPT` (section "Examples"), `JUDGE_PROMPT_VERSION` "3". Claude proposed the two findings and drafted both reasons; the labels are mine (invalid, minor) and I accepted the reasons unchanged (Decisions, 2026-12-02). |
| 2026-12-02 | Claude Code | At my request, chosen and written by Claude: the eight seeded defects (`data/seeded/defects.json`, each with its sources), `evaluation/seeded.py`, `scripts/make_seeded.py`, `data/units_seeded.jsonl`, `tests/test_seeded.py`, section 9b of the Colab notebook and the section "Seeded defects" of `DATA.md`. The idea of a dev set with real defects is mine; the decisions are in Decisions, 2026-12-02. |
| 2026-12-04 | Claude Code | At my request: put the seeded runs from the Drive zip into `data/`, listed which findings are at a seeded defect and checked them and the self-check's reasons against the seeded code (section "Seeded dev run"). Added the `valid` example to `JUDGE_SYSTEM_PROMPT`, `JUDGE_PROMPT_VERSION` "4": Claude proposed the agent's S7 finding and drafted the reason; the labels of S7 (valid) and of the S8 `DurationField` finding (minor) are mine (Decisions, 2026-12-04). |
| 2026-12-04 | Claude Code | At my request: sections 9c (the 36 test units, baseline then agent, into `TEST_RUNS`) and 10 (the judge on the test, seeded and dev runs, in that order, with `JUDGE_REASONING`) of `notebooks/colab_dev_runs.ipynb`, and the test folder in the summary and zip of section 11. The choice of the judge model is mine (Decisions, 2026-12-04). |
| 2026-12-07 | Claude Code | Counted the test runs from the Drive zip (units, failures, findings, latency; no finding read, so the hand check stays blind) and compared what is left with the implementation plan. At my request: made the branch `solution` and merged the course repository's template into it (decision of 2026-12-07), added `neptun.txt`, checked the history for keys and large files before the first push to the course repository. |
| 2026-12-07 | Claude Code | At my request: put the test runs (36 + 36 units, no failure, all at `317f0ed`) from the Drive zip into `data/` without verdicts; wrote `evaluation/handcheck.py` (sample of the judged findings, 10 per system, spread over the categories, seed 2026, no system or verdict in the sheet), `scripts/sample_handcheck.py` (also writes a reading copy with diffs, whole files and AGENTS.md to `out/handcheck/`) and `tests/test_handcheck.py`; drew the blank `data/handcheck.csv`. The labels are mine. |
| 2026-12-07 | Gemini 4 Hydrogen (Gemini app, high setting) | Drafted the 20 hand-check labels with reasons from the reading copy (prompt in the decision "How the hand check of 6.4 was done"). I checked every label against the code and kept all 20. |
| 2026-12-07 | Claude Code | At my request: looked up the code for hand-check findings 5 (`PendingRegistration` constraint, `invalid_registration_details`) and 20 (what the judge sees, the caller's `transaction.atomic()`), and explained the label rules; the labels are mine. Wrote the draft and my labels into `data/handcheck.csv`. |
| 2026-12-07 | Claude Code (Sonnet 5.5 subagent, medium effort) | At my request: labelled the 20 hand-check findings as an independent second LLM rater, without seeing my or Gemini's labels; merged into `data/handcheck.csv` as `sonnet_label` and `sonnet_reason`. |
| 2026-12-07 | Claude Code | At my request: compared the judge's verdicts with the hand check (agreement, 3×3 table, the judge's reasons where it disagrees), added `remaining_for_handcheck` and `--rest-of` to the sampler with a test, drew `data/handcheck_rest.csv` (11 findings), and started Sonnet 5.5 (medium) on the same 11 without my labels. |
| 2026-12-07 | Gemini 4 Hydrogen (Gemini app, high setting) | Drafted the labels of the other 11 judged test findings with the same prompt; I agreed with all 11. |
| 2026-12-07 | Claude Code (Sonnet 5.5 subagent, medium effort) | At my request: labelled the other 11 judged test findings without seeing any other labels (all invalid); merged into `data/handcheck_rest.csv` after my labels were committed. |
| 2026-12-07 | Claude Code | At my request: the metrics of 6.5 (`evaluation/metrics.py`, `--labels` and `--report` of `eval --cached`, `data/seeded/found.json` from the notes, `tests/test_metrics.py` with a three-unit sample in `tests/data/metrics_sample/`), the reports `docs/metrics_test.md` and `docs/metrics_seeded.md`, and the Gemini prices (looked up on the pricing page). |
| 2026-12-07 | Claude Code | At my request: drafted `EVALUATION.md` (6.6): setup and changes from the specification, labels, formulas, the test, agreement, seeded and tuning tables from the stored data, three failure cases (each checked against the stored trace, the self-check reason, the judge's reason and the target code), the hypothesis and the threats to validity. |
| 2026-12-07 | Claude Code | At my request: `README.md` and `AI_USAGE.md` (the tools, who wrote the code, my decisions, the models of the system, and this log, moved here from `notes.md`). Ran the cached evaluation and the two error cases of the README to check its commands. |
| 2026-12-08 | Claude Code | At my request: corrected the `load_context` row of `docs/architecture.md` (only the "Implementation" and "Styling" sections of AGENTS.md, and the look-up request) in `scripts/draw_graph.py` and regenerated the file. |
| 2026-12-08 | Claude Code | At my request, for the demo video: cut my recordings to 4:53 with ffmpeg (my cut list, then cuts Claude proposed and I accepted), drafted the narration of the architecture and evaluation parts, which I re-recorded in my own words, made the English subtitles from a local Whisper transcript (Claude corrected the words it misheard) and drafted `VIDEO.md`. The recording, the voice-over and the choice of what to show are mine. |

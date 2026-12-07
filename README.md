# ReviewGraph

ReviewGraph is a command-line agent that reviews one commit of a Django application and reports concrete defects, file by file, as Markdown and JSON. The application it reviews is my dance-studio web app, which was written almost entirely by AI coding agents.

The review of each changed file is a LangGraph graph:

1. It reads the diff and the project rules (`AGENTS.md`).
2. It looks up related code with read-only tools, at most 8 calls.
3. It writes draft findings.
4. It checks each draft finding again in a fresh context and drops the ones it cannot support.

A one-prompt baseline with the same model, rules and finding schema is the comparison. Both systems were evaluated on 36 frozen test units (`EVALUATION.md`).

Homework for VIAUMSMA001 AI Technologies (BME, 2026/27/1). The new framework is **LangGraph**. The course technologies are **LangChain 1.x**, the **Gemini API**, **Ollama** and **Pydantic**.

## Results in short

36 test units (one changed Python file in one commit each), `qwen3.5:9b` through Ollama on a Colab T4, prompts frozen before the test run:

| | Baseline | Agent |
|---|---|---|
| Findings reported | 19 | 12 |
| valid / minor / invalid (my hand labels) | 0 / 1 / 18 | 0 / 4 / 8 |
| Precision (my hand labels) | 0.00 (0 of 19) | 0.00 (0 of 12) |
| Precision (LLM judge) | 0.26 (5 of 19) | 0.42 (5 of 12) |
| Seeded defects found (dev check, 8 units) | 2 of 8 | 2 of 8 |
| Latency per file, median / p95 | 8.5 / 27.0 s | 141.4 / 673.3 s |
| Cost per review at Gemini paid-tier prices | 0.004 USD | 0.056 USD |

- **Neither system found a valid defect in the test set.** The agent reported fewer false findings (8 invalid against 18), because its self-check dropped 25 of its 37 drafts.
- **The LLM judge was too lenient.** It agreed with my hand labels on only 18 of 31 findings and called 10 false findings `valid`. So the results use my labels, and the judge's numbers are shown next to them.
- The real spend was 0: all runs used an open model on the free Colab GPU.

Method, all tables, the hand check and three failure cases are in [`EVALUATION.md`](EVALUATION.md).

## How it works

```
load_context → lookup ⇄ run_tools → write_findings → verify_finding (one per draft, in parallel) → finalize
```

The diagram in [`docs/architecture.md`](docs/architecture.md) is generated from the compiled graph by `scripts/draw_graph.py`, and a test fails when it is out of date. It also has a table of what each node does.

### Why LangGraph is central

The reviewer is a sequence of steps with a loop and decisions in it. `create_agent` runs one loop of "call a tool, read the result". It cannot express "look up code until there is enough context or the budget is used up, then write the findings, then check each one separately". The graph's main abstractions are used as follows:

- **State.** `ReviewState` (`src/reviewgraph/graph.py`) is shared by the nodes. Three keys have reducers:
  - `messages` (`add_messages`) keeps the conversation across the look-up rounds.
  - `trace` (`operator.add`) collects every tool call with its status.
  - `checked` (`operator.add`) merges the verdicts of the parallel self-check branches. Without this reducer, two branches writing in the same step raise `InvalidUpdateError`.
- **Bounded loop.** Two conditional edges form the look-up loop: `lookup → run_tools` when the model asked for tools, and `run_tools → lookup` while budget is left.
  - `run_tools` enforces the budget of 8. A call to an unknown tool name counts against it. Calls beyond the budget are refused and not run.
  - A recursion limit of 2 × budget + 10 steps is the safety net behind it.
- **`Send` fan-out.** `write_findings` sends one `verify_finding` branch per draft finding. Each branch gets only its finding and the code the agent looked up, not the conversation that produced the finding, so it cannot simply agree with its own reasoning. The branches run in parallel, at most two at a time, and `finalize` joins them.
- **Retry policies.** One `RetryPolicy` sits on the three nodes that call the model: 4 attempts, waiting 2, 4 and 8 s. `retry_on=is_transient_error` retries only server errors, short rate limits and timeouts. It does not retry the daily quota, a wrong key or invalid output. The model's own retries are off, so the attempts do not multiply. The baseline uses the same numbers, and a test checks that they stay equal.
- **Streaming.** The graph runs with `stream_mode=["values", "updates"]`. The updates drive `--verbose`, and the last value keeps the trace when a later step fails.

### The baseline

One structured prompt per file: the diff and the rules in, a list of findings out. No tools, no self-check. It uses the same model, rules, finding schema and retry rule as the agent, so the difference between the two shows what the look-up and the self-check add.

### The reviewed code is untrusted input

The code under review is written by someone else (here: by AI agents), and a comment or string in it could tell the model to ignore its rules. The tools limit what such an injection can achieve:

- They can only read tracked files of one fixed commit. The model cannot change or run anything, leave the repository, or reach code from a later commit.
- A deny list (`.env`, keys, certificates) is never read, listed or shown in search results.

The worst outcome is a wrong or missing finding in the report, which the self-check and the developer reading it can still catch. `tests/test_tools.py` covers each of these limits.

## Install

You need Python 3.11 or newer (developed with 3.12) and Git.

```
git clone --branch solution https://github.com/VIAUMSMA001/ai-technologies-2026-27-1-hw-h81s2g.git reviewgraph
cd reviewgraph
```

Create a virtual environment. On Windows (PowerShell):

```
python -m venv .venv
.venv\Scripts\Activate.ps1
```

On Linux or macOS:

```
python3 -m venv .venv
source .venv/bin/activate
```

Then install the pinned dependencies and the package, and run the tests:

```
pip install -r requirements.txt
pip install -e . --no-deps
pytest
```

The second `pip` line creates the `reviewgraph` command. `pytest` runs 353 offline tests in about three minutes. They need no key, no model and no network: the model is a scripted fake, and Git runs on small fixture repositories.

The versions follow the lab 3 environment: `langchain` 1.4.2, `langchain-core` 1.6.5, `langgraph` 1.2.12, `langchain-ollama` 1.1.0, `pydantic` 2.13.5. `langchain-google-genai` 4.4.0 is added.

## Try it without a key: the cached evaluation

The runs and verdicts of the evaluation are stored in `data/`. This command needs no key, no model and no clone of the target. It prints the tables of `EVALUATION.md`:

```
reviewgraph eval --cached --units data/units_test.jsonl --test-set --runs data/runs-colab-qwen3.5-9b-think-false-verify-low-p3-test --verdicts data/verdicts-colab-qwen3.5-9b-think-false-verify-low-p3.jsonl --labels data/handcheck.csv data/handcheck_rest.csv
```

The seeded-defect check:

```
reviewgraph eval --cached --units data/units_seeded.jsonl --runs data/runs-colab-qwen3.5-9b-think-false-verify-low-p3-seeded --verdicts data/verdicts-colab-qwen3.5-9b-think-false-verify-low-p3.jsonl
```

The same tables are saved in `docs/metrics_test.md` and `docs/metrics_seeded.md`.

## Review a commit

### 1. Settings

Copy the example settings. On Windows: `Copy-Item .env.example .env`. On Linux or macOS: `cp .env.example .env`.

### 2. The target repository

The review target is the private repository `marcsika96/dance-studio-webapp`; the instructors have read access to it. In `.env`, set:

```
TARGET_REPO_URL=https://github.com/marcsika96/dance-studio-webapp.git
```

Then clone it into `data/target/` (Git asks for your GitHub login the first time):

```
python scripts/get_target.py
```

### 3. A model

**Gemini** (the default): put a key from Google AI Studio into `GEMINI_API_KEY` in `.env`.
- The free tier allowed 20 requests a day per model in November 2026, and failed requests count too.
- The agent needs about 10 requests per file and the baseline 1, so start with the small commit below or with `--system baseline`.
- If `gemini-3.5-flash` is no longer offered, set `GEMINI_MODEL` to a current Flash model.

**Ollama** (no key): in `.env` set `LLM_PROVIDER=ollama` and `OLLAMA_MODEL` to an installed model with tool support. For example:

```
ollama pull qwen2.5-coder:7b
```

Before the first file, the command checks that the server runs, that the model is installed and, for the agent, that the model supports tool calls. Each failure is one line that says what to do.

### 4. Run

```
reviewgraph review --repo data/target --commit 13680ed --verbose
```

`13680ed` changes one file (`app/studio/database/classes.py`, 14 added lines), so it makes a small first run.
- `--verbose` prints each graph step and each tool call.
- `--system baseline` runs the baseline instead of the agent.
- `python -m reviewgraph` works the same as `reviewgraph`.

The review covers every changed Python file under `app/studio/` except migrations and seed data. The report is printed and written to `out/<sha7>/review.md` and `out/<sha7>/review.json`. The JSON also holds the dropped findings with the self-check's reasons, the tool trace and the token counts.

**Error cases** (none of these makes an LLM call):

| Command or situation | Result | Exit code |
|---|---|---|
| `reviewgraph review --repo data/target --commit 0000000` | `Error: Unknown commit: 0000000` | 2 |
| `reviewgraph review --repo data/target --commit 807a50a` | `Nothing to review: commit 807a50a adds no Python code under app/studio/ ...` | 0 |
| No `GEMINI_API_KEY`, or an invalid setting | one line naming the variable | 2 |
| Ollama not running, model not pulled, or no tool support | one line saying what to do | 3 |

An API error that survives the retries, or output that is still invalid after one retry, fails only that file. The other files are still reviewed, and the command ends with exit code 3.

### The evaluated configuration

The evaluation ran `qwen3.5:9b` on a free Colab T4 GPU through [`notebooks/colab_dev_runs.ipynb`](notebooks/colab_dev_runs.ipynb):
- The notebook clones the code and the target with a read-only GitHub token stored as the Colab secret `GH_TOKEN`.
- It installs Ollama and runs the numbered `eval` steps.
- Its section 1 holds every setting. `HOMEWORK_REPO` is the repository it clones the code from.

On a machine with a GPU, these settings in `.env` give the same configuration:

```
LLM_PROVIDER=ollama
OLLAMA_MODEL=qwen3.5:9b
OLLAMA_REASONING=false
OLLAMA_VERIFY_REASONING=low
OLLAMA_NUM_PREDICT=8192
OLLAMA_NUM_CTX=32768
```

That is: review without thinking, self-check with thinking "low". The reasons are in `notes.md`, section "Thinking level".

## Evaluation commands

| Command | What it does |
|---|---|
| `reviewgraph eval` | Runs both systems on the dev units (`data/units_dev.jsonl`) and stores one file per unit and system in `data/runs/`. A stopped run continues where it stopped. |
| `reviewgraph eval --judge` | Reviews nothing. The judge rates the stored medium and high findings that have no verdict yet. Never prints the labels, so a hand check stays blind. |
| `reviewgraph eval --cached` | Runs nothing and needs no key. Prints the stored runs and the metrics. `--labels` adds the hand-check sheets, `--report` writes the Markdown. |
| `--test-set` | Required for a units file with test units. The test set was run once, after the freeze. |
| `python scripts/build_units.py` | Rebuilds the unit files from the target; the result is byte-identical. |
| `python scripts/make_seeded.py` | Builds the eight seeded-defect commits in the target clone, under `refs/reviewgraph/seeded/`. |

## Configuration

Every setting is an environment variable, read from `.env` if present (`.env.example` lists them all). An invalid value stops the command with one line that names the variable.

| Variable | Default | Meaning |
|---|---|---|
| `LLM_PROVIDER` | `gemini` | `gemini` or `ollama` |
| `GEMINI_API_KEY` | empty | Needed for `gemini` only |
| `GEMINI_MODEL` | `gemini-3.5-flash` | |
| `OLLAMA_MODEL` | `qwen2.5-coder:7b` | Needs tool support for the agent |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | |
| `OLLAMA_NUM_PREDICT` | `4096` | Most tokens of one local answer, thinking included |
| `OLLAMA_NUM_CTX` | `16384` | Context window of a local model |
| `OLLAMA_REASONING` | model default | Thinking of a local model: `true`, `false`, `low`, `medium`, `high` |
| `OLLAMA_VERIFY_REASONING` | as `OLLAMA_REASONING` | Thinking of the self-check only |
| `TARGET_REPO_URL` | empty | Where `scripts/get_target.py` clones from |
| `TARGET_REPO_PATH` | `data/target` | Where the target is cloned to, and where `eval` reads it |
| `MAX_TOOL_CALLS` | `8` | Tool budget of the agent per file |
| `REQUESTS_PER_MINUTE` | `10` | Rate limit for Gemini, shared by reviewer and judge |

## Repository layout

```
src/reviewgraph/
    cli.py            the commands review and eval
    graph.py          the agent (LangGraph)
    baseline.py       the one-prompt baseline
    tools.py          read_file, search_code, list_files, pinned to one commit
    gitrepo.py        read-only Git access
    prompts.py        every model-facing text (version 3, frozen)
    schemas.py        findings, units, results (Pydantic)
    llm.py            model factory, structured output, retries, usage
    report.py         review.md and review.json
    config.py         settings from the environment
    evaluation/       runner, judge, metrics, hand-check sampling, seeded defects
tests/                offline tests with a scripted model and fixture repositories
scripts/              target clone, unit building, seeded commits, graph diagram, try-out scripts
notebooks/            the Colab notebook of the evaluation runs
data/                 units, stored runs, judge verdicts, hand-check sheets, seeded defects
docs/                 architecture diagram, metrics tables
```

## Limitations

- **No valid defect found.** On the test set neither system found one. On the seeded units each found 2 of 8. The agent's measured gain is fewer false findings, at about 17 times the latency.
- **One model.** The evaluation ran on `qwen3.5:9b` only, which is also the self-check and the judge, so their mistakes are correlated.
- **Gemini was hardly tested.** Gemini is the default provider, but only the baseline (three dev units) and the graph on one dev unit (the look-up loop, and one whole run with a budget of 2) have run on it. The free tier's 20 requests a day did not allow more, and on several days the Flash models were overloaded. A whole commit, a real Gemini error and the evaluation have not run on Gemini (`BACKLOG.md`).
- **The laptop path is slow and weak.** The key-free local path runs end to end and produces valid reports. But with models that fit into 16 GB of RAM without a GPU, one review takes 5 to 26 minutes, the models do not use the look-up tools, and they missed the defect that Gemini found. It is a way to run the system without a key, not a replacement for the evaluated configuration. The other key-free path is the cached evaluation.
- **The self-check sees a small excerpt.** It sees ±20 lines around a finding plus what the agent looked up. A true finding whose evidence is elsewhere in the same file can be dropped "for lack of context" (seeded unit S4, failure case 2 in `EVALUATION.md`).
- **Built for one repository.** Only Python files under `app/studio/` are reviewed (no templates or JavaScript), and only the "Implementation" and "Styling" sections of `AGENTS.md` are used as rules. Other repositories are out of scope.
- **`review` writes its reports at the end.** Ctrl+C loses the files reviewed so far. `eval` stores every unit as soon as it is done.
- **Cut-off text fields.** With `qwen3.5:9b`, a text field sometimes stops right before a double quote copied from the code (`BACKLOG.md`).

## Documents

| File | Contents |
|---|---|
| [`specification.md`](specification.md) | The approved specification |
| [`DATA.md`](DATA.md) | Sources, licenses, review units, the freeze, seeded defects |
| [`EVALUATION.md`](EVALUATION.md) | Method, results, hand check, failure cases, threats to validity |
| [`AI_USAGE.md`](AI_USAGE.md) | The AI tools used, who wrote what, the dated log |
| [`VIDEO.md`](VIDEO.md) | Link to the demo video |
| [`docs/architecture.md`](docs/architecture.md) | The generated graph diagram |
| [`notes.md`](notes.md) | Working notes: decisions, problems, the analyses of the dev runs |
| [`BACKLOG.md`](BACKLOG.md) | What is known and not done, each with the reason |
| `implementation-plan.html` | The exercise-by-exercise guide I followed (AI-generated, see `AI_USAGE.md`) |

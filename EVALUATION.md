# Evaluation

## Summary

- On the 36 test units, **neither system reported a valid defect** by my hand labels: precision 0 of 19 (baseline) and 0 of 12 (agent). Recall and F1 are not defined.
- The agent reported **fewer false findings**: 8 invalid against 18. Its self-check dropped 25 of 37 drafts.
- On 8 dev units with a seeded defect, both systems found **2 of 8**. The agent's self-check dropped one true finding.
- The LLM judge **failed the hand check**: 18 of 31 agreement, with 10 false findings rated `valid`. The results therefore use my hand labels, and the judge's numbers are shown next to them.
- The agent is about 17 times slower: median 141 s against 8.5 s per file.

## Setup

| | |
|---|---|
| Systems | **A** baseline: one structured prompt per file. **B** agent: LangGraph graph with a look-up loop (read-only tools, budget 8 calls) and a self-check per draft finding (`docs/architecture.md`). Same model, rules and finding schema. |
| Model | `qwen3.5:9b` through Ollama on a free Colab T4. Review without thinking, self-check with thinking "low". |
| Test set | 36 units (one changed Python file in one increment commit, I4–I8). Run once, after the freeze, at code `317f0ed`. No unit failed. |
| Dev set | 26 units (I1–I3) for prompt tuning, plus 8 seeded-defect units (S1–S8) as a recall check. Neither is in the test metrics. |
| Freeze | Prompt version 3 (`f08fd4e`), pinned by a SHA-256 in `tests/test_prompt_freeze.py` before the test run. |

**Changes from the specification:**
- **Model for reviewer and judge:** both use `qwen3.5:9b` instead of `gemini-3.5-flash`. The Gemini free tier allows 20 requests a day, failed ones included, and was overloaded for whole days. One agent review is about 10 requests.
- **Cost:** tokens are priced at `gemini-3.8-flash`, because `gemini-3.5-flash` is no longer on the price list.
- **Hand check:** all 31 judged test findings, instead of a sample of 20.

## Labels

- **Judge:** the reviewer's model with thinking "low" (judge prompt version 4, three hand-labelled examples from dev and seeded units). It rates the medium and high findings, at most 3 per unit and system, as `valid` (a real defect), `minor` (true but harmless; not counted as a defect) or `invalid`. It sees the finding, the diff, the whole file and the project rules, but not which system produced the finding.
- **Hand labels:** Gemini 4 Hydrogen drafted a label for each of the 31 judged findings from the finding and its diff. I checked each against the code and kept all 31 (`data/handcheck.csv`, `data/handcheck_rest.csv`).
- **Blindness:** the 20 sampled labels were committed before the verdicts (`0fd3974` before `3aa4f5d`). The other 11 were labelled after the verdicts were in the repository (`3a85ef7`). For those, the history cannot prove blindness: they were blind because their verdicts were not shown to me before I labelled them.
- **Second rater:** Claude Sonnet 5.5 labelled the same 31 without seeing my or Gemini's labels, with read access to the whole repository. It is an LLM, so it is not part of the hand check.

## Metrics

- **Precision** = valid ÷ judged findings. `minor` counts in the denominator.
- **Defect:** valid findings in the same file at the same commit, with the same category and lines within ±3, count as one defect.
- **Pooled recall** = distinct valid defects a system found ÷ all distinct valid defects found by either system. **F1** = 2PR ÷ (P + R). Both are not defined when no valid defect exists.
- **Latency:** wall-clock time per file, median and p95 (nearest rank).
- **Cost:** tokens × `gemini-3.8-flash` paid-tier prices (0.75 / 3.75 USD per 1M tokens in / out, read 2026-12-07).

## Results on the test set

| | Baseline | Agent |
|---|---|---|
| Findings (all judged) | 19 | 12 |
| valid / minor / invalid (my labels) | 0 / 1 / 18 | 0 / 4 / 8 |
| Precision (my labels) | 0.00 (0 of 19) | 0.00 (0 of 12) |
| Precision (judge) | 0.26 (5 of 19) | 0.42 (5 of 12) |
| Pooled recall, F1 (my labels) | not defined | not defined |
| Units with a valid finding | 0 of 36 | 0 of 36 |
| Self-check: drafts / dropped | – | 37 / 25 (1 for lack of context) |
| Latency median / p95 | 8.5 / 27.0 s | 141.4 / 673.3 s |
| LLM calls / tool calls | 36 / 0 | 252 / 275 |
| USD per review (Gemini price) | 0.004 | 0.056 |

Reviews and judge together would cost 3.02 USD at the Gemini price. The real spend was 0.

**By category (my labels, valid / minor / invalid):**

| Category | Baseline | Agent |
|---|---|---|
| authorization | 0 / 0 / 0 | 0 / 0 / 3 |
| transaction | 0 / 0 / 2 | – |
| model-rule | 0 / 0 / 1 | – |
| logic | 0 / 1 / 9 | 0 / 1 / 3 |
| validation | 0 / 0 / 3 | 0 / 0 / 2 |
| error-handling | 0 / 0 / 2 | 0 / 3 / 0 |
| other | 0 / 0 / 1 | – |

All tables, including the judge's and Sonnet's: `docs/metrics_test.md`.

## Hand check: agreement on the 31 judged findings

| | Agree |
|---|---|
| Me vs judge | **18 of 31** |
| Sonnet vs judge | 20 of 31 |
| Me vs Sonnet | 27 of 31 |

| Me ↓ / judge → | valid | minor | invalid |
|---|---|---|---|
| valid | 0 | 0 | 0 |
| minor | 3 | 0 | 2 |
| invalid | 7 | 1 | 18 |

- **Judge vs the human labels:** 10 of the 13 disagreements are the judge calling a finding `valid` that I rated `minor` or `invalid`. The other 3 are `minor` against `invalid`.
- **Sonnet vs me:** all 4 disagreements are `minor` against `invalid`, on one pattern: `[0]` used on a list that is never empty. Neither of us found a valid finding.

## Dev check: seeded defects

| | Baseline | Agent |
|---|---|---|
| Found | 2 of 8 (S4, S7) | 2 of 8 (S7; S8 narrowly) |
| Drafted, dropped by the self-check | – | 1 (S4) |
| Missed | 6 | 5 |

- **Missed by both:** S1, S2, S3, S5 and S6, among them an unchecked redirect target and a mutable default argument.
- **S8 (agent):** found narrowly. The finding names the edge case "a class starting exactly now", not the whole defect, and its fix does not repair it. I decided this label after seeing that it decides the tie.
- **Limits:** I asked Claude Code to write the seeded defects, with knowledge of the project. With 8 units this is an observation, not a measurement.

## Tuning log (dev, 26 units)

| Prompt version | Baseline findings | Agent kept / dropped |
|---|---|---|
| 1 | 35 | 11 / 12 |
| 2 (what is not a finding) | 44 | 11 / 14 |
| 3 (reason first, then decide; frozen) | 13 (12 false, 1 minor) | 7 (6 false, 1 minor) / 10 |

Dev had no known valid defect, so the tuning could only remove false findings. Details are in `notes.md`.

## Failure cases

**1. A false alarm that three LLM steps accepted.** Agent, `I7:app/studio/usecases/class_changes.py`, line 80, high.
- **The finding:** "`cancel_class` allows cancelling a class that has already started", because it passes `started_is_selectable=True`.
- **Why it is false:** the module docstring says a started occurrence is not selectable "(edit)" only. Cancelling is limited by the cancellation window on the next line.
- **Trace:** 8 tool calls, among them `within_cancellation_window`, and 2 more refused over the budget.
- **Self-check:** kept it with "standard business rules for class management", not the docstring, which is outside its ±20-line excerpt.
- **Judge:** rated it `valid`, citing the same docstring lines it misread.

The reviewer, the self-check and the judge are the same model, so their mistakes are correlated.

**2. A true finding dropped for lack of context.** Seeded S4, `backend/push.py` 65-71.
- **The draft was correct:** every status `>= 400` removes the push subscription, although the docstring keeps it unless it is gone, and `GONE_STATUSES` is defined but unused.
- **The self-check dropped it:** "Not enough context: … lines 1-44 of `push.py` are missing". `GONE_STATUSES` is at line 15, outside the excerpt, and the look-up never read the top of the file. The baseline, which sees the whole diff, found it.
- **Fix, not made because the prompts are frozen:** give the self-check the file's top-level definitions.

**3. The judge treats a guess as a fact.** Baseline, `I5:app/studio/database/bookings.py`, line 105, high.
- **The finding:** `create()` allows duplicate registrations of a dancer for a class.
- **The judge:** `valid`, saying the code has "no … database constraint".
- **Me and Sonnet:** `invalid`. The model has the constraint `registration_occ_dancer_uniq`, and the duplicate is checked earlier, under the booking lock.
- **Why it matters:** the judge was not shown the model file, and its own rule says a claim it cannot confirm is `invalid`. It filled the gap with the finding's claim instead. This is the leniency that makes its precision too high.

## Hypothesis

The specification's hypothesis has two parts:
- **"The agent finds more valid defects where context from other files is needed (authorization, transactions, model rules)":** **not shown.** Neither system found a valid defect on the test set. On the seeded units both found 2 of 8.
- **"…and reports fewer invalid findings":** **yes overall** (8 against 18), mainly through the self-check (25 drafts dropped). In the three context-dependent categories it is a tie: 3 invalid each.

## Threats to validity

1. **Pooled recall** counts only defects that one of the systems found. Here that is none, so the test set says nothing about recall. The seeded units suggest both systems miss most real defects (6 of 8).
2. **A judge from the reviewer's model family is lenient.** The hand check measured it: 18 of 31 agreement, and every disagreement but three is a false `valid`. Judge-based precision would be 0.26 and 0.42 instead of 0. For this reason my labels are the main measure.
3. **The hand labels started as Gemini drafts.** I kept all 31, so agreeing was easier than disagreeing (anchoring). Sonnet, which saw no draft and had the whole repository, agrees with me on 27 of 31, and on every question of `valid`.
4. **Scale:** one model, one run per unit, 36 test units, and one application written by coding agents. Its well-documented code leaves few defects to find.

## Reproduce

No key and no model are needed. From `homework/`:

```
reviewgraph eval --cached --units data/units_test.jsonl --test-set --runs data/runs-colab-qwen3.5-9b-think-false-verify-low-p3-test --verdicts data/verdicts-colab-qwen3.5-9b-think-false-verify-low-p3.jsonl --labels data/handcheck.csv data/handcheck_rest.csv
reviewgraph eval --cached --units data/units_seeded.jsonl --runs data/runs-colab-qwen3.5-9b-think-false-verify-low-p3-seeded --verdicts data/verdicts-colab-qwen3.5-9b-think-false-verify-low-p3.jsonl
```

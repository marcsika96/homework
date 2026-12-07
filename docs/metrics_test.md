### Runs

| | baseline | agent |
|---|---|---|
| Units stored | 36 of 36 | 36 of 36 |
| Failed | 0 | 0 |
| Findings reported | 19 | 12 |
| Self-check: drafts / dropped / dropped for lack of context | - | 37 / 25 / 1 |

### Quality

#### Labels: hand

| | baseline | agent |
|---|---|---|
| Judged findings | 19 | 12 |
| valid / minor / invalid | 0 / 1 / 18 | 0 / 4 / 8 |
| Precision | 0.00 (0 of 19) | 0.00 (0 of 12) |
| Minor share | 0.05 (1 of 19) | 0.33 (4 of 12) |
| Distinct valid defects found | 0 of 0 | 0 of 0 |
| Pooled recall | not defined | not defined |
| F1 | not defined | not defined |
| Units with a valid finding | 0.00 (0 of 36) | 0.00 (0 of 36) |

#### Labels: judge

| | baseline | agent |
|---|---|---|
| Judged findings | 19 | 12 |
| valid / minor / invalid | 5 / 1 / 13 | 5 / 0 / 7 |
| Precision | 0.26 (5 of 19) | 0.42 (5 of 12) |
| Minor share | 0.05 (1 of 19) | 0.00 (0 of 12) |
| Distinct valid defects found | 5 of 9 | 5 of 9 |
| Pooled recall | 0.56 (5 of 9) | 0.56 (5 of 9) |
| F1 | 0.36 | 0.48 |
| Units with a valid finding | 0.14 (5 of 36) | 0.14 (5 of 36) |

#### Labels: sonnet

| | baseline | agent |
|---|---|---|
| Judged findings | 19 | 12 |
| valid / minor / invalid | 0 / 0 / 19 | 0 / 1 / 11 |
| Precision | 0.00 (0 of 19) | 0.00 (0 of 12) |
| Minor share | 0.00 (0 of 19) | 0.08 (1 of 12) |
| Distinct valid defects found | 0 of 0 | 0 of 0 |
| Pooled recall | not defined | not defined |
| F1 | not defined | not defined |
| Units with a valid finding | 0.00 (0 of 36) | 0.00 (0 of 36) |

#### Labels: gemini

| | baseline | agent |
|---|---|---|
| Judged findings | 19 | 12 |
| valid / minor / invalid | 0 / 1 / 18 | 0 / 4 / 8 |
| Precision | 0.00 (0 of 19) | 0.00 (0 of 12) |
| Minor share | 0.05 (1 of 19) | 0.33 (4 of 12) |
| Distinct valid defects found | 0 of 0 | 0 of 0 |
| Pooled recall | not defined | not defined |
| F1 | not defined | not defined |
| Units with a valid finding | 0.00 (0 of 36) | 0.00 (0 of 36) |

### By category (labels: hand)

| Category | baseline (v / m / i) | agent (v / m / i) |
|---|---|---|
| authorization | 0 / 0 / 0 | 0 / 0 / 3 |
| error-handling | 0 / 0 / 2 | 0 / 3 / 0 |
| logic | 0 / 1 / 9 | 0 / 1 / 3 |
| model-rule | 0 / 0 / 1 | 0 / 0 / 0 |
| other | 0 / 0 / 1 | 0 / 0 / 0 |
| transaction | 0 / 0 / 2 | 0 / 0 / 0 |
| validation | 0 / 0 / 3 | 0 / 0 / 2 |

### Latency and cost

| | baseline | agent |
|---|---|---|
| Latency median / p95 (s) | 8.5 / 27.0 | 141.4 / 673.3 |
| LLM calls / tool calls (total) | 36 / 0 | 252 / 275 |
| Tokens in / out (total) | 157,545 / 7,977 | 1,616,779 / 214,820 |
| USD per review at the price below | 0.0041 | 0.0561 |

Judge: 31 judgements, 339,104 / 160,402 tokens in / out. Total at gemini-3.8-flash paid-tier prices (0.75 / 3.75 USD per 1M tokens in / out, read 2026-12-07), reviews and judge: 3.02 USD. Real spend: 0 (local model on a free GPU). Latency p95 by the nearest-rank method.

### Agreement on the judged findings

- **hand vs judge:** 0.58 (18 of 31)

  | hand (rows) / judge (columns) | valid | minor | invalid |
  |---|---|---|---|
  | valid | 0 | 0 | 0 |
  | minor | 3 | 0 | 2 |
  | invalid | 7 | 1 | 18 |

- **hand vs sonnet:** 0.87 (27 of 31)
- **hand vs gemini:** 1.00 (31 of 31)
- **judge vs sonnet:** 0.65 (20 of 31)

  | judge (rows) / sonnet (columns) | valid | minor | invalid |
  |---|---|---|---|
  | valid | 0 | 1 | 9 |
  | minor | 0 | 0 | 1 |
  | invalid | 0 | 0 | 20 |

- **judge vs gemini:** 0.58 (18 of 31)

  | judge (rows) / gemini (columns) | valid | minor | invalid |
  |---|---|---|---|
  | valid | 0 | 3 | 7 |
  | minor | 0 | 0 | 1 |
  | invalid | 0 | 2 | 18 |

- **sonnet vs gemini:** 0.87 (27 of 31)


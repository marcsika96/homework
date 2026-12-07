### Runs

| | baseline | agent |
|---|---|---|
| Units stored | 8 of 8 | 8 of 8 |
| Failed | 0 | 0 |
| Findings reported | 8 | 3 |
| Self-check: drafts / dropped / dropped for lack of context | - | 8 / 5 / 1 |

### Quality

#### Labels: judge

| | baseline | agent |
|---|---|---|
| Judged findings | 8 | 3 |
| valid / minor / invalid | 2 / 0 / 6 | 2 / 1 / 0 |
| Precision | 0.25 (2 of 8) | 0.67 (2 of 3) |
| Minor share | 0.00 (0 of 8) | 0.33 (1 of 3) |
| Distinct valid defects found | 2 of 3 | 2 of 3 |
| Pooled recall | 0.67 (2 of 3) | 0.67 (2 of 3) |
| F1 | 0.36 | 0.67 |
| Units with a valid finding | 0.25 (2 of 8) | 0.25 (2 of 8) |

### By category (labels: judge)

| Category | baseline (v / m / i) | agent (v / m / i) |
|---|---|---|
| authorization | 0 / 0 / 1 | 0 / 0 / 0 |
| error-handling | 0 / 0 / 1 | 0 / 0 / 0 |
| logic | 1 / 0 / 2 | 1 / 1 / 0 |
| transaction | 1 / 0 / 0 | 1 / 0 / 0 |
| validation | 0 / 0 / 2 | 0 / 0 / 0 |

### Latency and cost

| | baseline | agent |
|---|---|---|
| Latency median / p95 (s) | 13.1 / 207.6 | 389.5 / 622.0 |
| LLM calls / tool calls (total) | 8 / 0 | 56 / 62 |
| Tokens in / out (total) | 34,665 / 2,085 | 411,253 / 64,516 |
| USD per review at the price below | 0.0042 | 0.0688 |

Judge: 11 judgements, 78,145 / 26,173 tokens in / out. Total at gemini-3.8-flash paid-tier prices (0.75 / 3.75 USD per 1M tokens in / out, read 2026-12-07), reviews and judge: 0.74 USD. Real spend: 0 (local model on a free GPU). Latency p95 by the nearest-rank method.

### Seeded defects (dev, one known defect per unit)

| Outcome | baseline | agent |
|---|---|---|
| found | 2 | 2 |
| dropped | 0 | 1 |
| missed | 6 | 5 |
| open | 0 | 0 |


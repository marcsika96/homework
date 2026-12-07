# Metrics smoke-test sample

Three test units (`I8:app/studio/system/transactions.py`, `I7:app/studio/system/evaluations.py`,
`I5:app/studio/system/background.py`) copied unchanged from the stored test runs
(`data/runs-colab-qwen3.5-9b-think-false-verify-low-p3-test/`), with the judge's verdicts of
their findings and their rows of the hand-check sheets. Used by `tests/test_metrics.py` to run
`reviewgraph eval --cached` without a key or a model (Exercise 6.5 checkpoint).

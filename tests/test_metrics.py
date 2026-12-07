"""The metrics of 6.5 on hand-made examples, and `eval --cached` on a three-unit sample."""

from collections import Counter
from pathlib import Path

import pytest

from reviewgraph import cli
from reviewgraph.evaluation.metrics import (
    JudgedFinding,
    agreement,
    by_category,
    cost_usd,
    f1,
    latency_summary,
    merge_defects,
    percentile_nearest_rank,
    pooled_recall,
    precision,
    self_check_summary,
    sheet_labels,
    units_with_valid_finding,
)
from reviewgraph.schemas import Check, Finding, ReviewResult, RunStats

SAMPLE = Path(__file__).parent / "data" / "metrics_sample"


def judged(line_start: int, line_end: int, label: str = "valid", system: str = "baseline",
           category: str = "logic", unit_id: str = "I4:a.py") -> JudgedFinding:
    finding = Finding(file="a.py", line_start=line_start, line_end=line_end, category=category, severity="high",
                      explanation=f"Lines {line_start}-{line_end}.", fix="Fix it.")
    return JudgedFinding(f"{unit_id}|{system}|{line_start}", unit_id, system, finding, label)


def test_close_findings_in_one_file_and_category_are_one_defect():
    # The plan's example: 10-12, 14-15 and 40 give two defects.
    defects = merge_defects([judged(10, 12), judged(14, 15, system="agent"), judged(40, 40)])

    assert [(d.line_start, d.line_end) for d in defects] == [(10, 15), (40, 40)]
    assert defects[0].systems == {"baseline", "agent"}
    assert defects[1].systems == {"baseline"}


def test_another_category_or_unit_is_another_defect():
    defects = merge_defects([judged(10, 12), judged(11, 11, category="transaction"), judged(10, 12, unit_id="I5:a.py")])

    assert len(defects) == 3


def test_precision_counts_minor_findings_in_the_denominator_and_survives_no_findings():
    assert precision([judged(1, 1), judged(2, 2, "minor"), judged(3, 3, "invalid"), judged(4, 4, "invalid")]) == 0.25
    assert precision([]) == 0.0


def test_recall_and_f1_are_not_defined_without_valid_defects():
    assert pooled_recall([], "agent") is None
    assert f1(0.0, None) is None
    assert f1(0.0, 0.0) == 0.0


def test_pooled_recall_and_f1():
    defects = merge_defects([judged(10, 10), judged(40, 40, system="agent"), judged(80, 80, system="agent")])

    assert pooled_recall(defects, "baseline") == pytest.approx(1 / 3)
    assert pooled_recall(defects, "agent") == pytest.approx(2 / 3)
    assert f1(0.5, 0.5) == pytest.approx(0.5)


def test_units_with_a_valid_finding_count_each_unit_once():
    items = [judged(1, 1), judged(9, 9), judged(1, 1, unit_id="I5:b.py"), judged(1, 1, "invalid", unit_id="I6:c.py")]

    assert units_with_valid_finding(items, "baseline") == 2


def test_by_category():
    table = by_category([judged(1, 1), judged(2, 2, "invalid"), judged(3, 3, "minor", system="agent", category="transaction")])

    assert table["logic"]["baseline"] == Counter({"valid": 1, "invalid": 1})
    assert table["transaction"]["agent"] == Counter({"minor": 1})


def test_latency_median_and_nearest_rank_p95():
    results = [ReviewResult(unit_id=str(i), system="baseline", model="m", stats=RunStats(latency_s=i)) for i in range(1, 21)]

    summary = latency_summary(results)

    assert summary == {"n": 20, "median": 10.5, "p95": 19}     # ceil(0.95 * 20) = 19th value
    assert percentile_nearest_rank([5.0], 0.95) == 5.0
    assert latency_summary([]) == {"n": 0, "median": 0.0, "p95": 0.0}


def test_cost_of_a_million_tokens_each_way():
    assert cost_usd(1_000_000, 1_000_000, 0.75, 3.75) == pytest.approx(4.5)


def test_agreement_counts_only_findings_both_sources_label():
    first = {"a": "valid", "b": "invalid", "c": "minor"}
    second = {"a": "invalid", "b": "invalid"}

    agree, both, table = agreement(first, second, ["a", "b", "c", "d"])

    assert (agree, both) == (1, 2)
    assert table == Counter({("valid", "invalid"): 1, ("invalid", "invalid"): 1})


def test_self_check_summary_counts_drops_for_lack_of_context():
    finding = judged(1, 1).finding
    result = ReviewResult(unit_id="u", system="agent", model="m", checks=[
        Check(finding=finding, supported=True, reason="Line 1 does it."),
        Check(finding=finding, supported=False, reason="Not enough context: the helper is not shown."),
        Check(finding=finding, supported=False, reason="The docstring says so."),
    ])

    assert self_check_summary([result]) == {"drafts": 3, "dropped": 2, "not_enough_context": 1}


def test_a_sheet_with_an_unknown_label_is_refused(tmp_path):
    sheet = tmp_path / "sheet.csv"
    sheet.write_text("finding_id,my_label\nabc,valid\ndef,maybe\n", encoding="utf-8")

    with pytest.raises(ValueError, match="maybe"):
        sheet_labels([sheet], "my_label")


def test_eval_cached_prints_the_metrics_without_a_key_or_a_model(tmp_path, monkeypatch, capsys):
    # The checkpoint of 6.5: no key, no Ollama; three real test units.
    def fail():
        raise AssertionError("A model was created.")

    monkeypatch.setattr(cli, "get_chat_model", fail)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    report = tmp_path / "metrics.md"

    exit_code = cli.main(["eval", "--cached", "--test-set",
                          "--units", str(SAMPLE / "units.jsonl"), "--runs", str(SAMPLE / "runs"),
                          "--verdicts", str(SAMPLE / "verdicts.jsonl"), "--labels", str(SAMPLE / "handcheck.csv"),
                          "--report", str(report)])

    output = capsys.readouterr().out
    assert exit_code == cli.EXIT_OK
    assert "#### Labels: hand" in output and "#### Labels: judge" in output
    # By my labels no finding of the three units is valid; the judge calls 2 of 3 and 2 of 4 valid.
    assert "| Precision | 0.00 (0 of 3) | 0.00 (0 of 4) |" in output
    assert "| Precision | 0.67 (2 of 3) | 0.50 (2 of 4) |" in output
    assert "**hand vs judge:**" in output
    assert "Latency median / p95" in output
    assert report.read_text(encoding="utf-8").startswith("### Runs")

"""The hand-check sample of 6.4: hand-built runs, no model, no network."""

import csv
import random

import pytest

from reviewgraph.evaluation.handcheck import (
    SHEET_COLUMNS,
    HandcheckItem,
    read_sheet,
    remaining_for_handcheck,
    sample_for_handcheck,
    spread_over_categories,
    write_reading_copy,
    write_sheet,
)
from reviewgraph.evaluation.judge import finding_id
from reviewgraph.evaluation.runner import RunRecord, record_path, save_record
from reviewgraph.gitrepo import GitRepo
from reviewgraph.schemas import Finding, ReviewResult, Unit

VIEWS = "app/studio/views.py"


def make_finding(line: int, category: str = "logic", severity: str = "high") -> Finding:
    return Finding(file=VIEWS, line_start=line, line_end=line + 1, category=category, severity=severity,
                   explanation=f"Line {line} is wrong.", fix=f"Change line {line}.")


def make_unit(number: int, commit: str = "a" * 40) -> Unit:
    return Unit(id=f"I4:{VIEWS}#{number}", increment="I4", commit=commit, path=VIEWS, added_lines=20, split="test")


def store_run(runs_dir, unit: Unit, system: str, findings: list[Finding]) -> None:
    result = ReviewResult(unit_id=unit.id, system=system, model="test-model", findings=findings)
    record = RunRecord(result=result, prompt_version="3", max_tool_calls=None, code_version="abc",
                       timestamp="2026-12-07T00:00:00+00:00")
    save_record(record_path(runs_dir, system, unit.id), record)


@pytest.fixture
def runs(tmp_path):
    """Six units: the baseline has two judged findings per unit (12), the agent one (6)."""
    runs_dir = tmp_path / "runs"
    units = [make_unit(number) for number in range(6)]
    categories = ["logic", "authorization", "validation"]
    for number, unit in enumerate(units):
        store_run(runs_dir, unit, "baseline", [make_finding(10, categories[number % 3]),
                                               make_finding(20, "transaction", "medium"),
                                               make_finding(30, "logic", "low")])      # low: never judged
        store_run(runs_dir, unit, "agent", [make_finding(40, categories[number % 3])])
    return units, runs_dir


def test_takes_per_system_findings_from_the_judged_ones_only(runs):
    units, runs_dir = runs

    sample = sample_for_handcheck(units, ["baseline", "agent"], runs_dir, per_system=4)

    assert [item.system for item in sample].count("baseline") == 4
    assert [item.system for item in sample].count("agent") == 4
    assert all(item.finding.severity in ("high", "medium") for item in sample)


def test_a_system_with_fewer_findings_gives_all_of_them(runs):
    units, runs_dir = runs

    sample = sample_for_handcheck(units, ["agent"], runs_dir, per_system=10)

    assert len(sample) == 6


def test_the_same_seed_gives_the_same_sample(runs):
    units, runs_dir = runs

    first = sample_for_handcheck(units, ["baseline", "agent"], runs_dir, per_system=4, seed=7)
    second = sample_for_handcheck(units, ["baseline", "agent"], runs_dir, per_system=4, seed=7)

    assert [item.id for item in first] == [item.id for item in second]


def test_the_sample_is_spread_over_the_categories():
    unit = make_unit(0)
    items = [HandcheckItem(unit, "baseline", make_finding(line, "logic")) for line in range(10)]
    items += [HandcheckItem(unit, "baseline", make_finding(100 + line, "transaction")) for line in range(2)]

    chosen = spread_over_categories(items, 4, random.Random(1))

    # Without the spreading, 10 of 12 being "logic" would usually fill the sample.
    assert sorted(item.finding.category for item in chosen) == ["logic", "logic", "transaction", "transaction"]


def test_the_sheet_shows_neither_the_system_nor_a_label(runs, tmp_path):
    units, runs_dir = runs
    sample = sample_for_handcheck(units, ["baseline", "agent"], runs_dir, per_system=4)
    sheet = tmp_path / "handcheck.csv"

    write_sheet(sample, sheet)

    text = sheet.read_text(encoding="utf-8")
    assert "baseline" not in text and "agent" not in text
    with open(sheet, encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert list(rows[0]) == SHEET_COLUMNS
    assert all(row["my_label"] == "" and row["my_reason"] == "" for row in rows)
    # The id is the judge's key, so the labels can be matched with the verdicts later.
    assert rows[0]["finding_id"] == finding_id(sample[0].unit.id, sample[0].system, sample[0].finding)
    assert rows[0]["lines"] == f"{sample[0].finding.line_start}-{sample[0].finding.line_end}"


def test_read_sheet_refuses_an_unknown_label(runs, tmp_path):
    units, runs_dir = runs
    sheet = tmp_path / "handcheck.csv"
    write_sheet(sample_for_handcheck(units, ["agent"], runs_dir, per_system=2), sheet)
    rows = read_sheet(sheet)
    rows[0]["my_label"] = "valid"
    rows[1]["my_label"] = "maybe"
    with open(sheet, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=SHEET_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    with pytest.raises(ValueError, match="maybe"):
        read_sheet(sheet)


def test_the_reading_copy_has_the_diff_and_the_files(tiny_repo, tmp_path):
    unit = Unit(id=f"I1:{VIEWS}", increment="I1", commit=tiny_repo.second_sha, path=VIEWS, added_lines=20, split="test")
    item = HandcheckItem(unit, "agent", make_finding(3))

    reading = write_reading_copy([item], GitRepo(tiny_repo.path), tmp_path / "out")

    text = reading.read_text(encoding="utf-8")
    sha7 = tiny_repo.second_sha[:7]
    assert item.id in text and "Line 3 is wrong." in text
    assert "    1 + " in text                                    # the diff with new-file line numbers
    assert "agent" not in text.split("\n## 1.")[1]               # the finding's part does not name the system
    assert (tmp_path / "out" / "files" / sha7 / VIEWS).exists()
    assert (tmp_path / "out" / "files" / sha7 / "AGENTS.md").exists()


def test_the_rest_is_every_judged_finding_not_yet_labelled(runs):
    units, runs_dir = runs
    sample = sample_for_handcheck(units, ["baseline", "agent"], runs_dir, per_system=4)

    rest = remaining_for_handcheck(units, ["baseline", "agent"], {item.id for item in sample}, runs_dir)

    assert len(sample) + len(rest) == 12 + 6                 # all judged findings of both systems
    assert not {item.id for item in sample} & {item.id for item in rest}

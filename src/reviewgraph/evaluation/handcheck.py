"""The blind hand check of Exercise 6.4: a sample of the judged test findings, labelled by me.

The sample is drawn from the findings the judge rates (`select_for_judging`), so
every hand label has a verdict to compare with. The sheet and the reading copy
show neither the system nor a verdict: the finding id is a hash, and the two
systems' findings are mixed in one shuffled order. The filled sheet is committed
before the judge's test verdicts are put into the repository; that commit order
is the evidence that the hand check was blind.
"""

import csv
import random
from dataclasses import dataclass
from pathlib import Path

from reviewgraph.evaluation.judge import finding_id, select_for_judging
from reviewgraph.evaluation.runner import RUNS_DIR, load_records
from reviewgraph.gitrepo import GitRepo
from reviewgraph.prompts import render_diff
from reviewgraph.schemas import Finding, Unit

# A fixed seed: the same runs always give the same sample.
HANDCHECK_SEED = 2026
SHEET_COLUMNS = ["finding_id", "unit_id", "commit", "file", "lines", "category", "severity",
                 "explanation", "fix", "my_label", "my_reason"]
LABELS = ("valid", "minor", "invalid")


@dataclass
class HandcheckItem:
    unit: Unit
    system: str            # used only for counting; never written to the sheet
    finding: Finding

    @property
    def id(self) -> str:
        return finding_id(self.unit.id, self.system, self.finding)


def spread_over_categories(items: list[HandcheckItem], n: int, rng: random.Random) -> list[HandcheckItem]:
    """Take `n` items, one category after the other, so no category fills the sample alone.

    The order of the categories and the order inside each category are shuffled,
    so which findings are taken depends only on the seed.
    """
    by_category: dict[str, list[HandcheckItem]] = {}
    for item in items:
        by_category.setdefault(item.finding.category, []).append(item)
    categories = sorted(by_category)
    rng.shuffle(categories)
    for category in categories:
        rng.shuffle(by_category[category])

    chosen = []
    while len(chosen) < n and any(by_category.values()):
        for category in categories:
            if by_category[category] and len(chosen) < n:
                chosen.append(by_category[category].pop(0))
    return chosen


def sample_for_handcheck(
    units: list[Unit],
    systems: list[str],
    runs_dir: Path = RUNS_DIR,
    per_system: int = 10,
    seed: int = HANDCHECK_SEED,
) -> list[HandcheckItem]:
    """`per_system` judged findings of each system, spread over categories, in one shuffled order.

    A system with fewer judged findings gives all of them.
    """
    rng = random.Random(seed)
    units_by_id = {unit.id: unit for unit in units}
    sample = []
    for system in systems:
        pool = [
            HandcheckItem(units_by_id[record.result.unit_id], system, finding)
            for record in load_records(units, system, runs_dir)
            for finding in select_for_judging(record.result)
        ]
        sample += spread_over_categories(pool, per_system, rng)
    # Mixed, so the position in the sheet does not tell the system.
    rng.shuffle(sample)
    return sample


def remaining_for_handcheck(
    units: list[Unit],
    systems: list[str],
    done_ids: set[str],
    runs_dir: Path = RUNS_DIR,
    seed: int = HANDCHECK_SEED,
) -> list[HandcheckItem]:
    """Every judged finding whose id is not in `done_ids`, in one shuffled order.

    Used after the sample, when the judge turned out to disagree with the hand
    check, so that every judged test finding gets a hand label (decision of 2026-12-07).
    """
    units_by_id = {unit.id: unit for unit in units}
    rest = [
        HandcheckItem(units_by_id[record.result.unit_id], system, finding)
        for system in systems
        for record in load_records(units, system, runs_dir)
        for finding in select_for_judging(record.result)
    ]
    rest = [item for item in rest if item.id not in done_ids]
    random.Random(seed).shuffle(rest)
    return rest


def lines_text(finding: Finding) -> str:
    if finding.line_start == finding.line_end:
        return str(finding.line_start)
    return f"{finding.line_start}-{finding.line_end}"


def write_sheet(items: list[HandcheckItem], path: Path) -> None:
    """The CSV to fill in: one row per finding, `my_label` and `my_reason` empty."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=SHEET_COLUMNS)
        writer.writeheader()
        for item in items:
            finding = item.finding
            writer.writerow({
                "finding_id": item.id,
                "unit_id": item.unit.id,
                "commit": item.unit.commit,
                "file": finding.file,
                "lines": lines_text(finding),
                "category": finding.category,
                "severity": finding.severity,
                "explanation": finding.explanation,
                "fix": finding.fix,
                "my_label": "",
                "my_reason": "",
            })


def read_sheet(path: Path) -> list[dict]:
    """The rows of a filled sheet. Raises ValueError for a label that is not valid, minor or invalid."""
    with open(path, encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        label = row["my_label"].strip()
        if label and label not in LABELS:
            raise ValueError(f"{row['finding_id']}: label {label!r} is not one of {', '.join(LABELS)}")
    return rows


READING_HEADER = """\
# Hand check (Exercise 6.4)

{count} findings of the test runs, in the order of `data/handcheck.csv`. The system \
and the judge's verdict are not shown. Write your label and a one-sentence reason into \
the columns `my_label` and `my_reason` of the CSV, then commit it before the verdicts \
are put into `data/`.

The labels are the judge's (`JUDGE_SYSTEM_PROMPT`):

- **valid**: a real defect that changes the behaviour of the application, or breaks a \
rule of AGENTS.md or of the data model; at the named lines, in the changed code or \
caused by it.
- **minor**: what the finding says is true, but it does not matter: style, naming, a \
possible improvement, or a risk that cannot happen in this code.
- **invalid**: the finding is wrong: the code does not do what it claims, the lines do \
not contain it, it rests on a guess, the docstring or the rules say the behaviour is \
intended or handled elsewhere, or the defect is in code the commit did not touch.

A wrong category, severity or fix does not change the label. A finding whose core is \
true but whose claimed consequence does not happen is **minor** (decision of 2026-12-02).

Each finding links to the whole file and to AGENTS.md at the reviewed commit. You may \
look at other files of the repository; when your label depends on one, name it in the reason.
"""


def write_reading_copy(items: list[HandcheckItem], repo: GitRepo, out_dir: Path) -> Path:
    """A Markdown file with each finding and its diff, plus the whole files and AGENTS.md
    at each reviewed commit, for reading while filling in the sheet. Returns the Markdown path."""
    out_dir = Path(out_dir)
    parts = [READING_HEADER.format(count=len(items))]
    for number, item in enumerate(items, start=1):
        unit, finding = item.unit, item.finding
        sha7 = unit.commit[:7]
        file_copy = out_dir / "files" / sha7 / unit.path
        rules_copy = out_dir / "files" / sha7 / "AGENTS.md"
        for path, source in ((file_copy, unit.path), (rules_copy, "AGENTS.md")):
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(repo.read(unit.commit, source), encoding="utf-8")
        parts.append(
            f"## {number}. `{item.id}`: {unit.id}, lines {lines_text(finding)}\n\n"
            f"Commit `{sha7}`, category **{finding.category}**, severity {finding.severity}. "
            f"[Whole file](files/{sha7}/{unit.path}) · [AGENTS.md](files/{sha7}/AGENTS.md)\n\n"
            f"**Explanation:** {finding.explanation}\n\n"
            f"**Fix:** {finding.fix}\n\n"
            f"```text\n{render_diff(repo, unit.commit, unit.path)}\n```\n"
        )
    reading = out_dir / "handcheck.md"
    reading.write_text("\n".join(parts), encoding="utf-8")
    return reading

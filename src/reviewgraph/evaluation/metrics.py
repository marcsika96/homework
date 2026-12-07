"""The metrics of Exercise 6.5, computed from the stored runs, verdicts and hand labels.

A label source maps a finding id to "valid", "minor" or "invalid". There are
several: my hand labels and the second LLM rater (columns of the hand-check
sheets) and the judge (verdicts.jsonl). Since 2026-12-07 my hand labels are the
main measure and the judge's are reported next to them, because the judge failed
the hand check (decision of that day in notes.md).

Formulas (specification, decisions of 2026-11-24):
- precision = valid / judged findings, minor counted in the denominator;
- a defect is a group of valid findings in the same unit (one file at one commit)
  and category whose line ranges, widened by 3 lines, overlap;
- pooled recall = distinct valid defects a system found / all distinct valid
  defects found by either system; not defined when there are none;
- F1 = 2PR / (P + R); not defined when recall is not;
- latency: median, and p95 by the nearest-rank method (the value at position
  ceil(0.95 * n) of the sorted list), so it is always a measured review.
"""

import csv
import json
import math
import statistics
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from reviewgraph.evaluation.judge import VerdictRecord, finding_id, select_for_judging
from reviewgraph.evaluation.runner import RunRecord
from reviewgraph.schemas import Finding, ReviewResult

LABELS = ("valid", "minor", "invalid")
SYSTEMS = ("baseline", "agent")
NOT_ENOUGH_CONTEXT = "Not enough context"

# Token prices of the Gemini API, paid tier ("Standard"), USD per 1M tokens, read on
# 2026-12-07 from https://ai.google.dev/gemini-api/docs/pricing. The specification's
# model, gemini-3.5-flash, is no longer listed there; gemini-3.8-flash is the current
# Flash model. These prices hold through 2026-12-31 (from 2027-01-01: 1.50 and 7.50).
# Output includes thinking tokens. The runs used qwen3.5:9b on a free Colab GPU, so the
# real spend was 0; the price shows what the same tokens would cost on Gemini.
PRICE_MODEL = "gemini-3.8-flash"
PRICE_DATE = "2026-12-07"
PRICE_IN_PER_MTOK = 0.75
PRICE_OUT_PER_MTOK = 3.75


@dataclass
class JudgedFinding:
    id: str
    unit_id: str
    system: str
    finding: Finding
    label: str


@dataclass
class Defect:
    unit_id: str
    category: str
    line_start: int
    line_end: int
    systems: set[str] = field(default_factory=set)
    finding_ids: list[str] = field(default_factory=list)


# --- Label sources ------------------------------------------------------------


def judge_labels(verdicts: dict[str, VerdictRecord]) -> dict[str, str]:
    return {identifier: record.verdict.label for identifier, record in verdicts.items()}


def sheet_labels(paths: list[Path], column: str) -> dict[str, str]:
    """The labels of one column of the hand-check sheets; rows without a label are left out."""
    labels = {}
    for path in paths:
        with open(path, encoding="utf-8", newline="") as file:
            for row in csv.DictReader(file):
                label = (row.get(column) or "").strip()
                if label:
                    if label not in LABELS:
                        raise ValueError(f"{path}: {row['finding_id']}: {column} {label!r} is not one of {', '.join(LABELS)}")
                    labels[row["finding_id"]] = label
    return labels


def judged_findings(records: dict[str, list[RunRecord]], labels: dict[str, str]) -> tuple[list[JudgedFinding], int]:
    """The findings chosen for the judge that have a label in `labels`, and how many have none."""
    judged, unlabelled = [], 0
    for system, system_records in records.items():
        for record in system_records:
            for finding in select_for_judging(record.result):
                identifier = finding_id(record.result.unit_id, system, finding)
                if identifier in labels:
                    judged.append(JudgedFinding(identifier, record.result.unit_id, system, finding, labels[identifier]))
                else:
                    unlabelled += 1
    return judged, unlabelled


# --- The metrics --------------------------------------------------------------


def merge_defects(valid: list[JudgedFinding], slack: int = 3) -> list[Defect]:
    """Group valid findings with the same unit and category whose line ranges, widened by
    `slack` lines, overlap. One group is one defect; it remembers which systems found it."""
    defects: list[Defect] = []
    ordered = sorted(valid, key=lambda item: (item.unit_id, item.finding.category, item.finding.line_start))
    for item in ordered:
        last = defects[-1] if defects else None
        if (last and last.unit_id == item.unit_id and last.category == item.finding.category
                and item.finding.line_start - slack <= last.line_end + slack):
            last.line_end = max(last.line_end, item.finding.line_end)
        else:
            last = Defect(item.unit_id, item.finding.category, item.finding.line_start, item.finding.line_end)
            defects.append(last)
        last.systems.add(item.system)
        last.finding_ids.append(item.id)
    return defects


def precision(judged: list[JudgedFinding]) -> float:
    """valid / judged findings; 0 when nothing was judged."""
    if not judged:
        return 0.0
    return sum(item.label == "valid" for item in judged) / len(judged)


def pooled_recall(defects: list[Defect], system: str) -> float | None:
    """Distinct defects the system found / all distinct defects; None (not defined) when there are none."""
    if not defects:
        return None
    return sum(system in defect.systems for defect in defects) / len(defects)


def f1(p: float, r: float | None) -> float | None:
    if r is None:
        return None
    if p + r == 0:
        return 0.0
    return 2 * p * r / (p + r)


def units_with_valid_finding(judged: list[JudgedFinding], system: str) -> int:
    return len({item.unit_id for item in judged if item.system == system and item.label == "valid"})


def by_category(judged: list[JudgedFinding]) -> dict[str, dict[str, Counter]]:
    """category -> system -> Counter of labels."""
    table: dict[str, dict[str, Counter]] = {}
    for item in judged:
        table.setdefault(item.finding.category, {system: Counter() for system in SYSTEMS})[item.system][item.label] += 1
    return dict(sorted(table.items()))


def percentile_nearest_rank(values: list[float], q: float) -> float:
    ordered = sorted(values)
    return ordered[max(1, math.ceil(q * len(ordered))) - 1]


def latency_summary(results: list[ReviewResult]) -> dict:
    """Median and p95 (nearest rank) of latency_s; zeros when there are no results."""
    values = [result.stats.latency_s for result in results]
    if not values:
        return {"n": 0, "median": 0.0, "p95": 0.0}
    return {"n": len(values), "median": statistics.median(values), "p95": percentile_nearest_rank(values, 0.95)}


def usage_totals(results: list[ReviewResult]) -> dict:
    return {
        "llm_calls": sum(result.stats.llm_calls for result in results),
        "tool_calls": sum(result.stats.tool_calls for result in results),
        "input_tokens": sum(result.stats.input_tokens for result in results),
        "output_tokens": sum(result.stats.output_tokens for result in results),
    }


def cost_usd(input_tokens: int, output_tokens: int,
             price_in_per_mtok: float = PRICE_IN_PER_MTOK, price_out_per_mtok: float = PRICE_OUT_PER_MTOK) -> float:
    return input_tokens / 1e6 * price_in_per_mtok + output_tokens / 1e6 * price_out_per_mtok


def agreement(first: dict[str, str], second: dict[str, str], ids: list[str]) -> tuple[int, int, Counter]:
    """How many of `ids` both sources label the same, out of those both label, and the 3x3 table."""
    both = [identifier for identifier in ids if identifier in first and identifier in second]
    table = Counter((first[identifier], second[identifier]) for identifier in both)
    return sum(first[identifier] == second[identifier] for identifier in both), len(both), table


def self_check_summary(results: list[ReviewResult]) -> dict:
    """What the agent's self-check did: drafts, dropped, and drops for lack of context."""
    dropped = [check for result in results for check in result.checks if not check.supported]
    return {
        "drafts": sum(len(result.checks) for result in results),
        "dropped": len(dropped),
        "not_enough_context": sum(check.reason.strip().startswith(NOT_ENOUGH_CONTEXT) for check in dropped),
    }


# --- Seeded defects -------------------------------------------------------------

SEEDED_OUTCOMES = ("found", "dropped", "missed", "open")


def load_seeded_outcomes(path: Path) -> dict[str, dict[str, str]]:
    """data/seeded/found.json: per seeded defect and system whether it was found (by hand,
    see "Seeded dev run" in notes.md): found (kept), dropped (drafted, removed by the
    self-check), missed, or open (a kept finding at the defect whose label is not decided)."""
    outcomes = json.loads(Path(path).read_text(encoding="utf-8"))
    for defect, by_system in outcomes.items():
        for system, outcome in by_system.items():
            if outcome not in SEEDED_OUTCOMES:
                raise ValueError(f"{path}: {defect} {system}: {outcome!r} is not one of {', '.join(SEEDED_OUTCOMES)}")
    return outcomes


# --- Markdown -------------------------------------------------------------------


def ratio(count: int, total: int) -> str:
    """"0.26 (5 of 19)": the counts are always shown next to the ratio."""
    if total == 0:
        return "n/a (0 of 0)"
    return f"{count / total:.2f} ({count} of {total})"


def optional(value: float | None) -> str:
    return "not defined" if value is None else f"{value:.2f}"


def quality_table(source_name: str, judged: list[JudgedFinding], unit_count: int) -> list[str]:
    valid = [item for item in judged if item.label == "valid"]
    defects = merge_defects(valid)
    lines = [
        f"#### {source_name}",
        "",
        "| | " + " | ".join(SYSTEMS) + " |",
        "|---|" + "---|" * len(SYSTEMS),
    ]
    rows = {name: [] for name in ("Judged findings", "valid / minor / invalid", "Precision", "Minor share",
                                  "Distinct valid defects found", "Pooled recall", "F1", "Units with a valid finding")}
    for system in SYSTEMS:
        mine = [item for item in judged if item.system == system]
        counts = Counter(item.label for item in mine)
        p = precision(mine)
        r = pooled_recall(defects, system)
        rows["Judged findings"].append(str(len(mine)))
        rows["valid / minor / invalid"].append(" / ".join(str(counts[label]) for label in LABELS))
        rows["Precision"].append(ratio(counts["valid"], len(mine)))
        rows["Minor share"].append(ratio(counts["minor"], len(mine)))
        rows["Distinct valid defects found"].append(f"{sum(system in d.systems for d in defects)} of {len(defects)}")
        rows["Pooled recall"].append(optional(r) if r is None else ratio(sum(system in d.systems for d in defects), len(defects)))
        rows["F1"].append(optional(f1(p, r)))
        rows["Units with a valid finding"].append(ratio(units_with_valid_finding(judged, system), unit_count))
    lines += [f"| {name} | " + " | ".join(values) + " |" for name, values in rows.items()]
    return lines + [""]


def category_table(judged: list[JudgedFinding]) -> list[str]:
    lines = ["| Category | " + " | ".join(f"{system} (v / m / i)" for system in SYSTEMS) + " |",
             "|---|" + "---|" * len(SYSTEMS)]
    for category, by_system in by_category(judged).items():
        cells = [" / ".join(str(by_system[system][label]) for label in LABELS) for system in SYSTEMS]
        lines.append(f"| {category} | " + " | ".join(cells) + " |")
    return lines + [""]


def agreement_lines(name: str, first: dict, second: dict, ids: list[str], with_table: bool) -> list[str]:
    agree, both, table = agreement(first, second, ids)
    lines = [f"- **{name}:** {ratio(agree, both)}"]
    if with_table and both:
        rows_name, columns_name = name.split(" vs ")
        lines += ["", f"  | {rows_name} (rows) / {columns_name} (columns) | " + " | ".join(LABELS) + " |",
                  "  |---|" + "---|" * len(LABELS)]
        lines += [f"  | {a} | " + " | ".join(str(table[(a, b)]) for b in LABELS) + " |" for a in LABELS]
        lines.append("")
    return lines


def render_metrics(
    units_count: int,
    records: dict[str, list[RunRecord]],
    sources: dict[str, dict[str, str]],
    verdicts: dict[str, VerdictRecord],
    seeded: dict[str, dict[str, str]] | None = None,
) -> str:
    """All tables as Markdown. `sources` maps a name ("hand", "judge", ...) to its labels;
    the first source is the main measure."""
    results = {system: [record.result for record in records.get(system, [])] for system in SYSTEMS}
    out = ["### Runs", "",
           "| | " + " | ".join(SYSTEMS) + " |", "|---|" + "---|" * len(SYSTEMS)]
    out.append("| Units stored | " + " | ".join(f"{len(results[s])} of {units_count}" for s in SYSTEMS) + " |")
    out.append("| Failed | " + " | ".join(str(sum(1 for r in results[s] if r.error)) for s in SYSTEMS) + " |")
    out.append("| Findings reported | " + " | ".join(str(sum(len(r.findings) for r in results[s])) for s in SYSTEMS) + " |")
    check = self_check_summary(results["agent"])
    out.append(f"| Self-check: drafts / dropped / dropped for lack of context | - | "
               f"{check['drafts']} / {check['dropped']} / {check['not_enough_context']} |")
    out.append("")

    all_ids = []
    for system in SYSTEMS:
        for record in records.get(system, []):
            all_ids += [finding_id(record.result.unit_id, system, f) for f in select_for_judging(record.result)]

    out += ["### Quality", ""]
    for name, labels in sources.items():
        judged, unlabelled = judged_findings(records, labels)
        if not judged:
            continue
        out += quality_table(f"Labels: {name}" + (f" ({unlabelled} chosen findings without a label)" if unlabelled else ""),
                             judged, units_count)
    main_name, main_labels = next(iter(sources.items()))
    main_judged, _ = judged_findings(records, main_labels)
    if main_judged:
        out += [f"### By category (labels: {main_name})", ""] + category_table(main_judged)

    out += ["### Latency and cost", "",
            "| | " + " | ".join(SYSTEMS) + " |", "|---|" + "---|" * len(SYSTEMS)]
    latency = {s: latency_summary(results[s]) for s in SYSTEMS}
    usage = {s: usage_totals(results[s]) for s in SYSTEMS}
    out.append("| Latency median / p95 (s) | " + " | ".join(f"{latency[s]['median']:.1f} / {latency[s]['p95']:.1f}" for s in SYSTEMS) + " |")
    out.append("| LLM calls / tool calls (total) | " + " | ".join(f"{usage[s]['llm_calls']} / {usage[s]['tool_calls']}" for s in SYSTEMS) + " |")
    out.append("| Tokens in / out (total) | " + " | ".join(f"{usage[s]['input_tokens']:,} / {usage[s]['output_tokens']:,}" for s in SYSTEMS) + " |")
    out.append("| USD per review at the price below | " + " | ".join(
        f"{cost_usd(usage[s]['input_tokens'], usage[s]['output_tokens']) / max(1, len(results[s])):.4f}" for s in SYSTEMS) + " |")
    judge_records = [verdicts[i] for i in all_ids if i in verdicts]
    judge_in = sum(record.input_tokens for record in judge_records)
    judge_out = sum(record.output_tokens for record in judge_records)
    total = sum(cost_usd(usage[s]["input_tokens"], usage[s]["output_tokens"]) for s in SYSTEMS) + cost_usd(judge_in, judge_out)
    out += ["",
            f"Judge: {len(judge_records)} judgements, {judge_in:,} / {judge_out:,} tokens in / out. "
            f"Total at {PRICE_MODEL} paid-tier prices ({PRICE_IN_PER_MTOK} / {PRICE_OUT_PER_MTOK} USD per 1M tokens in / out, "
            f"read {PRICE_DATE}), reviews and judge: {total:.2f} USD. Real spend: 0 (local model on a free GPU). "
            "Latency p95 by the nearest-rank method.", ""]

    names = list(sources)
    if len(names) > 1:
        out += ["### Agreement on the judged findings", ""]
        for i, first in enumerate(names):
            for second in names[i + 1:]:
                out += agreement_lines(f"{first} vs {second}", sources[first], sources[second], all_ids,
                                       with_table="judge" in (first, second))
        out.append("")

    if seeded:
        out += ["### Seeded defects (dev, one known defect per unit)", "",
                "| Outcome | " + " | ".join(SYSTEMS) + " |", "|---|" + "---|" * len(SYSTEMS)]
        for outcome in SEEDED_OUTCOMES:
            out.append(f"| {outcome} | " + " | ".join(
                str(sum(by_system.get(s) == outcome for by_system in seeded.values())) for s in SYSTEMS) + " |")
        out.append("")
    return "\n".join(out)

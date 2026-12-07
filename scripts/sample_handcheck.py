"""Draw the hand-check sample of Exercise 6.4 from the stored test runs.

Usage:
    python scripts/sample_handcheck.py --runs data/runs-colab-<model>-test [--per-system 10]
    python scripts/sample_handcheck.py --runs data/runs-colab-<model>-test --rest-of data/handcheck.csv

Writes data/handcheck.csv (to fill in: my_label, my_reason) and a reading copy with
the diffs, the whole files and AGENTS.md under out/handcheck/ (not committed). Prints
only counts: no system per finding and no verdict. Refuses to overwrite an existing
sheet, because it may already hold labels; --force overwrites it.
"""

import argparse
import sys
from pathlib import Path

from reviewgraph.config import ConfigError, get_settings
from reviewgraph.evaluation.handcheck import (
    HANDCHECK_SEED,
    read_sheet,
    remaining_for_handcheck,
    sample_for_handcheck,
    write_reading_copy,
    write_sheet,
)
from reviewgraph.evaluation.runner import RUNS_DIR, load_units
from reviewgraph.gitrepo import GitRepo

ROOT = Path(__file__).resolve().parent.parent
SYSTEMS = ["baseline", "agent"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--units", default=ROOT / "data" / "units_test.jsonl", type=Path)
    parser.add_argument("--runs", default=RUNS_DIR, type=Path)
    parser.add_argument("--sheet", default=ROOT / "data" / "handcheck.csv", type=Path)
    parser.add_argument("--reading", default=ROOT / "out" / "handcheck", type=Path)
    parser.add_argument("--per-system", default=10, type=int)
    parser.add_argument("--force", action="store_true", help="Overwrite an existing sheet")
    parser.add_argument("--rest-of", type=Path,
                        help="Instead of a sample: every judged finding not in this filled sheet "
                             "(default output data/handcheck_rest.csv and out/handcheck_rest/)")
    args = parser.parse_args()
    if args.rest_of:
        if args.sheet == ROOT / "data" / "handcheck.csv":
            args.sheet = ROOT / "data" / "handcheck_rest.csv"
        if args.reading == ROOT / "out" / "handcheck":
            args.reading = ROOT / "out" / "handcheck_rest"

    if args.sheet.exists() and not args.force:
        print(f"Error: {args.sheet} exists and may hold labels; use --force to overwrite it", file=sys.stderr)
        return 1
    try:
        target = Path(get_settings().target_repo_path)
    except ConfigError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    if not target.is_absolute():
        target = ROOT / target

    units = load_units(args.units)
    if args.rest_of:
        done = {row["finding_id"] for row in read_sheet(args.rest_of)}
        items = remaining_for_handcheck(units, SYSTEMS, done, args.runs, HANDCHECK_SEED)
    else:
        items = sample_for_handcheck(units, SYSTEMS, args.runs, args.per_system, HANDCHECK_SEED)
    if not items:
        print(f"Error: no judged findings in {args.runs}", file=sys.stderr)
        return 1
    write_sheet(items, args.sheet)
    reading = write_reading_copy(items, GitRepo(target), args.reading)

    counts = ", ".join(f"{sum(item.system == system for item in items)} {system}" for system in SYSTEMS)
    print(f"{len(items)} findings ({counts}), seed {HANDCHECK_SEED}")
    print(f"Sheet: {args.sheet}")
    print(f"Reading copy: {reading}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Build the seeded-defect commits in the target repository and check or write their units.

Usage:
    python scripts/make_seeded.py            build the commits, check them against data/units_seeded.jsonl
    python scripts/make_seeded.py --write    build the commits, write data/units_seeded.jsonl

Reads data/seeded/defects.json and the repository at TARGET_REPO_PATH. The commits
get the same SHA on every machine (fixed author and date), so on Colab the default
mode only recreates them after the clone and fails if a SHA differs. Nothing in the
working tree or the branches of the target changes; see reviewgraph/evaluation/seeded.py.
"""

import sys
from pathlib import Path

from reviewgraph.config import ConfigError, get_settings
from reviewgraph.evaluation.runner import load_units
from reviewgraph.evaluation.seeded import build_seeded_commit, load_defects, seeded_unit
from reviewgraph.gitrepo import GitRepo

ROOT = Path(__file__).resolve().parent.parent
DEFECTS_FILE = ROOT / "data" / "seeded" / "defects.json"
UNITS_FILE = ROOT / "data" / "units_seeded.jsonl"


def main() -> int:
    write = "--write" in sys.argv[1:]
    try:
        target = Path(get_settings().target_repo_path)
    except ConfigError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    if not target.is_absolute():
        target = ROOT / target
    repo = GitRepo(target)

    units = []
    for defect in load_defects(DEFECTS_FILE):
        try:
            sha = build_seeded_commit(target, defect)
        except (RuntimeError, ValueError) as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1
        unit = seeded_unit(repo, defect, sha)
        units.append(unit)
        print(f"{defect.id}: {sha[:7]} {defect.path} ({unit.added_lines} added lines), "
              f"defect at lines {defect.lines[0]}-{defect.lines[1]}: {defect.kind}")

    if write:
        with open(UNITS_FILE, "w", encoding="utf-8", newline="\n") as f:
            for unit in units:
                f.write(unit.model_dump_json() + "\n")
        print(f"{len(units)} seeded units -> {UNITS_FILE.relative_to(ROOT)}")
        return 0

    stored = {unit.id: unit for unit in load_units(UNITS_FILE)}
    differing = [unit.id for unit in units if stored.get(unit.id) != unit]
    if differing or len(stored) != len(units):
        print(f"Error: the built commits differ from {UNITS_FILE.name}: {differing or 'number of units'}", file=sys.stderr)
        return 1
    print(f"{len(units)} seeded commits built, all as in {UNITS_FILE.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""The seeded-defect commits (dev data, 2026-12-02): built reproducibly, without touching the target."""

import json
from pathlib import Path

import pytest

from conftest import git
from reviewgraph.evaluation.runner import load_units
from reviewgraph.evaluation.seeded import (
    REF_PREFIX,
    Edit,
    SeededDefect,
    build_seeded_commit,
    load_defects,
    seeded_text,
    seeded_unit,
)

DATA = Path(__file__).resolve().parent.parent / "data"


def tiny_defect(base_commit: str, **changes) -> SeededDefect:
    """A defect in the models.py of the tiny repository's second commit."""
    fields = {
        "id": "S1",
        "base": "I1",
        "base_commit": base_commit,
        "path": "app/studio/models.py",
        "lines": (6, 6),
        "kind": "test",
        "defect": "capacity defaults to 0",
        "sources": ["https://example.invalid"],
        "edits": [Edit(find="default=10", replace="default=0")],
    }
    return SeededDefect(**(fields | changes))


def test_seeded_commit_differs_from_its_base_only_in_the_defect(tiny_repo):
    defect = tiny_defect(tiny_repo.second_sha)

    sha = build_seeded_commit(tiny_repo.path, defect)

    assert git(tiny_repo.path, "rev-parse", f"{sha}^") == tiny_repo.first_sha
    assert git(tiny_repo.path, "diff", "--name-only", tiny_repo.second_sha, sha) == "app/studio/models.py"
    assert "default=0" in tiny_repo.repo.read(sha, "app/studio/models.py")
    assert git(tiny_repo.path, "rev-parse", REF_PREFIX + "S1") == sha


def test_seeded_commit_gets_the_same_sha_every_time(tiny_repo):
    defect = tiny_defect(tiny_repo.second_sha)

    assert build_seeded_commit(tiny_repo.path, defect) == build_seeded_commit(tiny_repo.path, defect)


def test_building_does_not_touch_the_working_tree_or_the_branch(tiny_repo):
    head = git(tiny_repo.path, "rev-parse", "HEAD")

    build_seeded_commit(tiny_repo.path, tiny_defect(tiny_repo.second_sha))

    assert git(tiny_repo.path, "rev-parse", "HEAD") == head
    assert git(tiny_repo.path, "status", "--porcelain") == ""
    assert "default=10" in (tiny_repo.path / "app/studio/models.py").read_text(encoding="utf-8")


def test_the_unit_counts_the_whole_increment_of_the_file(tiny_repo):
    # The diff of the unit is the increment's diff with the defect inside, not just the defect.
    defect = tiny_defect(tiny_repo.second_sha)
    sha = build_seeded_commit(tiny_repo.path, defect)

    unit = seeded_unit(tiny_repo.repo, defect, sha)

    assert unit.id == "S1:app/studio/models.py" and unit.split == "dev" and unit.commit == sha
    base_added = next(f.added for f in tiny_repo.repo.changed_files(tiny_repo.second_sha) if f.path == unit.path)
    assert unit.added_lines == base_added
    assert "+    capacity = models.PositiveIntegerField(default=0)" in tiny_repo.repo.diff(sha, unit.path)


@pytest.mark.parametrize("find", ["default=99", "models"])
def test_an_edit_must_fit_exactly_once(tiny_repo, find):
    defect = tiny_defect(tiny_repo.second_sha, edits=[Edit(find=find, replace="x")])

    with pytest.raises(ValueError, match="occurs"):
        seeded_text(tiny_repo.repo.read(tiny_repo.second_sha, "app/studio/models.py"), defect)


def test_recorded_lines_must_hold_the_defect(tiny_repo):
    with pytest.raises(ValueError, match="no edit starts"):
        build_seeded_commit(tiny_repo.path, tiny_defect(tiny_repo.second_sha, lines=(1, 2)))


# --- The real defects file and its units --------------------------------------


def test_defects_copy_dev_increments_only():
    increments = json.loads((DATA / "increments.json").read_text(encoding="utf-8"))
    defects = load_defects(DATA / "seeded" / "defects.json")

    assert len({defect.id for defect in defects}) == len(defects) == 8
    for defect in defects:
        assert defect.base in ("I1", "I2", "I3")
        assert defect.base_commit == increments[defect.base]
        assert defect.sources and defect.defect


def test_seeded_units_match_the_defects_and_are_dev_units():
    defects = load_defects(DATA / "seeded" / "defects.json")
    units = load_units(DATA / "units_seeded.jsonl")

    assert [unit.id for unit in units] == [f"{defect.id}:{defect.path}" for defect in defects]
    assert all(unit.split == "dev" and unit.added_lines >= 15 for unit in units)

"""Seeded defects: copies of dev increment commits with one known defect each.

The dev units have no known valid defect (decision of 2026-11-24 in notes.md),
so the dev runs could not show whether the reviewer finds real defects or whether
the self-check drops them. Each seeded defect is a copy of a dev increment commit
(I1 to I3) in which one file has one defect, modelled on a documented real bug
pattern (its sources are in data/seeded/defects.json). The defects were written
by Claude Code on 2026-12-02; the prompts are frozen and are not tuned on them.

A seeded commit has the same parent and the same tree as its increment commit,
except for the one file. So the diff of the unit is the whole increment's diff of
that file with the defect inside it, as in a real unit, not just the changed line.

The commits are built with git plumbing (a temporary index, commit-tree) with a
fixed author, committer and date, so they get the same SHA on every machine. They
are kept alive by refs under refs/reviewgraph/seeded/, which are not pushed and
not shown by `git branch`. The working tree and the branches are never touched.
"""

import json
import os
import subprocess
import tempfile
from pathlib import Path

from pydantic import BaseModel

from reviewgraph.gitrepo import GitRepo
from reviewgraph.schemas import Unit

REF_PREFIX = "refs/reviewgraph/seeded/"
IDENTITY = {
    "GIT_AUTHOR_NAME": "ReviewGraph",
    "GIT_AUTHOR_EMAIL": "reviewgraph@example.invalid",
    "GIT_AUTHOR_DATE": "2026-12-02T12:00:00+00:00",
    "GIT_COMMITTER_NAME": "ReviewGraph",
    "GIT_COMMITTER_EMAIL": "reviewgraph@example.invalid",
    "GIT_COMMITTER_DATE": "2026-12-02T12:00:00+00:00",
}


class Edit(BaseModel):
    find: str        # exact text of the file at the base commit; must occur exactly once
    replace: str


class SeededDefect(BaseModel):
    id: str                  # "S1"
    base: str                # the increment it copies, "I1" .. "I3"
    base_commit: str         # full SHA of that increment commit
    path: str
    lines: tuple[int, int]   # the defect's lines in the seeded file
    kind: str                # a short label, e.g. "authorization"
    defect: str              # what is wrong, with the concrete case
    sources: list[str]       # where the bug pattern is documented
    edits: list[Edit]


def load_defects(path: str | Path) -> list[SeededDefect]:
    return [SeededDefect(**item) for item in json.loads(Path(path).read_text(encoding="utf-8"))]


def seeded_text(original: str, defect: SeededDefect) -> str:
    """The file with the defect's edits applied; ValueError if an edit does not fit exactly once."""
    text = original
    for edit in defect.edits:
        count = text.count(edit.find)
        if count != 1:
            raise ValueError(f"{defect.id}: the text to replace occurs {count} times in {defect.path}: {edit.find!r}")
        text = text.replace(edit.find, edit.replace)
    return text


def check_lines(text: str, defect: SeededDefect) -> None:
    """ValueError unless the recorded lines are in the file and hold the start of an edit."""
    start, end = defect.lines
    if not 1 <= start <= end <= len(text.splitlines()):
        raise ValueError(f"{defect.id}: lines {start}-{end} are not in {defect.path}")
    starts = [text[: text.index(edit.replace)].count("\n") + 1 for edit in defect.edits if edit.replace.strip()]
    if not any(start <= line <= end for line in starts):
        raise ValueError(f"{defect.id}: no edit starts inside lines {start}-{end} (edits start at {starts})")


def _git(repo_path: Path, *args: str, data: bytes | None = None, env: dict | None = None) -> bytes:
    """git -C repo_path ... with bytes in and out, so line endings stay as they are."""
    result = subprocess.run(
        ["git", "-C", str(repo_path), *args],
        input=data,
        capture_output=True,
        env={**os.environ, **(env or {})},
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr.decode('utf-8', 'replace').strip()}")
    return result.stdout


def build_seeded_commit(repo_path: str | Path, defect: SeededDefect) -> str:
    """Create (or recreate, with the same SHA) the seeded commit of one defect; returns its SHA."""
    repo_path = Path(repo_path)
    base = defect.base_commit
    original = _git(repo_path, "cat-file", "blob", f"{base}:{defect.path}").decode("utf-8")
    text = seeded_text(original, defect)
    check_lines(text, defect)

    blob = _git(repo_path, "hash-object", "-w", "--stdin", data=text.encode("utf-8")).decode().strip()
    mode = _git(repo_path, "ls-tree", base, "--", defect.path).decode().split()[0]
    parent = _git(repo_path, "rev-parse", f"{base}^").decode().strip()

    # A temporary index, so the repository's own index and working tree stay untouched.
    with tempfile.TemporaryDirectory() as folder:
        index = {"GIT_INDEX_FILE": str(Path(folder) / "index")}
        _git(repo_path, "read-tree", base, env=index)
        _git(repo_path, "update-index", "--cacheinfo", f"{mode},{blob},{defect.path}", env=index)
        tree = _git(repo_path, "write-tree", env=index).decode().strip()

    # The message names no defect; the reviewer never sees it anyway.
    message = f"Copy of {defect.base} for the ReviewGraph dev runs ({defect.id})\n".encode()
    sha = _git(repo_path, "commit-tree", tree, "-p", parent, data=message, env=IDENTITY).decode().strip()
    _git(repo_path, "update-ref", REF_PREFIX + defect.id, sha)
    return sha


def seeded_unit(repo: GitRepo, defect: SeededDefect, sha: str) -> Unit:
    """The review unit of a seeded commit, counted like the units of build_units."""
    added = next(changed.added for changed in repo.changed_files(sha) if changed.path == defect.path)
    return Unit(
        id=f"{defect.id}:{defect.path}",
        increment=defect.id,
        commit=sha,
        path=defect.path,
        added_lines=added,
        split="dev",
    )

from typing import Literal

from pydantic import BaseModel, Field

from reviewgraph.gitrepo import GitRepo

DEV_INCREMENTS = ("I1", "I2", "I3")

Category = Literal["authorization", "transaction", "model-rule", "validation",
                   "error-handling", "logic", "project-rule", "other"]
Severity = Literal["low", "medium", "high"]


class Unit(BaseModel):
    """One changed Python file in one increment commit."""

    id: str                      # "I5:app/studio/usecases/booking.py"
    increment: str               # "I1" .. "I8"
    commit: str                  # full SHA
    path: str
    added_lines: int
    split: Literal["dev", "test"]


def is_reviewable(path: str) -> bool:
    """Python under app/studio/, not a migration, not seed data."""
    if not path.startswith("app/studio/") or not path.endswith(".py"):
        return False
    if "/migrations/" in path:
        return False
    # Seed data: app/studio/seed_data.py and management/commands/seed_demo.py
    file_name = path.rsplit("/", 1)[-1]
    return not file_name.startswith("seed_")


def build_units(repo: GitRepo, increments: dict[str, str], min_added: int = 15) -> list[Unit]:
    """Review units of the increment commits: reviewable files with at least `min_added` added lines."""
    units = []
    for increment, sha in increments.items():
        commit = repo.resolve(sha)
        for changed in repo.changed_files(commit):
            if is_reviewable(changed.path) and changed.added >= min_added:
                units.append(
                    Unit(
                        id=f"{increment}:{changed.path}",
                        increment=increment,
                        commit=commit,
                        path=changed.path,
                        added_lines=changed.added,
                        split="dev" if increment in DEV_INCREMENTS else "test",
                    )
                )
    units.sort(key=lambda unit: (unit.increment, unit.path))
    return units


# --- What the model returns -------------------------------------------------
# These schemas are sent to the model as the structured-output format. Two things
# matter for a local model (prompt version 3, notes.md):
# - Ollama turns the schema into a grammar for the decoder; the model does not
#   read the field descriptions. So the prompts in prompts.py spell out every
#   field and its order, and the descriptions here are for Gemini and for people.
# - The model writes the fields in the order they are declared. Fields that
#   reason come before the fields that commit to a verdict, so a model without
#   thinking reasons first and then decides (lecture 08, 2.1: forcing reasoning).


class Finding(BaseModel):
    file: str = Field(description="Path of the reviewed file")
    line_start: int = Field(description="First affected line, numbered as in the new version of the file")
    line_end: int = Field(description="Last affected line; equal to line_start for a single line")
    category: Category = Field(description="The kind of defect")
    severity: Severity = Field(description="high: wrong behaviour or data; medium: wrong in some cases; low: cosmetic")
    explanation: str = Field(description="What is wrong and what happens because of it")
    fix: str = Field(description="The concrete change that removes the defect")


class Candidate(BaseModel):
    """One spot of the change that might be wrong, checked by the reviewer before it decides.

    Only a candidate with the verdict "defect" becomes a Finding. Dev runs of
    prompt versions 1 and 2 showed why: without thinking, the model started a
    finding, reasoned inside `explanation`, concluded "no defect" and could not
    take the item back (group A in notes.md). Here it can say so in `verdict`.
    """

    line_start: int = Field(description="First line of the spot, numbered as in the new version of the file")
    line_end: int = Field(description="Last line of the spot; equal to line_start for a single line")
    concern: str = Field(description="One sentence: what might be wrong")
    check: str = Field(description="The concrete case, what the docstring says, and where the rules put this check")
    verdict: Literal["defect", "not a defect"] = Field(description="The result of the check")
    category: Category = Field(description="The kind of defect; 'other' for 'not a defect'")
    severity: Severity = Field(description="high: wrong behaviour or data; medium: wrong in some cases; low: fragile")
    explanation: str = Field(description="For a defect: what is wrong and the concrete case; empty otherwise")
    fix: str = Field(description="For a defect: the concrete change that removes it; empty otherwise")


class ReviewOutput(BaseModel):
    """What the reviewer returns. A wrapper, because structured output needs an object."""

    candidates: list[Candidate] = Field(description="Every spot checked; an empty list if nothing looks wrong")

    @property
    def findings(self) -> list[Finding]:
        """The candidates with the verdict "defect", as findings. `file` is set by clean_findings."""
        return [
            Finding(file="", line_start=c.line_start, line_end=c.line_end, category=c.category,
                    severity=c.severity, explanation=c.explanation, fix=c.fix)
            for c in self.candidates
            if c.verdict == "defect"
        ]

    @property
    def rejected(self) -> list[Candidate]:
        """The candidates the reviewer checked and found to be no defect, stored for the failure analysis."""
        return [c for c in self.candidates if c.verdict == "not a defect"]

    @classmethod
    def from_findings(cls, findings: list[Finding]) -> "ReviewOutput":
        """The answer that reports exactly these findings (for scripted models in the tests)."""
        return cls(candidates=[
            Candidate(line_start=f.line_start, line_end=f.line_end, concern=f.explanation, check="",
                      verdict="defect", category=f.category, severity=f.severity,
                      explanation=f.explanation, fix=f.fix)
            for f in findings
        ])


class Verification(BaseModel):
    # `reason` before `supported`: the verifier states what the deciding line does, then decides.
    reason: str = Field(description="What the deciding line or rule shows, in one or two sentences")
    supported: bool = Field(description="True only if the reason shows that the code has the defect")


# --- What a review run produces ---------------------------------------------


class RunStats(BaseModel):
    latency_s: float = 0
    llm_calls: int = 0
    tool_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0


class Check(BaseModel):
    """One verdict of the self-check: the draft finding, whether it was kept, and why."""

    finding: Finding
    supported: bool
    reason: str


class ReviewResult(BaseModel):
    unit_id: str
    system: Literal["agent", "baseline"]
    model: str
    findings: list[Finding] = []
    dropped: list[Finding] = []      # removed by the self-check (agent only)
    rejected: list[Candidate] = []   # checked by the reviewer and found to be no defect (prompt version 3)
    checks: list[Check] = []         # every verdict of the self-check with its reason, in draft order (agent only)
    trace: list[dict] = []           # tool calls and their arguments, for failure analysis
    stats: RunStats = RunStats()
    error: str | None = None


def clean_findings(findings: list[Finding], file_text: str, path: str) -> list[Finding]:
    """Repair what models often get wrong: line numbers and the file name.

    Reversed line ranges are swapped, lines are moved into the file
    (1 .. number of lines) and `file` is set to the reviewed path.
    """
    last_line = max(1, len(file_text.splitlines()))
    cleaned = []
    for finding in findings:
        start, end = sorted((finding.line_start, finding.line_end))
        start = min(max(start, 1), last_line)
        end = min(max(end, 1), last_line)
        cleaned.append(finding.model_copy(update={"file": path, "line_start": start, "line_end": end}))
    return cleaned

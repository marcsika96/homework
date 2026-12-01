"""Stream the look-up loop of the graph on one dev unit and print each step.

Besides the graph's own steps it prints every candidate of the reviewer's
answer, with its check and verdict (prompt version 3): the graph keeps only the
candidates with the verdict "defect", so the others are read from the model's
raw answer by CandidatePrinter.

Usage: python scripts/try_graph.py            (lists the dev units)
       python scripts/try_graph.py 20         (runs dev unit number 20)
       python scripts/try_graph.py 20 2       (the same with a budget of 2 tool calls)

Only dev units can be chosen: the test units stay unopened until the evaluation.
"""

import json
import sys
from collections import Counter
from pathlib import Path

from langchain_core.callbacks import BaseCallbackHandler

from reviewgraph.config import ConfigError, get_settings
from reviewgraph.gitrepo import GitRepo
from reviewgraph.graph import build_graph
from reviewgraph.llm import get_chat_model
from reviewgraph.schemas import Unit

ROOT = Path(__file__).resolve().parent.parent
PREVIEW_CHARS = 200


def preview(text: str) -> str:
    """The text on one line, cut after PREVIEW_CHARS characters."""
    line = " ".join(str(text).split())
    return line if len(line) <= PREVIEW_CHARS else line[:PREVIEW_CHARS] + " ..."


def describe(finding) -> str:
    """One finding on one line: lines, severity, category and the start of the explanation."""
    lines = f"{finding.line_start}-{finding.line_end}"
    return f"lines {lines} [{finding.severity}] [{finding.category}] {preview(finding.explanation)}"


class CandidatePrinter(BaseCallbackHandler):
    """Prints the candidates of every model answer that has them (the reviewer's JSON answer).

    Other answers (look-up turns, the self-check's verdicts) are not JSON with
    "candidates" and are skipped.
    """

    def on_llm_end(self, response, **kwargs) -> None:
        for generations in response.generations:
            for generation in generations:
                try:
                    answer = json.loads(generation.text)
                except (TypeError, ValueError):
                    continue
                if isinstance(answer, dict) and isinstance(answer.get("candidates"), list):
                    print_candidates(answer["candidates"])


def print_candidates(candidates: list[dict]) -> None:
    """Every candidate with its concern, check and verdict, the defects with severity and explanation."""
    defects = sum(candidate.get("verdict") == "defect" for candidate in candidates)
    print(f"--- candidates in the reviewer's answer: {len(candidates)}, of them {defects} defect")
    for candidate in candidates:
        print(f"    lines {candidate.get('line_start')}-{candidate.get('line_end')} "
              f"[{candidate.get('verdict')}] {preview(candidate.get('concern', ''))}")
        print(f"        check: {preview(candidate.get('check', ''))}")
        if candidate.get("verdict") == "defect":
            print(f"        [{candidate.get('severity')}] [{candidate.get('category')}] "
                  f"{preview(candidate.get('explanation', ''))}")


def print_update(node: str, update: dict) -> None:
    """Short summary of what one node wrote to the state."""
    print(f"--- {node}")
    if node == "load_context":
        print(f"    diff: {len(update['diff'].splitlines())} lines, rules: {len(update['rules'])} characters")
    elif node == "lookup":
        message = update["messages"][-1]
        if message.tool_calls:
            if message.text.strip():
                # The one-line plan that LOOKUP_REQUEST asks for before the calls.
                print(f"    says: {preview(message.text)}")
            for call in message.tool_calls:
                print(f"    asks for {call['name']}({json.dumps(call['args'])})")
        else:
            print(f"    no tool calls: {preview(message.text)}")
    elif node == "run_tools":
        for entry, message in zip(update["trace"], update["messages"]):
            print(f"    {entry['status']}: {entry['tool_name']}({json.dumps(entry['tool_args'])})")
            print(f"        -> {preview(message.content)}")
        print(f"    tool_calls_used: {update['tool_calls_used']}")
    elif node == "write_findings":
        print(f"    draft: {len(update['draft'])} findings")
        for finding in update["draft"]:
            print(f"    {describe(finding)}")
    elif node == "verify_finding":
        for entry in update["checked"]:
            verdict = "supported" if entry["supported"] else "not supported"
            print(f"    {verdict}: {describe(entry['finding'])}")
            print(f"        -> {preview(entry['reason'])}")
    elif node == "finalize":
        for key in ("findings", "dropped"):
            print(f"    {key}: {len(update[key])}")
            for finding in update[key]:
                print(f"        {describe(finding)}")
    else:
        print(f"    keys: {', '.join(update)}")


def main() -> int:
    lines = (ROOT / "data" / "units_dev.jsonl").read_text(encoding="utf-8").splitlines()
    units = [Unit.model_validate_json(line) for line in lines]

    if len(sys.argv) < 2:
        for number, unit in enumerate(units):
            print(f"{number:2d}  {unit.id}  (+{unit.added_lines} lines)")
        return 0

    try:
        unit = units[int(sys.argv[1])]
    except (ValueError, IndexError):
        print(f"Error: give a unit number between 0 and {len(units) - 1}.", file=sys.stderr)
        return 1

    try:
        settings = get_settings()
        max_tool_calls = int(sys.argv[2]) if len(sys.argv) > 2 else settings.max_tool_calls
        model = get_chat_model(settings)
    except ValueError:
        print("Error: the tool budget has to be a whole number.", file=sys.stderr)
        return 1
    except ConfigError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    repo = GitRepo(settings.target_repo_path)
    graph = build_graph(model, repo, unit.commit, max_tool_calls=max_tool_calls)

    print(f"{unit.id}, budget: {max_tool_calls} tool calls")
    statuses = Counter()
    inputs = {"commit": unit.commit, "path": unit.path}
    config = {"callbacks": [CandidatePrinter()]}
    for step in graph.stream(inputs, config, stream_mode="updates"):
        # With stream_mode="updates" every step is {node name: what the node returned}.
        for node, update in step.items():
            print_update(node, update)
            statuses.update(entry["status"] for entry in update.get("trace", []))

    print("--- end")
    print(f"    trace: {dict(statuses) or 'no tool calls'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

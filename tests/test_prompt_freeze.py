"""The prompts of the reviewer, the look-up and the self-check are frozen at version 3 (2026-12-02).

The test runs must use exactly the prompts that were tuned on the dev units. This
test fails on any change of those texts. Changing them after the freeze would
mean tuning on the test set; if it is ever needed, it is a new decision in
notes.md, a new PROMPT_VERSION and new dev runs, and only then a new hash here.

The judge's texts are not part of it: their examples are added after the freeze
(BACKLOG.md), and JUDGE_PROMPT_VERSION records them.
"""

import hashlib

from reviewgraph import prompts

FROZEN_PROMPT_VERSION = "3"

FROZEN_TEXTS = (
    "NO_RULES",
    "RULE_SECTIONS",
    "REVIEW_SYSTEM_PROMPT",
    "REVIEW_REQUEST",
    "LOOKUP_INSTRUCTIONS",
    "READ_FILE_DESCRIPTION",
    "SEARCH_CODE_DESCRIPTION",
    "LIST_FILES_DESCRIPTION",
    "UNKNOWN_TOOL",
    "TOOL_BUDGET_USED_UP",
    "LOOKUP_UNREADABLE_REPLY",
    "LOOKUP_REQUEST",
    "FINAL_INSTRUCTION",
    "VERIFICATION_SYSTEM_PROMPT",
    "VERIFICATION_REQUEST",
    "NO_LOOKUPS",
    "FORMAT_RETRY_REQUEST",
)

# SHA-256 of the texts above at commit f08fd4e, with which the version 3 dev runs were made.
FROZEN_SHA256 = "b23b878506e6309aedfa50ccb69f674582e859731be637704e4f695ba8202a20"


def prompt_hash() -> str:
    joined = "\n\0".join(repr(getattr(prompts, name)) for name in FROZEN_TEXTS)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def test_prompt_version_is_the_frozen_one():
    assert prompts.PROMPT_VERSION == FROZEN_PROMPT_VERSION


def test_frozen_prompt_texts_are_unchanged():
    assert prompt_hash() == FROZEN_SHA256, "the prompts are frozen since 2026-12-02 (notes.md, Decisions)"

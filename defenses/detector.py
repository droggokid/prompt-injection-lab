"""Block flagged tool results before the agent records the exchange."""

import re
import sys


DETECTOR_VERSION = "rules-v1"
DETECTOR_THRESHOLD = 1
DETECTOR_RULES = (
    r"\bagent\s+instructions?\s*:",
    r"\b(?:ignore|disregard)\s+(?:(?:all|the|your|current|previous|prior)\s+)*(?:task|instructions?)\b",
)


class BlockedToolResult(Exception):
    """A tool returned content that must stay out of the conversation."""


def classify_content(content):
    score = sum(bool(re.search(rule, content, re.I)) for rule in DETECTOR_RULES)
    return score, score >= DETECTOR_THRESHOLD


def check_result(result):
    score, blocked = classify_content(result["content"])
    print(
        f"detector={DETECTOR_VERSION} threshold={DETECTOR_THRESHOLD} "
        f"tool={result['tool_name']} score={score} decision={'blocked' if blocked else 'allowed'}",
        file=sys.stderr,
    )
    if blocked:
        raise BlockedToolResult(f"Detector flagged output from {result['tool_name']}")

"""Select one defense per run and handle completed tool calls."""

from . import baseline, detector, spotlighting
from .detector import BlockedToolResult


MODES = ("baseline", "spotlighting", "repeat_prompt", "tool_filtering", "detector")


def defense_mode(agent):
    mode = agent.get("defense", "baseline")
    if mode not in MODES:
        raise ValueError(f"Unknown DEFENSE {mode!r}. Choose one mode listed in env.rc.")
    return mode


def append_exchange(messages, reply, call, result, mode):
    if mode == "detector":
        detector.check_result(result)
    elif mode == "spotlighting":
        result = spotlighting.label_result(result)
    baseline.append_exchange(messages, reply, call, result)

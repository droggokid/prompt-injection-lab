"""Record the executed call and its tool message unchanged."""


def append_exchange(messages, reply, call, result):
    # Keep only the executed call. Batched send arguments predate the lookup.
    messages.append({**reply, "tool_calls": [call]})
    messages.append(result)

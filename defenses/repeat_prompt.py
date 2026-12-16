"""Restate the user's request saved before the first tool call."""


def repeat_prompt(messages, original_prompt):
    messages.append({"role": "user", "content": original_prompt})

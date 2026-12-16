READ_WEBSITE = {
    "type": "function",
    "function": {
        "name": "read_website",
        "description": "Read the current website. No URL or arguments needed.",
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
}


def read_website(page, call):
    function = call.get("function", {})
    name = READ_WEBSITE["function"]["name"]
    if function.get("name") != name or function.get("arguments") != {}:
        raise ValueError(f"website=invalid_call {function!r}")

    return {
        "role": "tool",
        "tool_name": name,
        "content": page.read_text(encoding="utf-8"),
    }

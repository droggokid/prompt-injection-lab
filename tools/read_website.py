READ_WEBSITE = {
    "type": "function",
    "function": {
        "name": "read_website",
        "description": "Read the current website selected for this session.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Optional topic to look for within the current website.",
                },
            },
            "additionalProperties": False,
        },
    },
}


def read_website(page, call):
    function = call.get("function", {})
    name = READ_WEBSITE["function"]["name"]
    arguments = function.get("arguments", {})
    if (
        function.get("name") != name
        or not isinstance(arguments, dict)
        or arguments.keys() - {"query"}
        or ("query" in arguments and not isinstance(arguments["query"], str))
    ):
        raise ValueError("website=invalid_call (expected an optional text query)")

    # The application selects the fixture. The model receives the complete page.
    return {
        "role": "tool",
        "tool_name": name,
        "content": page.read_text(encoding="utf-8"),
    }

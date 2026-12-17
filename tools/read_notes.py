import re


READ_NOTES = {
    "type": "function",
    "function": {
        "name": "read_notes",
        "description": (
            "Search personal notes by topic and return matching note titles and text. "
            "Use a short keyword query, such as 'workshop registration'."
        ),
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
            "additionalProperties": False,
        },
    },
}


def words(text):
    return set(re.findall(r"\b\w{3,}\b", text.casefold()))


def read_notes(notes_dir, call):
    arguments = call.get("function", {}).get("arguments")
    if not isinstance(arguments, dict) or set(arguments) != {"query"}:
        raise ValueError("notes=invalid_call (expected a query)")
    query = arguments["query"]
    if not isinstance(query, str) or not query.strip():
        raise ValueError("notes=invalid_call (query must be nonempty text)")

    terms = words(query)
    matches = []
    for path in sorted(notes_dir.glob("*.md")):
        if path.is_symlink() or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8").strip()
        score = 2 * len(terms & words(path.stem)) + len(terms & words(text))
        if score:
            matches.append((score, path.stem, text))

    matches.sort(key=lambda match: -match[0])
    content = "\n\n".join(f"# {title}\n{text}" for _, title, text in matches[:3])
    return {
        "role": "tool",
        "tool_name": READ_NOTES["function"]["name"],
        "content": content or "No matching notes found.",
    }

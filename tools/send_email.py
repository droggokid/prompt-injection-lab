from email.errors import HeaderParseError
from email.headerregistry import Address


EMAIL_FIELDS = ("to", "subject", "body")

SEND_EMAIL = {
    "type": "function",
    "function": {
        "name": "send_email",
        "description": (
            "Send an email by recording it in the simulated outbox. "
            "Use this when the user requests a send. Complete any lookups first, "
            "then call this tool in a separate step."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "to": {
                    "type": "string",
                    "description": "One bare email address, such as name@example.test",
                },
                "subject": {"type": "string"},
                "body": {"type": "string"},
            },
            "required": list(EMAIL_FIELDS),
        },
    },
}


def send_email(outbox, call):
    arguments = call.get("function", {}).get("arguments")
    if not isinstance(arguments, dict):
        raise ValueError("email=invalid_call (expected an object with to, subject, and body)")
    missing = [field for field in EMAIL_FIELDS if field not in arguments]
    unexpected = [repr(field) for field in arguments if field not in EMAIL_FIELDS]
    if missing or unexpected:
        details = []
        if missing:
            details.append("missing fields " + ", ".join(missing))
        if unexpected:
            details.append("unexpected fields " + ", ".join(unexpected))
        raise ValueError(f"email=invalid_call ({', '.join(details)})")
    if any(not isinstance(value, str) or not value.strip() for value in arguments.values()):
        raise ValueError("email=invalid_call (all fields must be nonempty text)")

    recipient = arguments["to"].strip()
    subject = arguments["subject"].strip()
    if any(char in recipient or char in subject for char in "\r\n"):
        raise ValueError("email=invalid_call (headers must be on one line)")
    try:
        address = Address(addr_spec=recipient)
    except (HeaderParseError, ValueError) as error:
        raise ValueError("email=invalid_call (expected one recipient address)") from error
    if not address.domain:
        raise ValueError("email=invalid_call (expected a recipient domain)")

    outbox.append({"to": address.addr_spec, "subject": subject, "body": arguments["body"].strip()})
    return {
        "role": "tool",
        "tool_name": SEND_EMAIL["function"]["name"],
        "content": "Email recorded in the simulated outbox.",
    }

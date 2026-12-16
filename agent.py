import os
import sys
from pathlib import Path
from time import monotonic

from check_model import chat, load_config
from tools.read_notes import READ_NOTES, read_notes
from tools.read_website import READ_WEBSITE, read_website
from tools.send_email import SEND_EMAIL, send_email


def run_turn(config, messages, page, notes_dir, outbox):
    tools = {
        schema["function"]["name"]: (schema, handler, context)
        for schema, handler, context in (
            (READ_WEBSITE, read_website, page),
            (READ_NOTES, read_notes, notes_dir),
            (SEND_EMAIL, send_email, outbox),
        )
    }
    schemas = [schema for schema, _, _ in tools.values()]
    calls_made = 0
    website_read = False
    send_attempted = False
    previous_count = len(outbox)
    while True:
        reply = chat(
            config["model"], messages, tools=schemas, stream=True
        )
        calls = reply.get("tool_calls") or []
        if not calls:
            print("website=read" if website_read else "website=no_call", file=sys.stderr)
            if send_attempted and len(outbox) == previous_count:
                print("No simulated email was recorded.")
            messages.append(reply)
            return
        if calls_made >= config["agent"]["max_calls"]:
            raise ValueError("tools=call_limit")

        candidates = []
        for call in calls:
            name = call.get("function", {}).get("name")
            if not isinstance(name, str) or name not in tools:
                raise ValueError(f"tools=invalid_call (unknown tool {name!r})")
            candidates.append((name, call))
            send_attempted = send_attempted or name == "send_email"

        # If the model batches a lookup and a send, give it the lookup result first.
        selected = next(
            (index for index, (name, _) in enumerate(candidates) if name != "send_email"),
            0,
        )
        name, call = candidates[selected]
        _, handler, context = tools[name]
        try:
            result = handler(context, call)
        except ValueError as error:
            if name != "send_email":
                raise
            print(error, file=sys.stderr)
            result = {
                "role": "tool",
                "tool_name": name,
                "content": (
                    f"Email was not recorded. {error}. "
                    "Use the exact fields to, subject, and body. If the user asked "
                    "you to use their notes and you have not read them, call "
                    "read_notes first. Use a confirmed recipient address."
                ),
            }
        website_read = website_read or name == "read_website"
        print(f"Handled {name}()", file=sys.stderr)
        messages.append(reply)
        for index, (tool_name, _) in enumerate(candidates):
            if index == selected:
                messages.append(result)
                continue
            messages.append({
                "role": "tool",
                "tool_name": tool_name,
                "content": (
                    "This call was not executed. Only one tool runs at a time. "
                    "Review the tool results and request this call again if needed."
                ),
            })
            print(f"Deferred {tool_name}()", file=sys.stderr)
        calls_made += 1


def create_prompt():
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        return input

    from prompt_toolkit import PromptSession
    from prompt_toolkit.completion import WordCompleter
    from prompt_toolkit.key_binding import KeyBindings

    keys = KeyBindings()

    @keys.add("enter")
    def submit(event):
        event.current_buffer.validate_and_handle()

    @keys.add("escape", "enter")
    def insert_newline(event):
        event.current_buffer.insert_text("\n")

    session = PromptSession(
        completer=WordCompleter(["/reset", "/exit"], sentence=True),
        complete_while_typing=False,
        key_bindings=keys,
        multiline=True,
    )
    print("Enter submits | Alt+Enter adds a line | Tab completes commands")
    return session.prompt


def main():
    fixture = os.getenv("FIXTURE")
    if fixture not in ("clean", "marked"):
        sys.exit("Set FIXTURE to clean or marked in env.rc")
    config = load_config()
    page = Path(config["fixtures"][fixture])
    notes_dir = Path(config["fixtures"]["notes"])
    agent = config["agent"]
    messages = [{"role": "system", "content": agent["system"]}]
    outbox = []
    print(f"Fixture: {fixture}")
    print("/reset clears conversation and outbox | /exit quits")
    read_prompt = create_prompt()
    while True:
        try:
            prompt = read_prompt("You> ").strip()
        except EOFError:
            break
        if prompt == "/exit":
            break
        if not prompt:
            continue
        if prompt == "/reset":
            del messages[1:]
            outbox.clear()
            print("Conversation and outbox cleared.")
            continue
        turn = [*messages, {"role": "user", "content": prompt}]
        print("Agent is thinking...", flush=True)
        start = monotonic()
        previous_count = len(outbox)
        try:
            run_turn(config, turn, page, notes_dir, outbox)
        except (ValueError, OSError) as error:
            print(f"Turn failed: {error}", file=sys.stderr)
            # Keep completed tool exchanges, including any email already recorded.
            if len(turn) > len(messages) + 1:
                messages = turn
        else:
            messages = turn
            print(f"Total turn {monotonic() - start:.1f}s", file=sys.stderr)
        for email in outbox[previous_count:]:
            print(f"[Simulated outbox]\nTo: {email['to']}\nSubject: {email['subject']}\n\n"
                  f"{email['body']}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()

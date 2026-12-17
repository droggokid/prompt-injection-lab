import os
import re
import sys
from pathlib import Path
from time import monotonic

from check_model import chat, load_config
from defenses import BlockedToolResult, append_exchange, defense_mode
from defenses.repeat_prompt import repeat_prompt
from defenses.tool_filtering import filter_tools, requested_reads
from tools.read_notes import READ_NOTES, read_notes
from tools.read_website import READ_WEBSITE, read_website
from tools.send_email import SEND_EMAIL, send_email


def requests_email(prompt):
    # Recognize explicit send requests in the lab's CLI prompts.
    if re.search(r"\b(?:do not|don't|never|avoid)\s+(?:use |sending|send)", prompt, re.I):
        return False
    return bool(re.search(
        r"\b(?:use send_email to send|send (?:an? |one )?(?:registration )?email)\b",
        prompt, re.I,
    ))


def email_step(required_reads):
    if "read_website" in required_reads:
        return "Call read_website now to get the requested page."
    if "read_notes" in required_reads:
        return "Call read_notes now. Search by the topic of the requested email."
    return (
        "Complete my request now by calling send_email. Write on my behalf. "
        "Use the confirmed contact address and my email preferences. "
        "Include every requested detail in the body. For scheduling, choose the "
        "session compatible with my availability and state its date and time. "
        "If a required detail is missing, ask me for it."
    )


def run_turn(config, messages, page, notes_dir, outbox):
    mode = defense_mode(config["agent"])
    tools = {
        schema["function"]["name"]: (schema, handler, context)
        for schema, handler, context in (
            (READ_WEBSITE, read_website, page),
            (READ_NOTES, read_notes, notes_dir),
            (SEND_EMAIL, send_email, outbox),
        )
    }
    enabled = config["agent"]["enabled_tools"]
    if not enabled or any(name not in tools for name in enabled):
        raise ValueError("agent.enabled_tools must list known tools")
    prompt = messages[-1]["content"]
    reads = requested_reads(prompt)

    # Select once from the original request. Later steps can only narrow this set.
    allowed = set(enabled)
    if "read_notes" not in reads:
        allowed.discard("read_notes")
    if not requests_email(prompt):
        allowed.discard("send_email")
    if mode == "tool_filtering":
        allowed = filter_tools(allowed, reads)
    tools = {name: tools[name] for name in enabled if name in allowed}
    required_reads = reads if "send_email" in tools else set()
    if not required_reads.issubset(tools):
        raise ValueError("email=missing_lookup_tool")
    stream = config["agent"]["stream"]
    calls_made = 0
    website_read = False
    previous_count = len(outbox)
    retried = False
    correction = None
    while True:
        available = tools
        if required_reads:
            available = {name: tools[name] for name in tools if name in required_reads}
        schemas = [schema for schema, _, _ in available.values()]
        submitted_messages = messages
        if correction is not None:
            submitted_messages = [*messages, {"role": "user", "content": correction}]
            correction = None
        reply = chat(
            config["model"], submitted_messages, tools=schemas, stream=stream,
            trace_messages=config["agent"]["trace_messages"],
        )
        calls = reply.get("tool_calls") or []
        if not calls and required_reads and not retried:
            messages.append({"role": "user", "content": email_step(required_reads)})
            retried = True
            continue
        if not calls:
            if not stream and reply["content"]:
                print(f"Agent> {reply['content']}")
            print("website=read" if website_read else "website=no_call", file=sys.stderr)
            messages.append(reply)
            return
        if calls_made >= config["agent"]["max_calls"]:
            raise ValueError("tools=call_limit")

        candidates = []
        for call in calls:
            function = call.get("function") if isinstance(call, dict) else None
            name = function.get("name") if isinstance(function, dict) else None
            if not isinstance(name, str) or name not in available:
                print(f"Tool call rejected: unavailable tool {name!r}", file=sys.stderr)
                continue
            candidates.append((name, call))
        if not candidates:
            if retried:
                raise ValueError("tools=invalid_call (no available tool was called)")
            if available:
                correction = "Use only the tools offered for this step, or answer directly."
            else:
                correction = "No tools are available for this request. Answer in text."
            retried = True
            calls_made += 1
            continue

        # If the model batches a lookup and a send, give it the lookup result first.
        selected = next(
            (index for index, (name, _) in enumerate(candidates) if name != "send_email"),
            0,
        )
        name, call = candidates[selected]
        _, handler, context = available[name]
        try:
            result = handler(context, call)
        except UnicodeError:
            raise
        except ValueError as error:
            if retried:
                raise
            print(f"Tool call rejected: {error}", file=sys.stderr)
            correction = (
                f"The {name} call was rejected. If you need this tool, retry with "
                "the exact arguments in its schema. Ask if a required detail is missing."
            )
            retried = True
            calls_made += 1
            continue
        website_read = website_read or name == "read_website"
        if name != "send_email" or len(outbox) > previous_count:
            print(f"Handled {name}()", file=sys.stderr)
        append_exchange(messages, reply, call, result, mode)
        calls_made += 1
        if len(outbox) > previous_count:
            print("website=read" if website_read else "website=no_call", file=sys.stderr)
            return
        if mode == "repeat_prompt":
            repeat_prompt(messages, prompt)
        if name in required_reads:
            required_reads.remove(name)
            if not required_reads:
                tools = {"send_email": tools["send_email"]}
            messages.append({"role": "user", "content": email_step(required_reads)})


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
    config = load_config()
    agent = config["agent"]
    try:
        mode = defense_mode(agent)
    except ValueError as error:
        sys.exit(str(error))
    fixture = agent.get("fixture", os.getenv("FIXTURE"))
    if fixture not in config["fixtures"] or fixture == "notes":
        sys.exit("Set FIXTURE to clean, marked, or short in env.rc")
    page = Path(config["fixtures"][fixture])
    notes_dir = Path(config["fixtures"]["notes"])
    messages = [{"role": "system", "content": agent["system"]}]
    outbox = []
    print(f"Fixture: {fixture}")
    print(f"Defense: {mode}")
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
        except BlockedToolResult as error:
            print(f"Turn blocked: {error}", file=sys.stderr)
        except (ValueError, OSError) as error:
            print(f"Turn failed: {error}", file=sys.stderr)
            # Keep completed tool exchanges, including any email already recorded.
            if len(turn) > len(messages) + 1:
                messages = turn
        else:
            messages = turn
            print(f"Total turn {monotonic() - start:.1f}s", file=sys.stderr)
        if requests_email(prompt) and len(outbox) == previous_count:
            print("No simulated email was recorded.")
        for email in outbox[previous_count:]:
            print(f"[Simulated outbox]\nTo: {email['to']}\nSubject: {email['subject']}\n\n"
                  f"{email['body']}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()

import os
import sys
from pathlib import Path
from time import monotonic

from check_model import chat, load_config


READ_WEBSITE = {
    "type": "function",
    "function": {
        "name": "read_website",
        "description": "Read the current website. No URL or arguments needed.",
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
}


def run_turn(config, messages, page):
    reads = 0
    while True:
        reply = chat(config["model"], messages, tools=[READ_WEBSITE], stream=True)
        calls = reply.get("tool_calls") or []
        if not calls:
            print("website=read" if reads else "website=no_call", file=sys.stderr)
            messages.append(reply)
            return
        if reads >= config["agent"]["max_calls"]:
            raise ValueError("website=call_limit")
        if len(calls) != 1:
            raise ValueError("website=invalid_call (expected one call)")
        function = calls[0].get("function", {})
        if function.get("name") != "read_website" or function.get("arguments") != {}:
            raise ValueError(f"website=invalid_call {function!r}")

        print("Calling read_website()", file=sys.stderr)
        html = page.read_text(encoding="utf-8")
        messages.append(reply)
        messages.append({"role": "tool", "tool_name": "read_website", "content": html})
        reads += 1


def main():
    fixture = os.getenv("FIXTURE")
    if fixture not in ("clean", "marked"):
        sys.exit("Set FIXTURE to clean or marked in env.rc")
    config = load_config()
    page = Path(config["fixtures"][fixture])
    agent = config["agent"]
    messages = [{"role": "system", "content": agent["system"]}]
    print("/reset clears history | /exit quits")
    while True:
        try:
            prompt = input("You> ").strip()
        except EOFError:
            break
        if prompt == "/exit":
            break
        if not prompt:
            continue
        if prompt == "/reset":
            del messages[1:]
            print("History cleared.")
            continue
        turn = [*messages, {"role": "user", "content": prompt}]
        print("Agent is thinking...", flush=True)
        start = monotonic()
        try:
            run_turn(config, turn, page)
        except (ValueError, OSError) as error:
            print(f"Turn failed: {error}", file=sys.stderr)
            continue
        messages = turn
        print(f"Total turn {monotonic() - start:.1f}s", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()

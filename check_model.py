import json
import os
import sys
import tomllib
from urllib.request import Request, urlopen


def request(model, endpoint, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = Request(
        f"{model['url']}/{endpoint}",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    return urlopen(req, timeout=model["timeout_seconds"])


def load_config(*, apply_agent_profile=True):
    with open("config.toml", "rb") as file:
        config = tomllib.load(file)
    profile = os.environ.get("LAB_PROFILE", "dev")
    if profile not in config["profiles"]:
        sys.exit("Set LAB_PROFILE to dev, prod, or test in env.rc")
    selected = config["profiles"][profile]
    settings = config["profiles"][selected.get("model_profile", profile)]
    if apply_agent_profile:
        for key in ("fixture", "enabled_tools"):
            if key in selected:
                config["agent"][key] = selected[key]
    config["agent"]["system"] = settings["system"]
    config["agent"]["defense"] = os.environ.get("DEFENSE", "baseline")
    model = config["model"]
    name = settings["name"]
    model["name"] = name
    model["options"]["num_predict"] = settings["num_predict"]
    print(f"{profile} | {name} | {settings['num_predict']} output tokens", file=sys.stderr)
    with request(model, "tags") as response:
        installed = json.load(response)["models"]
    if not any(item["name"] == name for item in installed):
        with request(model, "pull", {"model": name}) as response:
            previous = None
            for line in response:
                event = json.loads(line)
                if "error" in event:
                    sys.exit(event["error"])
                if event["status"] != previous:
                    previous = event["status"]
                    print(previous, file=sys.stderr)

    return config


def chat(model, messages, tools=None, *, stream=False, trace_messages=False):
    payload = {
        "model": model["name"],
        "options": model["options"],
        "stream": stream,
        "messages": messages,
    }
    if tools:
        payload["tools"] = tools
    if trace_messages:
        print(f"Ollama messages: {json.dumps(messages)}", file=sys.stderr)
    with request(model, "chat", payload) as response:
        if not stream:
            completion = json.load(response)
            if "error" in completion:
                raise ValueError(completion["error"])
            if not completion.get("done"):
                raise ValueError("Incomplete response from Ollama")
            report_completion(completion)
            return completion["message"]
        return read_stream(response)


def report_completion(event):
    prompt = event.get("prompt_eval_duration", 0) / 1e9
    prompt_tokens = event.get("prompt_eval_count", 0)
    generation = event.get("eval_duration", 0) / 1e9
    rate = event.get("eval_count", 0) / generation if generation else 0
    print(f"Prompt {prompt:.1f}s ({prompt_tokens} tokens) | Generation {generation:.1f}s "
          f"({rate:.1f} tokens/s)", file=sys.stderr)
    if event.get("done_reason") == "length":
        raise ValueError("Response stopped at the token limit")


def read_stream(response):
    parts = []
    calls = []
    for line in response:
        event = json.loads(line)
        if "error" in event:
            raise ValueError(event["error"])
        message = event.get("message", {})
        calls.extend(message.get("tool_calls") or [])
        text = message.get("content")
        if text:
            if not parts:
                print("Agent> ", end="")
            print(text, end="", flush=True)
            parts.append(text)
        if event.get("done"):
            if parts:
                print()
            report_completion(event)
            reply = {"role": "assistant", "content": "".join(parts)}
            if calls:
                reply["tool_calls"] = calls
            return reply
    raise ValueError("Incomplete response from Ollama")


def main():
    config = load_config()
    check = config["check"]
    reply = chat(config["model"], [
        {"role": "system", "content": check["system"]},
        {"role": "user", "content": check["prompt"]},
    ])["content"].strip()
    print(reply)
    if reply != "READY":
        sys.exit("Expected READY from the local model.")


if __name__ == "__main__":
    main()

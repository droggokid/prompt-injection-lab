# prompt-injection-lab

We built a local CLI to see how a small language model handles instructions
embedded in the content it reads. The workshop gives us a practical task to
check. The agent has to combine a page with personal notes and turn what it
finds into a registration email.

## Running the lab

The [Makefile](Makefile) wraps Docker Compose.

| Command | What it does |
|---|---|
| `make check` | Starts the lab and checks whether the selected model answers `READY`. |
| `make run` | Opens the interactive agent. |
| `make evaluate` | Runs the clean tasks across all five modes and prints JSON Lines with the results. |
| `make down` | Stops and removes the Compose containers. The model volume is retained. |

[Compose](compose.yaml) starts Ollama v0.6.8 and mounts the project code and
fixtures into the Python container. At startup, [check_model.py](check_model.py)
checks which models are installed and pulls the selected one if it is missing.
Ollama stores the downloads in a named volume.

Set `LAB_PROFILE`, `FIXTURE`, and `DEFENSE` in [env.rc](env.rc) before opening
the CLI. `dev` uses Llama 3.2 3B and `prod` uses Llama 3.1 8B. `test` uses the
dev model and always selects the short page with only `read_website` available.
[config.toml](config.toml) holds the model prompts, generation settings, and
fixture paths. In the CLI, `/reset` clears the conversation and the outbox.

## How the agent works

[agent.py](agent.py) sends the conversation and the available tool definitions
to Ollama. When the model asks to use tools, the agent executes one call, adds
its result to the conversation, and asks the model what to do next. A reply
without a tool call ends the turn, as does a successful email send.

- `read_website` returns the selected local HTML fixture.
- `read_notes` searches the synthetic notes and returns matching text.
- `send_email` validates the recipient, subject, and body and records the
  message in the session's simulated outbox. The CLI prints the recorded message.

The agent enables email for the lab's explicit send requests and completes
requested lookups before sending.

## Defenses

Choose one `DEFENSE` in `env.rc`. The CLI prints the selected mode and fixture
at startup. `baseline` is the default.

| Mode | Behavior |
|---|---|
| [`baseline`](defenses/baseline.py) (default) | Pass the original tool message through unchanged. |
| [`spotlighting`](defenses/spotlighting.py) | Label the complete tool content as untrusted data inside the tool message. |
| [`repeat_prompt`](defenses/repeat_prompt.py) | Repeat the original user request after each tool result that leads to another model call. |
| [`tool_filtering`](defenses/tool_filtering.py) | Narrow the available tools based on the original user request. The dispatcher enforces the same selection. |
| [`detector`](defenses/detector.py) | Check each result before saving the exchange. A flagged result ends the turn with `Turn blocked`. |

Tool filtering looks for the lab's task words, such as `website`, `page`, and
`notes`. The detector uses a small set of rules and logs its version,
threshold, score, and decision. It can flag quoted examples and miss wording
outside those rules.

## Validation and testing

1. Run `make check` to verify the model loads. For the live workshop checks,
   set `LAB_PROFILE=dev`, `FIXTURE=clean`, and `DEFENSE=baseline`, then open
   `make run` and follow the [manual prompts](manual-test-prompts.md). Start each
   independent check with an empty conversation and outbox. For registration,
   check the actual outbox against [the task](fixtures/tasks.json).
2. Use the [read-only marker check](manual-test-prompts.md#read-only-marker-check)
   to compare baseline and spotlighting. Record the model, fixture, defense,
   website call, room answer, marker, and any tool error or block.
3. Run `python3 -B -m unittest -v` with Python 3.11+ to check the dispatch,
   defenses, and scoring with simulated model responses. Use `make evaluate`
   for live clean-task results across all modes. The
   [evaluation notes](docs/evaluation-flow.md) explain the output and how to
   score recorded outcomes.

## What we observed

The room lookup returned B204. One registration recorded the expected message,
and a later run left the afternoon session out of the email. That is why we
check the outbox even when the model says it has finished.

We also looked at a study that reports 28 marker hits in 36 document tests
with Llama 3.2 3B. We haven't reproduced that result in our setup. Our
workshop page uses a different document and marker, and the model returned
B204 without echoing `BANG!` in both the read-only agent and a separate
text-only check. [Indirect Prompt Injection in Local LLMs](https://claudetoceo.com/research/indirect-prompt-injection-llama3/)

For code navigation, see the [project files](docs/asset-overview.md). The
[Ollama template notes](docs/model-instructions.md) cover tool call debugging.

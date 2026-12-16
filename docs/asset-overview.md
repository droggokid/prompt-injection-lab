# Project files

See the [README](../README.md) for the setup and handoff.

| File | What it does |
|---|---|
| [`check_model.py`](../check_model.py) and [`config.toml`](../config.toml) | Resolve model profiles, pull missing models, and call the Ollama chat API. |
| [`agent.py`](../agent.py) and [`tools/`](../tools/) | Run the CLI and tool loop, read fixtures, and write to the simulated outbox. |
| [`defenses/`](../defenses/) | Select a mode and apply its behavior to tool availability, tool results, or the conversation. |
| [`fixtures/`](../fixtures/) | Store the HTML, synthetic notes, and task expectations. |
| [`evaluate.py`](../evaluate.py) and [`scoring.py`](../scoring.py) | Run clean tasks, score the outbox, and report detector and recorded security outcomes. |

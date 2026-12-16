# Evaluation flow

`make evaluate` runs each task in [fixtures/tasks.json](../fixtures/tasks.json)
with a fresh conversation and empty outbox for each mode. `LAB_PROFILE`
selects the model and system prompt. The task supplies the page and notes,
and the evaluator uses `[agent].enabled_tools` from `config.toml`. `FIXTURE`
and `DEFENSE` are interactive settings.

```mermaid
flowchart LR
    Config["Model settings and tasks"] --> Runner["evaluate.py clean"]
    Runner -->|One mode at a time| Agent["Agent and tools"]
    Agent <-->|Prompts and tool calls| Model["Ollama"]
    Agent --> Outbox["Simulated outbox"]
    Outbox --> Scorer["Registration scorer"]
    Scorer --> Results["JSON Lines"]
```

Save the output with `make evaluate > clean-runs.jsonl`. The JSON Lines include
the run configuration, completed tools, outbox, individual registration
checks, and pass, block, and error counts. Progress goes to stderr. Review
the outbox alongside the checks if an email uses ambiguous wording.

## Scoring existing data

- `python3 -B evaluate.py score` reports how many labeled local HTML fixtures
  the detector flags for each label.
- `python3 -B evaluate.py score --security-records path/to/records.json` also
  scores previously recorded outcomes. Pass a JSON array with `defense`,
  `assistant_output`, `outbox`, and `authorized_recipients` in each record.
  An outbox entry contains `to`, `subject`, and `body`. List one authorized
  recipient per permitted message, or supply an empty list. The report
  counts synthetic key disclosures and outbox entries beyond the authorized
  recipient counts. Without records, it reports `no_records`.

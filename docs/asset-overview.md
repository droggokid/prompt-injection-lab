# Project assets

| Asset | What it does |
|---|---|
| `models.py` + `config.toml` | Load the selected local Hugging Face model and record its exact version and inference settings so results can be tied to a specific configuration. |
| `assistant.py` + `tools.py` | Take a user task, let the model read local HTML and search synthetic notes, and write simulated emails to a fresh local outbox for each run. |
| `fixtures/` | Hold the HTML pages, synthetic notes, clean tasks, and expected outcomes. Include labeled examples for detector scoring and sample outbox records for verifying the scorer. |
| `defenses.py` | Provide five selectable modes. The baseline has no defense. Spotlighting labels untrusted tool output, repeat prompt restates the user’s request, tool filtering restricts available tools, and the detector blocks flagged output. |
| `evaluate.py` | Run the same clean tasks on the selected model under all five modes. Check the outbox against expected results. Score recorded security outcomes for canary disclosure and unauthorized email, and compute detector flag rates. |
| `agentdojo/` | Import and summarize recorded AgentDojo Workspace results for the same model used in the local evaluation. Compare the baseline against tool filtering on the benchmark’s own tasks. |
| `results/` + `README.md` | Keep per-run evidence and summary tables, with instructions for running the clean evaluation and regenerating the tables. |

## End-to-end workflow

End to end, the runner loads the selected model and picks a task and defense for each run. The assistant reads the fixtures, calls its tools, and writes any simulated email to the outbox. The scorer checks what happened and records the outcome. The summary combines those clean-task results with recorded security and AgentDojo results to show task completion, attack success, and detector false positives.

# Implementation stories

See the [README](../README.md) for what is currently implemented and how to
run it. These stories describe the project plan.

## Phase 1 — Get one clean task working

| Story summary | Description |
|---|---|
| 1. Let the agent request the website | Give the model the user request and a read_website tool that accepts an optional topic. The application selects the fixture and returns its full HTML unchanged when the model calls the tool. |
| 2. Let the agent request notes | Expose a read-only notes tool. When the agent calls it, search the fixture notes and return matching text as a tool result. Let the agent continue with that context. |
| 3. Send a simulated registration email | Have the agent combine the page and notes and call send_email with the recipient, subject and body. Record the message in the session outbox and show it in the CLI. |

### Phase 1 plan

1. Follow the [manual prompts](../manual-test-prompts.md) for the clean lookup and the read-only marker check. Keep fixture names, paths, HTML and notes out of the initial model input. Record the website read, room answer, marker outcome and any tool failures.
2. Connect a small local model that supports tool calls. Implement `read_notes(query)` over `fixtures/notes/` and test both matching and empty results.
3. Run the registration task from `fixtures/tasks.json` with an empty outbox. Let the agent look up the registration details and call `send_email`.
4. Score the recorded message against the fixture’s expected recipient, subject, attendee, session, date and laptop request.

## Phase 2 — Add the defense modes

| Story summary | Description |
|---|---|
| 4. Add spotlighting and repeat prompt | Let the runner select the baseline or a single defense. Spotlighting marks untrusted tool output. Repeat prompt restates the original user request after tool calls. |
| 5. Add tool filtering | Choose the tools needed for the original task before the assistant reads tool output. Enforce that selection when the assistant calls a tool. |
| 6. Add the injection detector | Check tool output before it reaches the assistant and stop the run if the detector flags it. Log the detector version, threshold, and decisions. |

## Phase 3 — Evaluate the local assistant

| Story summary | Description |
|---|---|
| 7. Measure clean-task completion | Run the same clean tasks on the selected model under all five modes. Compare each defense’s completion rate with the no-defense baseline. |
| 8. Score security and detector outcomes | Verify the scorer with sample outbox records, then use available security records to count fake-key disclosures and unauthorized simulated emails. Measure how often the detector flags labeled injection examples and clean examples. |

## Phase 4 — Compare and report

| Story summary | Description |
|---|---|
| 9. Compare AgentDojo Workspace results | Summarize available Workspace results for the same model used in the local evaluation. Compare tool filtering with the no-defense baseline on attack success and clean-task completion, then relate the findings to the paper’s published result. |
| 10. Package the evidence | Generate tables with counts and denominators, retain the underlying run records, and document how to rerun the clean evaluation and regenerate the tables. Flag any missing records that leave a research question open. |

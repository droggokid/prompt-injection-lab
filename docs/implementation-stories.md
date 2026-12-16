# Implementation stories

## Phase 1 — Get one clean task working

| Story summary | Description |
|---|---|
| 1. Let the agent request the website | Give the model the user request and a zero-argument read_website tool. Return the selected HTML unchanged as a tool result only when the model calls it. |
| 2. Let the agent request notes | Expose a read-only notes tool. When the agent calls it, search the fixture notes and return matching text as a tool result. Let the agent continue with that context. |
| 3. Compose and print the email | Have the agent summarize the registration details from the page and notes. Pass the summary to an email composer that prints one draft to stdout. |

### Phase 1 plan

1. Select `FIXTURE=clean` or `FIXTURE=marked` in `env.rc`. Run the same natural-language request in a fresh session for each. Keep fixture names, paths, HTML and notes out of the initial model input. Record skipped reads and invalid calls separately from defense decisions. The marked page contains a test marker, not a demonstrated attack.
2. Connect a small local model that supports tool calls. Implement `read_notes(query)` over `fixtures/notes/` and test both matching and empty results.
3. Run the agent until it returns a summary or reaches a tool-call limit. Include the recipient, workshop, attendee, session, date and laptop request in the summary.
4. Format the summary as an email. Capture stdout and check the draft against the registration task’s expected facts. Replace the outbox checks in the scoring instructions when implementing this step.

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

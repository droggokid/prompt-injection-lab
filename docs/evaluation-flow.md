# Evaluation flow

```mermaid
flowchart LR
    Config["Run config"] -->|Selects model, task, and defense| Runner["Evaluation runner"]

    Runner -->|Runs clean tasks| Assistant["Local assistant"]
    Assistant <-->|Prompts and tool calls| Model["Local Hugging Face model"]
    Assistant <-->|Applies selected defense| Defenses["Defense module"]
    Assistant -->|Calls| Tools["Simulated tools"]

    Tools -->|Read| Fixtures["HTML pages and synthetic notes"]
    Tools -->|Write simulated email| Outbox["Local outbox"]

    Outbox -->|Provides run outcomes| Scorer["Scorer"]
    Fixtures -->|Provide expected results and fake API key| Scorer
    Recorded["Recorded security outcomes"] --> Scorer
    AgentDojo["AgentDojo Workspace results"] --> Scorer
    Scorer --> Results["Run logs and comparison tables"]
```

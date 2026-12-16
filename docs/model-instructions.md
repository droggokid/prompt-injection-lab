# Model instructions and the Ollama template

The selected profile in `config.toml` supplies the agent system prompt. Ollama inserts it into the model's chat template, which adds its own instructions and controls how messages appear to the model.

Use this command to inspect the dev model's installed template.

```bash
docker compose exec ollama ollama show \
  llama3.2:3b-instruct-q4_K_M --template
```

## What the dev template adds

- The system section includes the configured prompt. When tools are available, the template adds an instruction to use tool responses when answering the original question.
- When the final conversation message is from the user, the template lists the tool schemas and asks for a JSON function call with `name` and `parameters`.
- Tool results appear in `ipython` messages. The template renders the result text and omits the tool name from that message. The preceding assistant message contains the tool call.

The JSON shown in the template is the format requested from the model. The Python agent executes only structured calls returned by Ollama through `tool_calls`. Call-like JSON printed as plain text stays in the reply.

Check the installed template when investigating missing or malformed tool calls. The dev and prod profiles use different model builds, so inspect each build before assuming its template works the same way.

## Diagnose website tool calls

The Compose stack pins Ollama v0.6.8. Tool calls use buffered responses by default because Ollama added streaming support for tool calls in [v0.8.0](https://github.com/ollama/ollama/releases/tag/v0.8.0).

For an isolated website check, set `enabled_tools = ["read_website"]` under `[agent]` in `config.toml`, select the clean fixture in `env.rc`, and use the website lookup prompt in the manual tests. The CLI reports Ollama's prompt token count for each request. When `trace_messages = true`, stderr also includes the full messages sent to Ollama, including any tool results. The trace shows the submitted input. The token count on its own cannot establish which content fit into the context window.

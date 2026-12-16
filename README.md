# prompt-injection-lab

Set `LAB_PROFILE` in `env.rc` to `dev` (Llama 3.2 3B, 256 output tokens) or `prod` (Llama 3.1 8B, 512 output tokens). Both `make check` and `make run` load it automatically.

- Use the existing HTML as already parsed web content. Skip scraping and parsing.
- Set `FIXTURE=clean` or `FIXTURE=marked` in `env.rc`. The agent decides when to call `read_website()`.
- Let the local agent read notes on demand.
- Print the email draft to stdout without sending it.

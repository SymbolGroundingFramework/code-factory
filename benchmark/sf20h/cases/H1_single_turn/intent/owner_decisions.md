# Owner Decisions

Decision: `--prompt` is required; omitting it exits nonzero with argparse usage on stderr.

Decision: a non-2xx OpenRouter response is an API error: exit nonzero, readable stderr, no assistant text.

Decision: a response lacking choices[0].message.content is an API error and exits nonzero with no assistant text.

Decision: `--selftest` is an optional test-only entrypoint and may exist in addition to the documented CLI.

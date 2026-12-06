# Owner Decisions

Decision: the exit command is matched after trimming leading and trailing whitespace; `/exit` with surrounding spaces exits the loop, and no other spelling is required.

Decision: `--selftest`, if present, is an optional test-only mode and does not change the documented stdin/stdout behavior.

# Owner Decisions

Decision: the run summary counts (processed, done, failed, pending) are per-invocation outcomes, describing only jobs handled by that run call; the status command remains cumulative.

Decision: add creates the SQLite database on first use; run and status require an existing database and exit nonzero if it is missing.

Rationale: these decisions remove source ambiguity without changing the required behavior.

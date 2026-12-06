# Owner Decisions

Decision: the plan is JSON with a top-level `tasks` array; each task has `id`, `op` (`write` or `append`), `path`, `text`, and `depends_on`.

Decision: tasks execute in dependency order, at most N pending tasks per invocation; `--out` is the base directory for all task paths.

Decision: state is JSON recording completed task IDs; it is updated atomically after each task.

Decision: the CLI prints exactly `{"status": "paused"|"complete", "completed": [...]}` and exits 0 for valid plans.

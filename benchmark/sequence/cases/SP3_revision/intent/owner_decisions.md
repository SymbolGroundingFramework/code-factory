# Owner Decisions

Decision: the plan file is a JSON object with a top-level `tasks` array, not a bare list.

Decision: the revision file is a JSON object with `failed_task` and a `replacement` array of task objects.

Decision: the supported ops are `write`, `append`, and `require`; `require` succeeds only when the named relative path exists under `--out`, otherwise it fails and triggers revision.


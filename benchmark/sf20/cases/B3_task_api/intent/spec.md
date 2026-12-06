# Task REST API

Goal: a small local HTTP API for tasks, standard library only.

Start:

```
python -m tasksapi --port PORT
```

Requirements:

- Bind 127.0.0.1 on the given port. Responses are JSON with
  `Content-Type: application/json`.
- `GET /tasks` returns `[]` initially, then all tasks in creation order.
- `POST /tasks` with JSON `{"title": "..."}` creates a task, returns HTTP 201
  and `{"id": N, "title": "...", "done": false}`. Missing/blank title returns
  HTTP 400 with a JSON `{"error": "..."}`.
- `GET /tasks/{id}` returns the task or HTTP 404 JSON error.
- `PATCH /tasks/{id}` with `{"done": true}` updates and returns the task.
- `DELETE /tasks/{id}` removes it and returns HTTP 204 with no body.
- Unknown routes return HTTP 404 JSON error.
- State is in memory; no external services, no network access beyond the local
  listener. Standard library only.

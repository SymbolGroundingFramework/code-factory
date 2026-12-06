# Browser Task Board

Goal: a small task board with an HTTP API and a browser UI.

Invocation:

```
python -m taskboard --port PORT
```

Requirements:

- Serve on 127.0.0.1:PORT, in memory.
- `GET /` returns an HTML page containing an input with id `title`, a button
  with id `add`, and a list with id `tasks`.
- Page JavaScript loads `GET /api/tasks` and renders each task as
  `<li data-id="N">TITLE</li>` inside `#tasks`. Submitting the form creates a
  task through `POST /api/tasks` and re-renders.
- `GET /api/tasks` returns a JSON array of `{"id": N, "title": "...", "done": false}`.
- `POST /api/tasks` with `{"title": "..."}` returns 201 and the created task.
  Blank/missing title returns 400 with a JSON error.
- `PATCH /api/tasks/{id}` with `{"done": true}` updates and returns the task.
- Unknown API route or id returns 404 JSON.
- No external assets, fonts, scripts or network URLs. Standard library only.

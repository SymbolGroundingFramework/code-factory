# Browser Notes

Goal: a one-screen notes app with add, delete and search.

Invocation:

```
python -m notesapp --port PORT
```

Requirements:

- Serve on 127.0.0.1:PORT, in memory.
- `GET /` returns HTML with input id `title`, button id `add`, input id `search`,
  and list id `notes`.
- Page JavaScript loads `GET /api/notes` and renders each note as
  `<li data-id="N">` containing the title and a button with class `delete`.
- Clicking `#add` posts the title to `POST /api/notes` and re-renders.
  Blank title is rejected with HTTP 400.
- Typing in `#search` filters visible notes client-side by case-insensitive
  substring; no server round trip is required.
- Clicking a `.delete` button calls `DELETE /api/notes/{id}` and re-renders.
- API: `GET /api/notes` returns `[{"id": N, "title": "..."}]`;
  `POST /api/notes` returns 201 with the note; `DELETE /api/notes/{id}` returns
  204; unknown id returns 404 JSON.
- No external assets or network URLs. Standard library only.

# Speech to Text Dashboard

This is a compact implementation of the Procucev AI hiring assignment. It provides a real-time speech-to-text web app with a transcription dashboard and CRUD operations backed by a relational database.

## Features

- Real-time microphone transcription in supported browsers using the Web Speech API.
- Hindi + English India mode, plus several language presets.
- SQLite relational database for transcription persistence.
- REST API for create, read, update and delete operations.
- Dashboard history view with edit and delete actions.
- No external package installation required.

## Tech Stack

- Frontend: HTML, CSS, JavaScript
- Backend: Python standard library HTTP server
- Database: SQLite

## Run Locally

```bash
python app.py
```

Open:

```text
http://127.0.0.1:8000
```

Use Chrome or Edge for microphone transcription support. If the browser blocks microphone access on plain HTTP, run locally through `127.0.0.1`, which browsers treat as a secure local origin.

## API Endpoints

- `GET /api/transcriptions`
- `GET /api/transcriptions/{id}`
- `POST /api/transcriptions`
- `PUT /api/transcriptions/{id}`
- `DELETE /api/transcriptions/{id}`

Request body for create and update:

```json
{
  "title": "Demo",
  "language": "hi-IN",
  "text": "Namaste, this is a mixed Hindi English transcript."
}
```

## Notes for Submission

The assignment mentions a self-deployed open-source speech-to-text service or a third-party API. This version uses the browser's built-in real-time recognition to keep the demo runnable without secrets, paid accounts or model setup. A production version can replace the recognition layer with Whisper, Vosk, Gemini Live or another streaming speech-to-text provider while keeping the same database and dashboard API.

## GitHub and Deployment

To submit:

```bash
git init
git add .
git commit -m "Build speech to text dashboard"
git branch -M main
git remote add origin https://github.com/<your-user>/<repo-name>.git
git push -u origin main
```

For deployment, use a Python-compatible platform such as Render, Railway, Fly.io or an inexpensive VPS. Set the start command to:

```bash
HOST=0.0.0.0 python app.py
```

The included `Procfile` and `Dockerfile` are ready for common deployment providers.

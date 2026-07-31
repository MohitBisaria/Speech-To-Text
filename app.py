from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
import json
import os
import sqlite3
import time


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DB_PATH = BASE_DIR / "transcriptions.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS transcriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                language TEXT NOT NULL,
                text TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            )
            """
        )


def row_to_dict(row):
    data = dict(row)
    data["created_at"] = int(data["created_at"])
    data["updated_at"] = int(data["updated_at"])
    return data


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/transcriptions":
            self.send_json(self.list_transcriptions())
            return

        if parsed.path.startswith("/api/transcriptions/"):
            item_id = self.parse_id(parsed.path)
            if item_id is None:
                self.send_error(404, "Not found")
                return
            item = self.get_transcription(item_id)
            if item is None:
                self.send_error(404, "Transcription not found")
                return
            self.send_json(item)
            return

        if parsed.path in ("/", "/index.html"):
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/transcriptions":
            self.send_error(404, "Not found")
            return

        payload = self.read_json()
        if payload is None:
            return

        error = self.validate_payload(payload)
        if error:
            self.send_error(400, error)
            return

        now = int(time.time())
        with get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO transcriptions (title, language, text, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    payload["title"].strip(),
                    payload["language"].strip(),
                    payload["text"].strip(),
                    now,
                    now,
                ),
            )
            item_id = cursor.lastrowid

        item = self.get_transcription(item_id)

        self.send_json(item, status=201)

    def do_PUT(self):
        parsed = urlparse(self.path)
        item_id = self.parse_id(parsed.path)
        if item_id is None:
            self.send_error(404, "Not found")
            return

        payload = self.read_json()
        if payload is None:
            return

        error = self.validate_payload(payload)
        if error:
            self.send_error(400, error)
            return

        now = int(time.time())
        with get_connection() as conn:
            cursor = conn.execute(
                """
                UPDATE transcriptions
                SET title = ?, language = ?, text = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    payload["title"].strip(),
                    payload["language"].strip(),
                    payload["text"].strip(),
                    now,
                    item_id,
                ),
            )
            if cursor.rowcount == 0:
                self.send_error(404, "Transcription not found")
                return

        item = self.get_transcription(item_id)

        self.send_json(item)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        item_id = self.parse_id(parsed.path)
        if item_id is None:
            self.send_error(404, "Not found")
            return

        with get_connection() as conn:
            cursor = conn.execute("DELETE FROM transcriptions WHERE id = ?", (item_id,))
            if cursor.rowcount == 0:
                self.send_error(404, "Transcription not found")
                return

        self.send_response(204)
        self.end_headers()

    def list_transcriptions(self):
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, title, language, text, created_at, updated_at
                FROM transcriptions
                ORDER BY updated_at DESC, id DESC
                """
            ).fetchall()
        return [row_to_dict(row) for row in rows]

    def get_transcription(self, item_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT id, title, language, text, created_at, updated_at
                FROM transcriptions
                WHERE id = ?
                """,
                (item_id,),
            ).fetchone()
        return row_to_dict(row) if row else None

    def translate_path(self, path):
        parsed_path = urlparse(path).path
        if parsed_path == "/":
            parsed_path = "/index.html"
        return str(STATIC_DIR / parsed_path.lstrip("/"))

    def parse_id(self, path):
        prefix = "/api/transcriptions/"
        if not path.startswith(prefix):
            return None
        try:
            return int(path[len(prefix) :])
        except ValueError:
            return None

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, json.JSONDecodeError):
            self.send_error(400, "Invalid JSON")
            return None
        return payload

    def validate_payload(self, payload):
        required = ("title", "language", "text")
        if not all(isinstance(payload.get(field), str) for field in required):
            return "title, language and text are required"
        if not payload["title"].strip():
            return "title cannot be empty"
        if not payload["language"].strip():
            return "language cannot be empty"
        if not payload["text"].strip():
            return "text cannot be empty"
        return None

    def send_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    init_db()
    port = int(os.environ.get("PORT", "8000"))
    default_host = "0.0.0.0" if "PORT" in os.environ else "127.0.0.1"
    host = os.environ.get("HOST", default_host)
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Speech-to-text app running at http://{host}:{port}")
    print("Press Ctrl+C to stop.")
    server.serve_forever()


if __name__ == "__main__":
    main()

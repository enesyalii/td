"""Local event-management server for the Tery publishing bot."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "dates.db"


def open_database() -> sqlite3.Connection:
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT ''
        )
        """
    )
    connection.commit()
    return connection


class EventHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    def send_json(self, value, status=HTTPStatus.OK):
        payload = json.dumps(value).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None

    def do_GET(self):
        if urlparse(self.path).path == "/api/events":
            with open_database() as connection:
                events = [dict(row) for row in connection.execute(
                    # `rowid` also works with the original three-column database.
                    "SELECT rowid AS id, date, title, description FROM events ORDER BY date, rowid"
                )]
            return self.send_json(events)
        return super().do_GET()

    def do_POST(self):
        if urlparse(self.path).path != "/api/events":
            return self.send_error(HTTPStatus.NOT_FOUND)
        data = self.read_json()
        if not isinstance(data, dict):
            return self.send_json({"error": "Send a valid JSON event."}, HTTPStatus.BAD_REQUEST)

        date = str(data.get("date", "")).strip()
        title = str(data.get("title", "")).strip()
        description = str(data.get("description", "")).strip()
        if not date or not title:
            return self.send_json({"error": "Date and title are required."}, HTTPStatus.BAD_REQUEST)
        try:
            datetime.fromisoformat(date)
        except ValueError:
            return self.send_json({"error": "Use a valid date and time."}, HTTPStatus.BAD_REQUEST)

        with open_database() as connection:
            cursor = connection.execute(
                "INSERT INTO events (date, title, description) VALUES (?, ?, ?)",
                (date, title, description),
            )
            event = dict(connection.execute(
                "SELECT rowid AS id, date, title, description FROM events WHERE rowid = ?",
                (cursor.lastrowid,),
            ).fetchone())
        return self.send_json(event, HTTPStatus.CREATED)

    def do_DELETE(self):
        path = urlparse(self.path).path
        if not path.startswith("/api/events/"):
            return self.send_error(HTTPStatus.NOT_FOUND)
        try:
            event_id = int(path.rsplit("/", 1)[1])
        except ValueError:
            return self.send_json({"error": "Invalid event ID."}, HTTPStatus.BAD_REQUEST)

        with open_database() as connection:
            deleted = connection.execute("DELETE FROM events WHERE rowid = ?", (event_id,)).rowcount
        if not deleted:
            return self.send_json({"error": "Event not found."}, HTTPStatus.NOT_FOUND)
        return self.send_json({"deleted": event_id})


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8000), EventHandler)
    print("Event manager running at http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()

from __future__ import annotations

import json
import mimetypes
import traceback
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .config import settings
from .ifin_client import IfinClient


ROOT = Path(__file__).resolve().parent.parent
WEB_ROOT = ROOT / "web"


class AppContext:
    def __init__(self) -> None:
        self.client = IfinClient(settings)

    def live_data(self, trade_date: str | None, symbols: list[str] | None) -> dict:
        payload = self.client.fetch_high_frequency_snapshot(trade_date, symbols)
        return {**payload, "demo_mode": settings.demo_mode, "count": len(payload["results"])}


CTX = AppContext()


class Handler(BaseHTTPRequestHandler):
    def end_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/analyze":
            query = parse_qs(parsed.query)
            trade_date = first(query.get("date"))
            symbols = split_symbols(first(query.get("symbols")))
            self.handle_json(lambda: CTX.live_data(trade_date, symbols))
            return
        if parsed.path == "/api/health":
            self.send_json({
                "ok": True,
                "demo_mode": False,
                "live_only": True,
                "has_live_token": settings.has_live_token,
                "base_url": settings.base_url,
            })
            return
        self.serve_static(parsed.path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/sync":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        body = self.read_json()
        trade_date = str(body.get("date") or "2026-06-26")
        symbols = split_symbols(body.get("symbols"))
        self.handle_json(lambda: CTX.live_data(trade_date, symbols))

    def handle_json(self, fn) -> None:
        try:
            self.send_json(fn())
        except Exception as exc:
            traceback.print_exc()
            self.send_json({"ok": False, "error": str(exc)}, status=500)

    def read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def send_json(self, payload: dict, status: int = 200) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store, max-age=0")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def serve_static(self, path: str) -> None:
        rel = "index.html" if path in ("", "/") else path.lstrip("/")
        file_path = (WEB_ROOT / rel).resolve()
        if WEB_ROOT.resolve() not in file_path.parents and file_path != WEB_ROOT.resolve():
            self.send_error(HTTPStatus.FORBIDDEN)
            return
        if not file_path.exists() or not file_path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        data = file_path.read_bytes()
        content_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        if file_path.suffix in {".html", ".js", ".css"}:
            self.send_header("Cache-Control", "no-store, max-age=0")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt: str, *args: object) -> None:
        print(f"{self.address_string()} - {fmt % args}")


def first(values: list[str] | None) -> str | None:
    return values[0] if values else None


def split_symbols(value: str | list[str] | None) -> list[str] | None:
    if value is None:
        return None
    raw = ",".join(value) if isinstance(value, list) else value
    normalized = raw.replace("\uff0c", ",").replace("\u3001", ",").replace(";", ",")
    symbols = [item.strip() for item in normalized.split(",") if item.strip()]
    return symbols or None


def run(host: str = "127.0.0.1", port: int = 8765) -> None:
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"iFin A-share analysis server: http://{host}:{port}")
    server.serve_forever()

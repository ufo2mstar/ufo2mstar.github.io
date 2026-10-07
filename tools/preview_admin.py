#!/usr/bin/env python3
"""Localhost helper for `make preview`.

Hugo's server only reads the repo. This process binds 127.0.0.1 and
writes content markdown back when the in-browser editor saves. A later
slice on the same port serves the publisher page's git calls.

The browser page is on the Hugo port and this process is on another, so
mutations require a custom header. That forces a CORS preflight, and the
only allowed page origins are localhost on the Hugo port.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

MAX_BYTES = 1_500_000
HEADER = "X-Blog-Preview"


class HttpError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def content_file(root: pathlib.Path, rel: str) -> pathlib.Path:
    if not isinstance(rel, str) or not rel or rel.startswith(("/", "\\")):
        raise HttpError("path must be a content markdown file")
    parts = pathlib.PurePosixPath(rel)
    if parts.is_absolute() or ".." in parts.parts or parts.suffix != ".md":
        raise HttpError("path must be a content markdown file")
    content = (root / "content").resolve()
    full = (content / pathlib.Path(*parts.parts)).resolve()
    if full != content and content not in full.parents:
        raise HttpError("path must be a content markdown file")
    return full


def read_page(root: pathlib.Path, rel: str) -> str:
    path = content_file(root, rel)
    if not path.is_file():
        raise HttpError("no such page", 404)
    return path.read_text(encoding="utf-8")


def write_page(root: pathlib.Path, rel: str, text: str) -> None:
    if not isinstance(text, str):
        raise HttpError("text must be a string")
    raw = text.encode("utf-8")
    if len(raw) > MAX_BYTES:
        raise HttpError("file is too large", 413)
    path = content_file(root, rel)
    if not path.is_file():
        raise HttpError("no such page", 404)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_bytes(raw)
    os.replace(tmp, path)


def make_handler(root: pathlib.Path, hugo_port: int, assets: pathlib.Path):
    allowed = {
        f"http://127.0.0.1:{hugo_port}",
        f"http://localhost:{hugo_port}",
    }

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            sys.stderr.write("preview-admin  " + (fmt % args) + "\n")

        def _origin_ok(self) -> bool:
            origin = self.headers.get("Origin")
            return origin is None or origin in allowed

        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            origin = self.headers.get("Origin")
            if origin in allowed:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, payload: dict) -> None:
            self._send(status, json.dumps(payload).encode("utf-8"), "application/json")

        def _guard(self) -> bool:
            if not self._origin_ok():
                self._json(403, {"error": "origin is not the local preview"})
                return False
            if self.headers.get(HEADER) != "1":
                self._json(403, {"error": "missing preview header"})
                return False
            return True

        def _read_json(self) -> dict:
            ctype = self.headers.get("Content-Type", "")
            if not ctype.startswith("application/json"):
                raise HttpError("content type must be application/json")
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length < 0 or length > MAX_BYTES + 4096:
                raise HttpError("body is too large", 413)
            raw = self.rfile.read(length)
            try:
                data = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise HttpError("body must be json") from exc
            if not isinstance(data, dict):
                raise HttpError("body must be a json object")
            return data

        def do_OPTIONS(self) -> None:  # noqa: N802
            origin = self.headers.get("Origin")
            self.send_response(204 if origin in allowed else 403)
            if origin in allowed:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Access-Control-Allow-Headers", f"Content-Type, {HEADER}")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Max-Age", "600")
                self.send_header("Vary", "Origin")
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            try:
                self._get()
            except HttpError as exc:
                self._json(exc.status, {"error": str(exc)})

        def _get(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/api/health":
                self._json(200, {"ok": True})
                return
            if parsed.path == "/preview.js":
                body = (assets / "preview.js").read_bytes()
                self._send(200, body, "text/javascript; charset=utf-8")
                return
            if parsed.path == "/api/file":
                if not self._guard():
                    return
                rel = parse_qs(parsed.query).get("path", [""])[0]
                self._json(200, {"path": rel, "text": read_page(root, rel)})
                return
            self._json(404, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            try:
                self._post()
            except HttpError as exc:
                self._json(exc.status, {"error": str(exc)})

        def _post(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path != "/api/file":
                self._json(404, {"error": "not found"})
                return
            if not self._guard():
                return
            data = self._read_json()
            rel = data.get("path", "")
            write_page(root, rel, data.get("text"))
            self._json(200, {"ok": True, "path": rel})

    return Handler


def serve(root: pathlib.Path, host: str, port: int, hugo_port: int) -> None:
    assets = pathlib.Path(__file__).resolve().parent
    httpd = ThreadingHTTPServer((host, port), make_handler(root, hugo_port, assets))
    print(f"preview admin  http://{host}:{port}  (hugo port {hugo_port})", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Local preview editor backend")
    parser.add_argument("--port", type=int, default=1516)
    parser.add_argument("--hugo-port", type=int, default=1515)
    parser.add_argument("--root", type=pathlib.Path, default=None)
    args = parser.parse_args(argv)
    root = (args.root or pathlib.Path(__file__).resolve().parents[1]).resolve()
    if not (root / "content").is_dir():
        print(f"no content dir under {root}", file=sys.stderr)
        return 1
    try:
        serve(root, "127.0.0.1", args.port, args.hugo_port)
    except OSError as exc:
        print(f"preview admin failed to bind 127.0.0.1:{args.port}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

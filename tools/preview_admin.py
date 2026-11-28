#!/usr/bin/env python3
"""Localhost helper for `make preview`.

Hugo's server only reads the repo. This process writes content markdown
back when the in-browser editor saves, and answers the /admin/ publisher
page: status against origin/main, commit, fast-forward pull, and push of
main after make check. That publisher binds 127.0.0.1 only.

`make preview LAN=1` starts `--lan-proxy` on the Hugo port instead. The
phone loads /preview.js and POSTs /api/file on that same origin. Writes
need PREVIEW_TOKEN. Git routes are not on that listener.
"""

from __future__ import annotations

import argparse
import hmac
import http.client
import json
import os
import pathlib
import socket
import socketserver
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

MAX_BYTES = 1_500_000
HEADER = "X-Blog-Preview"
TOKEN_HEADER = "X-Preview-Token"


WANT_NAME = "ufo2mstar"
WANT_EMAIL = "ufo2mstar@gmail.com"
WORKFLOW = "Deploy Hugo site to Pages"


class HttpError(Exception):
    def __init__(self, message: str, status: int = 400, log: str = ""):
        super().__init__(message)
        self.status = status
        self.log = log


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


def git(root: pathlib.Path, args: list[str], timeout: int = 30) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def git_text(root: pathlib.Path, args: list[str], timeout: int = 30) -> str:
    result = git(root, args, timeout)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "git failed").strip()
        raise HttpError(detail, 500)
    return result.stdout.strip()


def author_identity(root: pathlib.Path) -> tuple[bool, str]:
    name = git(root, ["config", "user.name"]).stdout.strip()
    email = git(root, ["config", "user.email"]).stdout.strip()
    return (name == WANT_NAME and email == WANT_EMAIL, f"{name} <{email}>")


def dirty_files(root: pathlib.Path) -> list[dict]:
    result = subprocess.run(
        ["git", "status", "--porcelain=v1", "-z"],
        cwd=root,
        capture_output=True,
        timeout=30,
        check=False,
    )
    if result.returncode != 0:
        raise HttpError(result.stderr.decode() or "git status failed", 500)
    parts = result.stdout.split(b"\0")
    entries: list[dict] = []
    index = 0
    while index < len(parts):
        item = parts[index]
        index += 1
        if not item:
            continue
        status = item[:2].decode()
        path = item[3:].decode()
        if status[:1] in "RC":
            path = parts[index].decode()
            index += 1
        entries.append({"status": status, "path": path})
    return entries


def overview(root: pathlib.Path) -> dict:
    branch = git_text(root, ["branch", "--show-current"])
    head = git_text(root, ["rev-parse", "HEAD"])
    subject = git_text(root, ["log", "-1", "--format=%s"])
    origin = git(root, ["rev-parse", "--verify", "--quiet", "origin/main"])
    ahead = behind = None
    origin_main = None
    if origin.returncode == 0:
        sha = origin.stdout.strip()
        behind_s, ahead_s = git_text(root, ["rev-list", "--left-right", "--count", "origin/main...HEAD"]).split()
        behind, ahead = int(behind_s), int(ahead_s)
        origin_main = {
            "sha": sha,
            "subject": git_text(root, ["log", "-1", "--format=%s", "origin/main"]),
        }
    ok, ident = author_identity(root)
    dirty = dirty_files(root)
    if origin_main is None:
        sync = "no_upstream"
    elif ahead and behind:
        sync = "diverged"
    elif dirty:
        sync = "dirty"
    elif behind:
        sync = "behind"
    elif ahead:
        sync = "ahead"
    else:
        sync = "in_sync"
    return {
        "branch": branch,
        "head": {"sha": head, "subject": subject},
        "origin_main": origin_main,
        "ahead": ahead,
        "behind": behind,
        "sync": sync,
        "dirty": dirty,
        "author_ok": ok,
        "author": ident,
    }


def fetch_origin(root: pathlib.Path) -> dict:
    result = git(root, ["fetch", "origin"], timeout=60)
    if result.returncode != 0:
        raise HttpError((result.stderr or "fetch failed").strip(), 502)
    return overview(root)


def commit_files(root: pathlib.Path, message: str, paths: list) -> dict:
    if not isinstance(message, str) or not message.strip():
        raise HttpError("commit message is required")
    ok, ident = author_identity(root)
    if not ok:
        raise HttpError(f"git author is {ident}. Run make setup so commits stay ufo2mstar.", 409)
    if not isinstance(paths, list) or not paths:
        raise HttpError("pick at least one file")
    current = {item["path"] for item in dirty_files(root)}
    chosen: list[str] = []
    for path in paths:
        if not isinstance(path, str) or path not in current:
            raise HttpError(f"not an uncommitted file: {path}")
        if ".." in pathlib.PurePosixPath(path).parts or path.startswith(("/", "\\")):
            raise HttpError(f"not an uncommitted file: {path}")
        chosen.append(path)
    message = message.strip()
    added = git(root, ["add", "--", *chosen])
    if added.returncode != 0:
        raise HttpError((added.stderr or "git add failed").strip(), 500)
    committed = git(root, ["commit", "-m", message, "--", *chosen])
    if committed.returncode != 0:
        detail = (committed.stderr or committed.stdout or "commit failed").strip()
        raise HttpError(detail, 500)
    state = overview(root)
    state["committed"] = True
    return state


def push_main(root: pathlib.Path, run=subprocess.run) -> dict:
    state = overview(root)
    if state["branch"] != "main":
        label = state["branch"] or "a detached commit"
        raise HttpError(f"On {label}. This page only pushes main.", 409)
    if state["dirty"]:
        raise HttpError("Commit the listed files before pushing.", 409)
    if state["origin_main"] is None:
        raise HttpError("origin/main is not available. Fetch first.", 409)
    if state["behind"]:
        raise HttpError("origin/main has commits this checkout does not. Pull first.", 409)
    if not state["ahead"]:
        return {"ok": True, "pushed": False, "output": "Already in sync with origin/main.", "status": state}
    check = run(["make", "check"], cwd=root, capture_output=True, text=True, timeout=300)
    log = (check.stdout or "") + (check.stderr or "")
    if check.returncode != 0:
        raise HttpError("make check failed", 422, log)
    pushed = run(["git", "push", "origin", "main"], cwd=root, capture_output=True, text=True, timeout=120)
    output = (pushed.stdout or "") + (pushed.stderr or "")
    if pushed.returncode != 0:
        raise HttpError(output.strip() or "push failed", 502, log)
    return {"ok": True, "pushed": True, "output": output, "check": log, "status": overview(root)}


def pull_main(root: pathlib.Path) -> dict:
    state = overview(root)
    if state["branch"] != "main":
        raise HttpError("This page only pulls main.", 409)
    if state["dirty"]:
        raise HttpError("Commit or set aside changes before pulling.", 409)
    if state["origin_main"] is None:
        raise HttpError("origin/main is not available. Fetch first.", 409)
    if state["ahead"] and state["behind"]:
        raise HttpError("Local main and origin/main have diverged. Fix that in a terminal.", 409)
    if not state["behind"]:
        return {"ok": True, "pulled": False, "output": "Nothing to pull.", "status": state}
    result = git(root, ["pull", "--ff-only", "origin", "main"], timeout=120)
    output = (result.stdout or "") + (result.stderr or "")
    if result.returncode != 0:
        raise HttpError(output.strip() or "pull failed", 502)
    return {"ok": True, "pulled": True, "output": output, "status": overview(root)}


def action_runs(root: pathlib.Path) -> dict:
    result = subprocess.run(
        [
            "gh", "run", "list",
            "--workflow", WORKFLOW,
            "--limit", "8",
            "--json", "databaseId,status,conclusion,headSha,displayTitle,url,createdAt,event,headBranch",
        ],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if result.returncode != 0:
        raise HttpError((result.stderr or result.stdout or "gh failed").strip(), 502)
    try:
        runs = json.loads(result.stdout or "[]")
    except json.JSONDecodeError as exc:
        raise HttpError("gh returned unexpected output", 502) from exc
    return {"runs": runs}


def token_ok(presented: str | None, expected: str) -> bool:
    if not expected or not presented:
        return False
    return hmac.compare_digest(presented.encode(), expected.encode())


def make_handler(root: pathlib.Path, hugo_port: int, assets: pathlib.Path):
    allowed = {
        f"http://127.0.0.1:{hugo_port}",
        f"http://localhost:{hugo_port}",
    }
    busy = threading.Lock()

    def hold() -> None:
        if not busy.acquire(blocking=False):
            raise HttpError("a publish action is running", 409)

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
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length < 0 or length > MAX_BYTES + 4096:
                raise HttpError("body is too large", 413)
            raw = self.rfile.read(length) if length else b""
            ctype = self.headers.get("Content-Type", "")
            if not ctype.startswith("application/json"):
                raise HttpError("content type must be application/json")
            try:
                data = json.loads(raw.decode("utf-8")) if raw else {}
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

        def _fail(self, exc: HttpError) -> None:
            body = {"error": str(exc)}
            if exc.log:
                body["log"] = exc.log
            self._json(exc.status, body)

        def do_GET(self) -> None:  # noqa: N802
            try:
                self._get()
            except HttpError as exc:
                self._fail(exc)

        def _get(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/api/health":
                self._json(200, {"ok": True})
                return
            if parsed.path == "/preview.js":
                body = (assets / "preview.js").read_bytes()
                self._send(200, body, "text/javascript; charset=utf-8")
                return
            if not self._guard():
                return
            if parsed.path == "/api/file":
                rel = parse_qs(parsed.query).get("path", [""])[0]
                self._json(200, {"path": rel, "text": read_page(root, rel)})
                return
            if parsed.path == "/api/status":
                payload = overview(root)
                payload["busy"] = busy.locked()
                self._json(200, payload)
                return
            if parsed.path == "/api/actions":
                self._json(200, action_runs(root))
                return
            self._json(404, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            try:
                self._post()
            except HttpError as exc:
                self._fail(exc)

        def _post(self) -> None:
            parsed = urlparse(self.path)
            data = self._read_json()
            if not self._guard():
                return
            if parsed.path not in ("/api/file", "/api/fetch", "/api/commit", "/api/push", "/api/pull"):
                self._json(404, {"error": "not found"})
                return
            hold()
            try:
                if parsed.path == "/api/file":
                    write_page(root, data.get("path", ""), data.get("text"))
                    self._json(200, {"ok": True, "path": data.get("path", "")})
                elif parsed.path == "/api/fetch":
                    self._json(200, fetch_origin(root))
                elif parsed.path == "/api/commit":
                    self._json(200, commit_files(root, data.get("message", ""), data.get("paths", [])))
                elif parsed.path == "/api/push":
                    self._json(200, push_main(root))
                else:
                    self._json(200, pull_main(root))
            finally:
                busy.release()

    return Handler


def _send(sock: socket.socket, status: int, reason: str, body: bytes, content_type: str) -> None:
    head = (
        f"HTTP/1.1 {status} {reason}\r\n"
        f"Content-Type: {content_type}\r\n"
        f"Content-Length: {len(body)}\r\n"
        "Cache-Control: no-store\r\n"
        "Connection: close\r\n"
        "\r\n"
    )
    sock.sendall(head.encode("ascii") + body)


def _json_error(sock: socket.socket, status: int, message: str) -> None:
    reason = {400: "Bad Request", 403: "Forbidden", 404: "Not Found", 413: "Payload Too Large", 502: "Bad Gateway"}.get(status, "Error")
    _send(sock, status, reason, json.dumps({"error": message}).encode(), "application/json")


def _read_http(sock: socket.socket) -> tuple[str, str, dict[str, str], bytes, bytes]:
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = sock.recv(4096)
        if not chunk:
            raise HttpError("empty request")
        data += chunk
        if len(data) > 65536:
            raise HttpError("headers are too large")
    raw_head, rest = data.split(b"\r\n\r\n", 1)
    lines = raw_head.decode("iso-8859-1").split("\r\n")
    method, target, _version = lines[0].split(" ", 2)
    headers: dict[str, str] = {}
    for line in lines[1:]:
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        headers[key.lower()] = value.strip()
    return method, target, headers, rest, raw_head


def _read_body(sock: socket.socket, headers: dict[str, str], rest: bytes) -> bytes:
    length = int(headers.get("content-length", "0") or "0")
    if length < 0 or length > MAX_BYTES + 4096:
        raise HttpError("body is too large", 413)
    buf = bytearray(rest)
    while len(buf) < length:
        chunk = sock.recv(min(65536, length - len(buf)))
        if not chunk:
            break
        buf += chunk
    return bytes(buf[:length])


def _proxy_http(sock: socket.socket, hugo: tuple[str, int], method: str, target: str, headers: dict[str, str], rest: bytes) -> None:
    # One response, then close. A spliced keep-alive tunnel would let the
    # phone's next request (the editor script) skip this process and hit Hugo.
    body = b""
    if method in ("POST", "PUT", "PATCH"):
        body = _read_body(sock, headers, rest)
    conn = http.client.HTTPConnection(hugo[0], hugo[1], timeout=30)
    try:
        conn.putrequest(method, target, skip_host=True)
        for key, value in headers.items():
            if key in ("connection", "keep-alive", "proxy-connection", "transfer-encoding", "content-length", "host"):
                continue
            conn.putheader(key, value)
        if headers.get("host"):
            conn.putheader("Host", headers["host"])
        conn.putheader("Connection", "close")
        if body:
            conn.putheader("Content-Length", str(len(body)))
        conn.endheaders(body or None)
        resp = conn.getresponse()
        data = resp.read()
    except OSError:
        _json_error(sock, 502, "hugo is not up")
        return
    finally:
        conn.close()
    skip = {"transfer-encoding", "connection", "keep-alive"}
    lines = [f"HTTP/1.1 {resp.status} {resp.reason}"]
    for key, value in resp.getheaders():
        if key.lower() in skip:
            continue
        lines.append(f"{key}: {value}")
    lines.append("Connection: close")
    lines.append(f"Content-Length: {len(data)}")
    sock.sendall(("\r\n".join(lines) + "\r\n\r\n").encode("iso-8859-1") + data)


def _proxy(sock: socket.socket, hugo: tuple[str, int], raw_head: bytes, rest: bytes) -> None:
    try:
        upstream = socket.create_connection(hugo, timeout=5)
    except OSError:
        _json_error(sock, 502, "hugo is not up")
        return
    upstream.settimeout(None)
    sock.settimeout(None)
    upstream.sendall(raw_head + b"\r\n\r\n" + rest)

    def pump(src: socket.socket, dst: socket.socket) -> None:
        try:
            while True:
                chunk = src.recv(65536)
                if not chunk:
                    break
                dst.sendall(chunk)
        except OSError:
            pass
        try:
            dst.shutdown(socket.SHUT_WR)
        except OSError:
            pass

    back = threading.Thread(target=pump, args=(upstream, sock), daemon=True)
    back.start()
    pump(sock, upstream)
    back.join(timeout=2)
    upstream.close()


def _lan_file(sock: socket.socket, server: "LanProxy", method: str, target: str, headers: dict[str, str], rest: bytes) -> None:
    origin = headers.get("origin")
    if origin and origin not in server.origins:
        _json_error(sock, 403, "origin is not the local preview")
        return
    if not token_ok(headers.get(TOKEN_HEADER.lower()), server.token):
        _json_error(sock, 403, "missing preview token")
        return
    try:
        if method == "GET":
            rel = parse_qs(urlparse(target).query).get("path", [""])[0]
            payload = {"path": rel, "text": read_page(server.root, rel)}
        elif method == "POST":
            raw = _read_body(sock, headers, rest)
            if not headers.get("content-type", "").startswith("application/json"):
                raise HttpError("content type must be application/json")
            data = json.loads(raw.decode("utf-8")) if raw else {}
            if not isinstance(data, dict):
                raise HttpError("body must be a json object")
            write_page(server.root, data.get("path", ""), data.get("text"))
            payload = {"ok": True, "path": data.get("path", "")}
        else:
            _json_error(sock, 404, "not found")
            return
    except HttpError as exc:
        _json_error(sock, exc.status, str(exc))
        return
    except (UnicodeDecodeError, json.JSONDecodeError):
        _json_error(sock, 400, "body must be json")
        return
    _send(sock, 200, "OK", json.dumps(payload).encode(), "application/json")


class LanProxy(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, address: tuple[str, int], root: pathlib.Path, token: str, hugo: tuple[str, int], assets: pathlib.Path, origins: set[str]):
        self.root = root
        self.token = token
        self.hugo = hugo
        self.assets = assets
        self.origins = origins
        super().__init__(address, LanHandler)


class LanHandler(socketserver.BaseRequestHandler):
    def handle(self) -> None:
        server: LanProxy = self.server  # type: ignore[assignment]
        sock = self.request
        try:
            method, target, headers, rest, raw_head = _read_http(sock)
        except (HttpError, ValueError):
            return
        path = urlparse(target).path
        if method == "GET" and path == "/preview.js":
            _send(sock, 200, "OK", (server.assets / "preview.js").read_bytes(), "text/javascript; charset=utf-8")
            return
        if method == "GET" and path == "/api/health":
            _send(sock, 200, "OK", b'{"ok":true}', "application/json")
            return
        if path == "/api/file":
            _lan_file(sock, server, method, target, headers, rest)
            return
        if path.startswith("/api/"):
            _json_error(sock, 404, "not found")
            return
        if headers.get("upgrade", "").lower() == "websocket":
            _proxy(sock, server.hugo, raw_head, rest)
            return
        _proxy_http(sock, server.hugo, method, target, headers, rest)


def serve_lan(root: pathlib.Path, host: str, port: int, hugo_port: int, token: str, origins: set[str]) -> int:
    if not token:
        print("PREVIEW_TOKEN is required. No token, no writes.", file=sys.stderr)
        return 1
    assets = pathlib.Path(__file__).resolve().parent
    try:
        httpd = LanProxy((host, port), root, token, ("127.0.0.1", hugo_port), assets, origins)
    except OSError as exc:
        print(f"preview lan failed to bind {host}:{port}: {exc}", file=sys.stderr)
        return 1
    print(f"preview lan  http://{host}:{port}  -> hugo 127.0.0.1:{hugo_port}", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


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
    parser.add_argument("--bind", default="127.0.0.1")
    parser.add_argument("--allow-origin", action="append", default=[])
    parser.add_argument("--lan-proxy", action="store_true")
    parser.add_argument("--root", type=pathlib.Path, default=None)
    args = parser.parse_args(argv)
    root = (args.root or pathlib.Path(__file__).resolve().parents[1]).resolve()
    if not (root / "content").is_dir():
        print(f"no content dir under {root}", file=sys.stderr)
        return 1
    if args.lan_proxy:
        origins = {
            f"http://127.0.0.1:{args.port}",
            f"http://localhost:{args.port}",
            *args.allow_origin,
        }
        return serve_lan(root, args.bind, args.port, args.hugo_port, os.environ.get("PREVIEW_TOKEN", ""), origins)
    if args.bind not in ("127.0.0.1", "localhost", "::1"):
        print("publisher stays on loopback. LAN preview uses --lan-proxy.", file=sys.stderr)
        return 1
    try:
        serve(root, args.bind, args.port, args.hugo_port)
    except OSError as exc:
        print(f"preview admin failed to bind {args.bind}:{args.port}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

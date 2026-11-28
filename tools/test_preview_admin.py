#!/usr/bin/env python3
"""Tests for the localhost preview helper. Stdlib only."""

from __future__ import annotations

import json
import os
import pathlib
import sys
import shutil
import socket
import subprocess
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

import preview_admin

ROOT = pathlib.Path(__file__).resolve().parents[1]


def content_tree(tmp: pathlib.Path) -> None:
    page = tmp / "content" / "about.md"
    page.parent.mkdir(parents=True)
    page.write_text("+++\ntitle = 'About'\n+++\n\nHello\n", encoding="utf-8")
    secret = tmp / "not-content.md"
    secret.write_text("nope\n", encoding="utf-8")


class ContentPathTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        content_tree(self.tmp)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp)

    def test_reads_and_writes_a_content_page(self) -> None:
        self.assertIn("Hello", preview_admin.read_page(self.tmp, "about.md"))
        preview_admin.write_page(self.tmp, "about.md", "+++\ntitle = 'About'\n+++\n\nEdited\n")
        self.assertIn("Edited", (self.tmp / "content" / "about.md").read_text(encoding="utf-8"))
        self.assertFalse(list((self.tmp / "content").glob(".*.tmp")))

    def test_rejects_paths_outside_content(self) -> None:
        for rel in ("../not-content.md", "/etc/passwd", "notes.txt", "nested/../../about.md", ""):
            with self.assertRaises(preview_admin.HttpError):
                preview_admin.content_file(self.tmp, rel)

    def test_missing_page_is_404(self) -> None:
        with self.assertRaises(preview_admin.HttpError) as caught:
            preview_admin.read_page(self.tmp, "missing.md")
        self.assertEqual(caught.exception.status, 404)


class ServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        content_tree(self.tmp)
        (self.tmp / "tools").mkdir()
        shutil.copy(ROOT / "tools" / "preview.js", self.tmp / "tools" / "preview.js")
        handler = preview_admin.make_handler(self.tmp, 1515, self.tmp / "tools")
        self.httpd = preview_admin.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        shutil.rmtree(self.tmp)

    def request(self, method: str, path: str, body: dict | None = None, origin: str | None = None, header: bool = True):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=data, method=method)
        if body is not None:
            req.add_header("Content-Type", "application/json")
        if header:
            req.add_header("X-Blog-Preview", "1")
        if origin:
            req.add_header("Origin", origin)
        try:
            with urllib.request.urlopen(req, timeout=2) as res:
                return res.status, dict(res.headers), res.read()
        except urllib.error.HTTPError as exc:
            return exc.code, dict(exc.headers), exc.read()

    def test_round_trip_from_allowed_origin(self) -> None:
        status, _, raw = self.request("GET", "/api/file?path=about.md", origin="http://localhost:1515")
        self.assertEqual(status, 200)
        self.assertIn("Hello", json.loads(raw)["text"])
        status, headers, _ = self.request(
            "POST",
            "/api/file",
            {"path": "about.md", "text": "changed\n"},
            origin="http://127.0.0.1:1515",
        )
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), "http://127.0.0.1:1515")
        self.assertEqual((self.tmp / "content" / "about.md").read_text(encoding="utf-8"), "changed\n")

    def test_lan_origin_cannot_use_the_loopback_api(self) -> None:
        status, headers, _ = self.request(
            "POST",
            "/api/file",
            {"path": "about.md", "text": "from the phone\n"},
            origin="http://192.0.2.10:1515",
        )
        self.assertEqual(status, 403)
        self.assertNotIn("Access-Control-Allow-Origin", headers)
        self.assertIn("Hello", (self.tmp / "content" / "about.md").read_text(encoding="utf-8"))
        status, _, _ = self.request(
            "POST",
            "/api/push",
            {},
            origin="http://192.0.2.10:1515",
        )
        self.assertEqual(status, 403)

    def test_foreign_origin_and_missing_header_are_refused(self) -> None:
        status, headers, _ = self.request(
            "POST",
            "/api/file",
            {"path": "about.md", "text": "pwn\n"},
            origin="https://evil.test",
        )
        self.assertEqual(status, 403)
        self.assertNotIn("Access-Control-Allow-Origin", headers)
        self.assertIn("Hello", (self.tmp / "content" / "about.md").read_text(encoding="utf-8"))

        status, _, _ = self.request("GET", "/api/file?path=about.md", header=False)
        self.assertEqual(status, 403)

    def test_traversal_over_http(self) -> None:
        status, _, _ = self.request("GET", "/api/file?path=../not-content.md")
        self.assertEqual(status, 400)


def git_run(cwd: pathlib.Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


def make_work_repo(tmp: pathlib.Path) -> pathlib.Path:
    work = tmp / "work"
    bare = tmp / "bare.git"
    work.mkdir()
    git_run(work, "init", "-b", "main")
    git_run(work, "config", "user.name", preview_admin.WANT_NAME)
    git_run(work, "config", "user.email", preview_admin.WANT_EMAIL)
    page = work / "content" / "about.md"
    page.parent.mkdir()
    page.write_text("hello\n", encoding="utf-8")
    git_run(work, "add", "content/about.md")
    git_run(work, "commit", "-m", "init")
    git_run(tmp, "init", "--bare", "-b", "main", str(bare))
    git_run(work, "remote", "add", "origin", str(bare))
    git_run(work, "push", "-u", "origin", "main")
    return work


class GitTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.work = make_work_repo(self.tmp)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp)

    def test_clean_repo_matches_origin_main(self) -> None:
        state = preview_admin.overview(self.work)
        self.assertEqual(state["sync"], "in_sync")
        self.assertEqual(state["ahead"], 0)
        self.assertEqual(state["behind"], 0)
        self.assertEqual(state["dirty"], [])

    def test_commit_then_push_runs_check_first(self) -> None:
        page = self.work / "content" / "about.md"
        page.write_text("edited\n", encoding="utf-8")
        state = preview_admin.commit_files(self.work, "post: edit about", ["content/about.md"])
        self.assertEqual(state["sync"], "ahead")
        self.assertEqual(state["ahead"], 1)
        calls: list[list[str]] = []

        def run(cmd, **_kwargs):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, stdout="pushed\n", stderr="")

        result = preview_admin.push_main(self.work, run)
        self.assertTrue(result["pushed"])
        self.assertEqual(calls[0][:2], ["make", "check"])
        self.assertEqual(calls[1][:4], ["git", "push", "origin", "main"])

    def test_failed_check_does_not_push(self) -> None:
        page = self.work / "content" / "about.md"
        page.write_text("edited\n", encoding="utf-8")
        preview_admin.commit_files(self.work, "post: edit about", ["content/about.md"])
        calls: list[list[str]] = []

        def run(cmd, **_kwargs):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="nope\n")

        with self.assertRaises(preview_admin.HttpError) as caught:
            preview_admin.push_main(self.work, run)
        self.assertEqual(caught.exception.status, 422)
        self.assertEqual(len(calls), 1)

    def test_dirty_tree_refuses_push_and_unknown_path(self) -> None:
        page = self.work / "content" / "about.md"
        page.write_text("dirty\n", encoding="utf-8")
        with self.assertRaises(preview_admin.HttpError) as caught:
            preview_admin.push_main(self.work, lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("ran")))
        self.assertEqual(caught.exception.status, 409)
        with self.assertRaises(preview_admin.HttpError):
            preview_admin.commit_files(self.work, "post: nope", ["../Makefile"])

    def test_pull_fast_forwards_when_behind(self) -> None:
        other = self.tmp / "other"
        git_run(self.tmp, "clone", str(self.tmp / "bare.git"), str(other))
        git_run(other, "config", "user.name", preview_admin.WANT_NAME)
        git_run(other, "config", "user.email", preview_admin.WANT_EMAIL)
        (other / "content" / "about.md").write_text("from other\n", encoding="utf-8")
        git_run(other, "add", "content/about.md")
        git_run(other, "commit", "-m", "other")
        git_run(other, "push")
        preview_admin.fetch_origin(self.work)
        result = preview_admin.pull_main(self.work)
        self.assertTrue(result["pulled"])
        self.assertIn("from other", (self.work / "content" / "about.md").read_text(encoding="utf-8"))
        self.assertEqual(preview_admin.overview(self.work)["sync"], "in_sync")

    def test_diverged_history_is_not_force_pushed(self) -> None:
        page = self.work / "content" / "about.md"
        page.write_text("local\n", encoding="utf-8")
        preview_admin.commit_files(self.work, "post: local", ["content/about.md"])
        other = self.tmp / "other"
        git_run(self.tmp, "clone", str(self.tmp / "bare.git"), str(other))
        git_run(other, "config", "user.name", preview_admin.WANT_NAME)
        git_run(other, "config", "user.email", preview_admin.WANT_EMAIL)
        (other / "content" / "about.md").write_text("remote\n", encoding="utf-8")
        git_run(other, "add", "content/about.md")
        git_run(other, "commit", "-m", "remote")
        git_run(other, "push")
        state = preview_admin.fetch_origin(self.work)
        self.assertEqual(state["sync"], "diverged")
        with self.assertRaises(preview_admin.HttpError):
            preview_admin.pull_main(self.work)
        with self.assertRaises(preview_admin.HttpError):
            preview_admin.push_main(self.work, lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("ran")))

    def test_wrong_author_cannot_commit(self) -> None:
        git_run(self.work, "config", "user.name", "someone")
        (self.work / "content" / "about.md").write_text("nope\n", encoding="utf-8")
        with self.assertRaises(preview_admin.HttpError) as caught:
            preview_admin.commit_files(self.work, "post: nope", ["content/about.md"])
        self.assertEqual(caught.exception.status, 409)


class LanProxyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        content_tree(self.tmp)
        (self.tmp / "tools").mkdir()
        shutil.copy(ROOT / "tools" / "preview.js", self.tmp / "tools" / "preview.js")
        self.seen: list[bytes] = []
        self.upstream = socket.socket()
        self.upstream.bind(("127.0.0.1", 0))
        self.upstream.listen(8)
        self.upstream_port = self.upstream.getsockname()[1]
        self.up_thread = threading.Thread(target=self._serve_upstream, daemon=True)
        self.up_thread.start()
        self.proxy = preview_admin.LanProxy(
            ("127.0.0.1", 0),
            self.tmp,
            "s3cret",
            ("127.0.0.1", self.upstream_port),
            self.tmp / "tools",
            {"http://192.0.2.10:1515", "http://127.0.0.1:1515"},
        )
        self.port = self.proxy.server_address[1]
        self.thread = threading.Thread(target=self.proxy.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.proxy.shutdown()
        self.proxy.server_close()
        self.upstream.close()
        shutil.rmtree(self.tmp)

    def _serve_upstream(self) -> None:
        while True:
            try:
                conn, _ = self.upstream.accept()
            except OSError:
                return
            data = b""
            while b"\r\n\r\n" not in data:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                data += chunk
            if data:
                self.seen.append(data.split(b"\r\n", 1)[0])
            conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 4\r\nConnection: keep-alive\r\n\r\nHUGO")
            conn.settimeout(0.2)
            try:
                extra = conn.recv(4096)
            except OSError:
                extra = b""
            if b"preview.js" in extra:
                self.seen.append(b"TUNNEL")
            conn.close()

    def request(self, method: str, path: str, body: dict | None = None, origin: str | None = None, token: str | None = None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=data, method=method)
        if body is not None:
            req.add_header("Content-Type", "application/json")
        if token is not None:
            req.add_header("X-Preview-Token", token)
        if origin:
            req.add_header("Origin", origin)
        try:
            with urllib.request.urlopen(req, timeout=2) as res:
                return res.status, res.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read()

    def test_no_token_means_no_writes(self) -> None:
        env = os.environ.copy()
        env.pop("PREVIEW_TOKEN", None)
        code = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "preview_admin.py"), "--lan-proxy", "--port", "0", "--bind", "127.0.0.1"],
            cwd=self.tmp,
            env=env,
            capture_output=True,
            text=True,
            timeout=5,
        )
        self.assertEqual(code.returncode, 1)
        self.assertIn("No token, no writes", code.stderr)

    def test_token_and_origin_gate_saves_publish_is_absent(self) -> None:
        status, raw = self.request(
            "POST", "/api/file", {"path": "about.md", "text": "no token\n"}, origin="http://192.0.2.10:1515"
        )
        self.assertEqual(status, 403)
        self.assertIn("Hello", (self.tmp / "content" / "about.md").read_text(encoding="utf-8"))

        status, _ = self.request(
            "POST",
            "/api/file",
            {"path": "about.md", "text": "wrong\n"},
            origin="http://192.0.2.10:1515",
            token="nope",
        )
        self.assertEqual(status, 403)

        status, _ = self.request(
            "POST",
            "/api/file",
            {"path": "about.md", "text": "stolen\n"},
            origin="https://evil.test",
            token="s3cret",
        )
        self.assertEqual(status, 403)
        self.assertIn("Hello", (self.tmp / "content" / "about.md").read_text(encoding="utf-8"))

        status, _ = self.request(
            "POST",
            "/api/file",
            {"path": "about.md", "text": "from the phone\n"},
            origin="http://192.0.2.10:1515",
            token="s3cret",
        )
        self.assertEqual(status, 200)
        self.assertEqual((self.tmp / "content" / "about.md").read_text(encoding="utf-8"), "from the phone\n")

        status, _ = self.request("POST", "/api/push", {}, token="s3cret", origin="http://192.0.2.10:1515")
        self.assertEqual(status, 404)
        self.assertFalse(any(b"/api/push" in line for line in self.seen))

        status, raw = self.request("GET", "/preview.js?bust=1")
        self.assertEqual(status, 200)
        self.assertIn(b"X-Preview-Token", raw)
        self.assertIn(b"100dvh", raw)

        sock = socket.create_connection(("127.0.0.1", self.port), timeout=2)
        sock.sendall(b"GET / HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: keep-alive\r\n\r\n")
        first = b""
        while b"HUGO" not in first:
            chunk = sock.recv(4096)
            if not chunk:
                break
            first += chunk
        self.assertIn(b"HUGO", first)
        sock.sendall(b"GET /preview.js HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: keep-alive\r\n\r\n")
        try:
            sock.settimeout(0.4)
            sock.recv(64)
        except OSError:
            pass
        sock.close()
        self.assertNotIn(b"TUNNEL", self.seen)

        status, raw = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertEqual(raw, b"HUGO")
        self.assertTrue(any(line.startswith(b"GET /") for line in self.seen))

    def test_traversal_still_rejected_with_token(self) -> None:
        status, _ = self.request(
            "GET", "/api/file?path=../not-content.md", token="s3cret", origin="http://127.0.0.1:1515"
        )
        self.assertEqual(status, 400)


if __name__ == "__main__":
    raise SystemExit(unittest.main())

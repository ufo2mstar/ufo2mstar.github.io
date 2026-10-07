#!/usr/bin/env python3
"""Tests for the localhost preview helper. Stdlib only."""

from __future__ import annotations

import json
import pathlib
import shutil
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


if __name__ == "__main__":
    raise SystemExit(unittest.main())

#!/usr/bin/env python3
"""List drafts by what a sitting can finish.

No word-count target. A short note and a long essay are both done when
the idea is done. Words are the size of the sitting, not a score, and
the year in the path is not priority.

Bands, best sitting first: read, one, holes, sketch, rewrite, seed.
Same band, same priority.

Stdlib only. Usage: python3 tools/draft_status.py
"""

from __future__ import annotations

import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
BLOG = ROOT / "content" / "blog"
ORDER = ("read", "one", "holes", "sketch", "rewrite", "seed")
VOICE_FLAG = ("voice pass", "ai-generated", "reads like an essay")
SEED_PROSE = 80


def front_matter(text: str) -> tuple[str, str]:
    parts = text.split("+++", 2)
    if len(parts) < 3:
        return "", text
    return parts[1], parts[2]


def field(head: str, key: str) -> str:
    match = re.search(rf"(?m)^{key}\s*=\s*(.+)$", head)
    if not match:
        return ""
    return match.group(1).strip().strip("'\"")


def prose_words(body: str) -> int:
    stripped = re.sub(r"<!--.*?-->", " ", body, flags=re.S)
    return len(stripped.split())


def todos(body: str) -> list[str]:
    found = re.findall(r"<!--\s*TODO[^\n]*", body, flags=re.I)
    found += re.findall(r"(?m)^\s*TODO[^\n]*", body)
    return found


def hole_line(todo: str) -> str:
    text = re.sub(r"<!--|-->", "", todo)
    text = re.sub(r"TODO(\([^)]*\))?\s*:?\s*", "", text, flags=re.I)
    return " ".join(text.split())[:88]


def untracked_prefixes() -> list[str]:
    result = subprocess.run(
        ["git", "status", "--porcelain", "content/blog"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return [line[3:].strip() for line in result.stdout.splitlines() if line.startswith("??")]


def assess(text: str, rel: str, untracked: bool = False) -> dict:
    head, body = front_matter(text)
    summary = field(head, "summary")
    marks = todos(body)
    words = prose_words(body)
    low = text.lower()
    voice = any(flag in low for flag in VOICE_FLAG)
    low_summary = summary.lower()
    sketch = low_summary.startswith(("sketch", "skeleton")) or "sketch of" in low_summary

    if voice:
        kind = "rewrite"
    elif words < SEED_PROSE:
        kind = "seed"
    elif sketch:
        kind = "sketch"
    elif len(marks) == 1:
        kind = "one"
    elif marks:
        kind = "holes"
    else:
        kind = "read"

    if kind == "read":
        why = "no holes; read it and decide"
        if not summary:
            why += "; summary empty"
    elif kind == "one":
        why = f"1 hole: {hole_line(marks[0])}"
    elif kind == "holes":
        why = f"{len(marks)} holes: {hole_line(marks[0])}"
    elif kind == "sketch":
        why = "marked sketch"
        if marks:
            why += f"; {len(marks)} hole(s): {hole_line(marks[0])}"
    elif kind == "rewrite":
        why = "voice pass; do not polish"
        if marks:
            why += f"; {len(marks)} hole(s)"
    else:
        why = "seed, not a draft yet"

    return {
        "kind": kind,
        "todos": len(marks),
        "words": words,
        "rel": rel,
        "slug": rel.rsplit("/", 1)[-1],
        "why": why,
        "untracked": untracked,
    }


def sort_key(row: dict) -> tuple:
    return (ORDER.index(row["kind"]), row["todos"], row["slug"])


def main() -> int:
    prefixes = untracked_prefixes()
    rows = []
    for path in BLOG.glob("*/*/index.md"):
        text = path.read_text(encoding="utf-8")
        head, _ = front_matter(text)
        if not re.search(r"(?m)^draft\s*=\s*true\s*$", head):
            continue
        rel = str(path.parent.relative_to(BLOG))
        repo_path = str(path.relative_to(ROOT))
        missing = any(repo_path.startswith(prefix) for prefix in prefixes)
        rows.append(assess(text, rel, missing))
    rows.sort(key=sort_key)

    print(f"{len(rows)} drafts. No word-count target. Same band, same priority. Not sorted by date.")
    print("read = decide · one = one fact you know · holes · sketch · rewrite · seed\n")
    for row in rows:
        git = "  not in git" if row["untracked"] else ""
        print(f"{row['kind']:<7}  {row['words']:4d}w  {row['rel']}{git}")
        print(f"         {row['why']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

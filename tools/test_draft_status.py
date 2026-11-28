#!/usr/bin/env python3
"""Ranking rules for draft_status. No word-count target, no age sort."""

from __future__ import annotations

import unittest

import draft_status


def post(body: str, summary: str = "A real summary.", date: str = "2012-01-01") -> str:
    return f"+++\ndate = '{date}'\ntitle = 'T'\nsummary = '{summary}'\ndraft = true\n+++\n\n{body}\n"


def words(n: int) -> str:
    return " ".join(["word"] * n)


class RankTests(unittest.TestCase):
    def test_short_finished_post_is_a_read_not_a_seed(self) -> None:
        short = draft_status.assess(post(words(200)), "2012/short_note")
        long = draft_status.assess(post(words(2000)), "2026/long_essay")
        self.assertEqual(short["kind"], "read")
        self.assertEqual(long["kind"], "read")
        self.assertEqual(draft_status.sort_key(short)[0], draft_status.sort_key(long)[0])

    def test_one_hole_beats_an_older_seed(self) -> None:
        seed = draft_status.assess(post("<!-- TODO: dump it -->", summary=""), "2012/old_seed")
        hole = draft_status.assess(post(words(400) + "\n<!-- TODO: the one fact -->"), "2024/one_fact")
        self.assertEqual(seed["kind"], "seed")
        self.assertEqual(hole["kind"], "one")
        self.assertLess(draft_status.sort_key(hole), draft_status.sort_key(seed))

    def test_sketch_and_voice_flag_do_not_outrank_a_single_hole(self) -> None:
        hole = draft_status.assess(post(words(400) + "\nTODO: name the scene"), "2021/needs_a_fact")
        sketch = draft_status.assess(
            post(words(400) + "\nTODO: a scene", summary="Sketch of a thing."),
            "2020/marked_sketch",
        )
        rewrite = draft_status.assess(
            post(words(800) + "\n<!-- TODO: voice pass needed. reads like an essay -->"),
            "2026/wrong_voice",
        )
        self.assertEqual(sketch["kind"], "sketch")
        self.assertEqual(rewrite["kind"], "rewrite")
        self.assertLess(draft_status.sort_key(hole), draft_status.sort_key(sketch))
        self.assertLess(draft_status.sort_key(hole), draft_status.sort_key(rewrite))

    def test_concept_sketch_in_prose_is_not_a_sketch_band(self) -> None:
        row = draft_status.assess(
            post(words(300), summary="A concept sketch for a personal assistant."),
            "2026/concept",
        )
        self.assertEqual(row["kind"], "read")

    def test_a_phrase_is_not_a_voice_grade(self) -> None:
        row = draft_status.assess(post(words(300) + " the spoiler is both of us."), "2026/has_a_phrase")
        self.assertEqual(row["kind"], "read")


if __name__ == "__main__":
    raise SystemExit(unittest.main())

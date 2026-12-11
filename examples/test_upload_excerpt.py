#!/usr/bin/env python3
"""Unit tests for the sanitized upload excerpt (standard library only - unittest).

Run locally:
    python -m unittest discover -s examples -t examples -p 'test_*.py'

pytest also collects this file (unittest.TestCase style), but pytest is NOT required -
the repository stays dependency-free in CI by design.

The point of these tests is the *governance* contract: every safety flag must be set
EXPLICITLY, so a future edit can never silently flip a video to public, drop the
"made for kids" flag or remove the AI / synthetic-media disclosure.
"""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from api_upload_excerpt import SCOPES, build_body  # noqa: E402


class BuildBodySafetyTests(unittest.TestCase):
    """build_body() must hard-code the safe defaults - never rely on API defaults."""

    def setUp(self) -> None:
        self.body = build_body("A title", "A description")

    def test_privacy_is_private(self) -> None:
        self.assertEqual(self.body["status"]["privacyStatus"], "private")

    def test_ai_disclosure_is_set(self) -> None:
        self.assertIs(self.body["status"]["containsSyntheticMedia"], True)

    def test_not_made_for_kids(self) -> None:
        self.assertIs(self.body["status"]["selfDeclaredMadeForKids"], False)

    def test_no_paid_product_placement(self) -> None:
        self.assertIs(
            self.body["paidProductPlacementDetails"]["hasPaidProductPlacement"], False
        )

    def test_default_language_is_de(self) -> None:
        self.assertEqual(self.body["snippet"]["defaultLanguage"], "de")

    def test_default_category_is_28(self) -> None:
        self.assertEqual(self.body["snippet"]["categoryId"], "28")

    def test_title_truncated_to_100_chars(self) -> None:
        body = build_body("x" * 250, "d")
        self.assertEqual(len(body["snippet"]["title"]), 100)

    def test_description_truncated_to_5000_chars(self) -> None:
        body = build_body("t", "y" * 6000)
        self.assertEqual(len(body["snippet"]["description"]), 5000)

    def test_category_can_be_overridden(self) -> None:
        body = build_body("t", "d", category_id="27")
        self.assertEqual(body["snippet"]["categoryId"], "27")


class ScopeTests(unittest.TestCase):
    def test_upload_and_readonly_scopes_present(self) -> None:
        self.assertIn("https://www.googleapis.com/auth/youtube.upload", SCOPES)
        self.assertIn("https://www.googleapis.com/auth/youtube.readonly", SCOPES)


if __name__ == "__main__":
    unittest.main(verbosity=2)

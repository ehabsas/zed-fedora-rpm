#!/usr/bin/env python3
"""Regression tests for Zed RPM changelog generation."""

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "generate_rpm_changelog", ROOT / "scripts" / "generate-rpm-changelog.py"
)
generator = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(generator)


class ChangelogEscapingTests(unittest.TestCase):
    def test_every_raw_percent_is_doubled(self):
        self.assertEqual(generator.escape_rpm_changelog("%%(x) 100%"), "%%%%(x) 100%%")

    def test_history_normalization_is_idempotent(self):
        once = generator.normalize_history("% %% %%%(x)")
        self.assertEqual(once, "%% %% %%%%(x)")
        self.assertEqual(generator.normalize_history(once), once)

    def test_percent_at_96_character_wrap_boundary_is_escaped_intact(self):
        note = ("A" * 95) + "%(touch PWNED)"
        wrapped = generator.wrap_and_escape_note(note, width=96)
        self.assertEqual(wrapped[0], ("A" * 95) + "%%")
        self.assertEqual(wrapped[1], "  (touch PWNED)")
        self.assertTrue(all(line.count("%") % 2 == 0 for line in wrapped))


class ReleaseNumberTests(unittest.TestCase):
    def test_same_upstream_version_increments_rpm_release(self):
        spec = "Name: zed\nVersion: 1.33.0\nRelease: 2%{?dist}\n"
        self.assertEqual(generator.next_rpm_release(spec, "1.33.0"), 3)

    def test_new_upstream_version_starts_at_release_one(self):
        spec = "Name: zed\nVersion: 1.33.0\nRelease: 2%{?dist}\n"
        self.assertEqual(generator.next_rpm_release(spec, "1.34.0"), 1)

    def test_invalid_spec_release_is_rejected(self):
        with self.assertRaises(ValueError):
            generator.next_rpm_release("Name: zed\nVersion: 1.33.0\n", "1.34.0")


if __name__ == "__main__":
    unittest.main()

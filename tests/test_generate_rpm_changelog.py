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
    def test_release_notes_escape_rpm_macro_and_shell_expansion(self):
        notes = generator.clean_notes("Injected %(touch PWNED) and %{expand:bad} 100%")
        self.assertEqual(
            notes,
            ["Injected %%(touch PWNED) and %%{expand:bad} 100%%"],
        )

    def test_release_name_fallback_is_escaped(self):
        self.assertEqual(
            generator.escape_rpm_changelog("Release %(touch PWNED)"),
            "Release %%(touch PWNED)",
        )

    def test_existing_history_escapes_untrusted_macro_text(self):
        history = "* Tue Dec 22 2026 Packager <rpm@example.com> - 1.32.0-1\\n- Old %(touch PWNED) note"
        result = generator.historical_changelog_entries(history, "1.33.0")
        self.assertIn("%%(touch PWNED)", result)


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

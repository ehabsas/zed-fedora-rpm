import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import importlib.util

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "generate-rpm-changelog.py"
SPEC = importlib.util.spec_from_file_location("generate_rpm_changelog", SCRIPT)
generator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generator)


class ChangelogGeneratorTests(unittest.TestCase):
    def test_version_tuple_accepts_only_stable_semver_tags(self):
        self.assertEqual(generator.version_tuple("v1.33.0"), (1, 33, 0))
        self.assertIsNone(generator.version_tuple("v1.33.0-pre"))

    def test_clean_notes_removes_markdown_formatting(self):
        notes = generator.clean_notes(
            "# Features\n\n- Added `fast mode`.\n- [Details](https://example.com)\n"
        )
        self.assertEqual(notes, ["Features", "Added fast mode.", "Details"])

    def run_generator(self, base, rows):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            spec = root / "zed.spec"
            output = root / "zed.spec.generated"
            spec.write_text(
                "Name: zed\nVersion: 1.33.0\nRelease: 3%{?dist}\n"
                "%description\nZed\n%changelog\n"
                "* Tue Dec 22 2026 Packager <rpm@example.com> - 1.33.0-3\n- Old duplicate target entry\n\n"
                "* Mon Dec 21 2026 Packager <rpm@example.com> - 1.32.0-1\n- Older packaging history\n",
                encoding="utf-8",
            )
            argv = [
                "generate-rpm-changelog.py",
                "--version", "1.33.0",
                "--base-version", base,
                "--spec", str(spec),
                "--output", str(output),
                "--token", "test-token",
            ]
            with patch.object(sys, "argv", argv), patch.object(
                generator, "github_json", return_value=rows
            ):
                previous = Path.cwd()
                try:
                    os.chdir(directory)
                    generator.main()
                finally:
                    os.chdir(previous)
            return output.read_text(encoding="utf-8"), (root / "changelog-1.33.0.txt").read_text(encoding="utf-8")

    def test_same_version_baseline_includes_target_upstream_release(self):
        rows = [{
            "tag_name": "v1.33.0",
            "draft": False,
            "prerelease": False,
            "published_at": "2026-12-20T00:00:00Z",
            "body": "Current upstream release notes",
        }]
        spec, changelog = self.run_generator("1.33.0", rows)
        self.assertIn("Version:        1.33.0", spec)
        self.assertIn("Upstream v1.33.0", spec)
        self.assertIn("Current upstream release notes", changelog)
        self.assertNotIn("Old duplicate target entry", spec)
        self.assertEqual(spec.count("- 1.33.0-4"), 1)
        self.assertIn("Older packaging history", spec)

    def test_intervening_upstream_release_notes_are_included(self):
        rows = [
            {"tag_name": "v1.33.0", "draft": False, "prerelease": False, "body": "New feature"},
            {"tag_name": "v1.32.0", "draft": False, "prerelease": False, "body": "Baseline"},
        ]
        spec, changelog = self.run_generator("1.32.0", rows)
        self.assertIn("Upstream v1.33.0", spec)
        self.assertIn("New feature", changelog)
        self.assertNotIn("Upstream v1.32.0", spec)

    def test_missing_baseline_fails_instead_of_silently_truncating(self):
        rows = [{"tag_name": "v1.33.0", "draft": False, "prerelease": False, "body": "New"}]
        with self.assertRaises(SystemExit):
            self.run_generator("1.32.0", rows)


if __name__ == "__main__":
    unittest.main()

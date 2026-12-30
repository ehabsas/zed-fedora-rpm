#!/usr/bin/env python3
"""Regression tests for the current Zed 1.34.0 RC packaging layout."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = (ROOT / "zed.spec").read_text()
BUILDER = (ROOT / "scripts/build-srpm.sh").read_text()
WORKFLOW = (ROOT / ".github/workflows/validate.yml").read_text()
RC_WORKFLOW = (ROOT / ".github/workflows/validate-rtl-rc-build.yml").read_text()

ZED_PATCHES = {
    0: "zed-editor-rtl-cursor.patch",
    1: "zed-editor-rtl-movement.patch",
    2: "zed-editor-rtl-navigation.patch",
    3: "markdown-preview-bidi-alignment.patch",
    4: "zed-cli-restore-window.patch",
    5: "zed-search-input-rtl.patch",
    6: "zed-editor-rtl-selection.patch",
    12: "zed-kawkab-font-defaults.patch",
    16: "zed-gpui-scroll-pages.patch",
}
SOURCES = [
    "zed-nautilus.py", "zed-caja.py", "zed-dolphin.desktop",
    "zed-nemo-selected.nemo_action", "zed-nemo-background.nemo_action",
]
PACKAGES = ("zed", "zed-nautilus", "zed-caja", "zed-nemo", "zed-dolphin")


class RtlPackagingTests(unittest.TestCase):
    def test_rc_spec_identity_and_preview_bundle(self):
        self.assertRegex(SPEC, r"(?m)^Version:\s+1\.34\.0$")
        self.assertRegex(SPEC, r"(?m)^Release:\s+45%\{\?dist\}$")
        self.assertIn("%global upstream_tag v1.34.0-pre", SPEC)
        self.assertIn("zed-preview.app/libexec/zed-editor", SPEC)
        self.assertIn("dev.zed.Zed-Preview.desktop", SPEC)
        self.assertIn("Zed is managed by RPM. Update it with DNF.", SPEC)

    def test_gpui_dependency_is_pinned_and_not_resolved_from_branch_head(self):
        match = re.search(r"(?m)^%global gpui_rtl_rev ([0-9a-f]{40})$", SPEC)
        self.assertIsNotNone(match)
        self.assertNotEqual(match.group(1), "0" * 40)
        self.assertIn("GPUI_RTL_REV=" + chr(36) + '{SPEC_GPUI_RTL_REV}"', BUILDER)
        self.assertIn('SPEC_GPUI_RTL_REV="$(awk', BUILDER)
        self.assertNotIn("git ls-remote", BUILDER)
        self.assertIn("https://github.com/ehabsas/gpui", SPEC)
        self.assertIn("cargo fetch --locked", SPEC)

    def test_zed_patch_inventory_matches_spec_and_srpm_builder(self):
        for number, name in ZED_PATCHES.items():
            with self.subTest(patch=name):
                self.assertTrue((ROOT / "patches" / name).is_file())
                self.assertRegex(SPEC, rf"(?m)^Patch{number}:\s+{re.escape(name)}$")
                self.assertIn(name, BUILDER)
                self.assertIn("patch --batch --forward", SPEC)

    def test_builder_checks_pinned_gpui_and_records_source_provenance(self):
        self.assertIn("GPUI_RTL_REV", BUILDER)
        self.assertIn("zed-source-" + chr(34) + chr(36) + '{VERSION}".sha256', BUILDER)
        self.assertIn("zed-source-" + chr(34) + chr(36) + '{VERSION}".commit', BUILDER)
        self.assertIn("zed-gpui-" + chr(34) + chr(36) + '{VERSION}".commit', BUILDER)
        self.assertIn("rpmbuild -bp", BUILDER)
        self.assertIn("rpmbuild -bs", BUILDER)
        self.assertNotIn("rpmbuild --rebuild", BUILDER)

    def test_file_manager_sources_and_subpackages_match(self):
        for name in SOURCES:
            with self.subTest(source=name):
                self.assertTrue((ROOT / "packaging" / name).is_file())
                self.assertIn(name, SPEC)
                self.assertIn(name, BUILDER)
        for package in PACKAGES[1:]:
            self.assertIn(f"%package -n {package}", SPEC)
            self.assertIn(f"%files -n {package}", SPEC)

    def test_general_validation_runs_on_the_development_branch(self):
        self.assertIn("- work/zed-rc-gpui-scroll-api", WORKFLOW)
        self.assertIn("python3 -m unittest discover -s tests -v", WORKFLOW)
        self.assertIn("actionlint", WORKFLOW)
        self.assertIn("rpmspec --parse /src/zed.spec", WORKFLOW)
        self.assertIn("scripts/build-srpm.sh", WORKFLOW)
        self.assertIn("UPSTREAM_TAG=" + chr(36) + "{UPSTREAM_TAG}", WORKFLOW)

    def test_rc_validation_is_scoped_to_the_development_branch(self):
        self.assertIn("- work/zed-rc-gpui-scroll-api", RC_WORKFLOW)
        self.assertIn("github.ref == 'refs/heads/work/zed-rc-gpui-scroll-api'", RC_WORKFLOW)
        self.assertIn("Validate pinned GPUI scroll compatibility", RC_WORKFLOW)
        self.assertIn("rpmbuild --rebuild", RC_WORKFLOW)
        self.assertIn("Build and validate all five binary RPM packages", RC_WORKFLOW)
        self.assertNotIn("  publish:", RC_WORKFLOW)
        self.assertNotIn("gh release create", RC_WORKFLOW)
        self.assertNotIn("contents: write", RC_WORKFLOW)

    def test_release_spec_has_one_changelog_and_five_expected_packages(self):
        self.assertEqual(SPEC.count("%changelog"), 1)
        self.assertRegex(SPEC, r"(?m)^ExclusiveArch:\s+x86_64 aarch64$")
        for package in PACKAGES:
            self.assertIn(package, RC_WORKFLOW)


if __name__ == "__main__":
    unittest.main()

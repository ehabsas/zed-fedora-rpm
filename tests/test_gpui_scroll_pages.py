#!/usr/bin/env python3
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = (ROOT / "zed.spec").read_text()
BUILDER = (ROOT / "scripts/build-srpm.sh").read_text()
PATCH = (ROOT / "patches/zed-gpui-scroll-pages.patch").read_text()
WORKFLOW = (ROOT / ".github/workflows/validate-rtl-rc-build.yml").read_text()


class GpuiScrollPagesTests(unittest.TestCase):
    def test_build_uses_a_static_gpui_revision_pin(self):
        match = re.search(r"(?m)^%global gpui_rtl_rev ([0-9a-f]{40})$", SPEC)
        self.assertIsNotNone(match, "zed.spec must pin GPUI to a full commit SHA")
        self.assertNotEqual(match.group(1), "0" * 40)
        self.assertIn('SPEC_GPUI_RTL_REV="$(awk', BUILDER)
        self.assertIn('GPUI_RTL_REV="${SPEC_GPUI_RTL_REV}"', BUILDER)
        self.assertNotIn("git ls-remote", BUILDER)
        self.assertNotIn("git ls-remote", WORKFLOW)
        self.assertNotIn("inputs.rc", WORKFLOW)

    def test_source_rpm_declares_and_applies_scroll_compatibility_patch(self):
        self.assertIn("Patch16:         zed-gpui-scroll-pages.patch", SPEC)
        self.assertIn("patch --batch --forward -p0 < %{PATCH16}", SPEC)
        self.assertIn("zed-gpui-scroll-pages.patch", BUILDER)

    def test_every_scroll_delta_consumer_handles_page_units(self):
        self.assertIn("gpui::ScrollDelta::Pages(pages) => pages.y > 0.", PATCH)
        self.assertIn(".pixel_delta(line_height, self.last_content.terminal_bounds.bounds.size)", PATCH)
        self.assertIn("pages.x * position_map.size.width", PATCH)
        self.assertIn("pages.y * position_map.size.height", PATCH)
        self.assertIn("@@ -538,3 +538,6 @@", PATCH)
        self.assertIn("f32::from(viewport_size.height) * pages.y", PATCH)
        self.assertIn("pages.x * viewport_size.width", PATCH)
        self.assertIn("pages.y * viewport_size.height", PATCH)
        self.assertIn("view_state.scroll_handle.viewport().size", PATCH)
        self.assertIn(
            "evt.delta.pixel_delta(window.line_height(), viewport_size)",
            PATCH,
        )
        self.assertIn("base_handle.viewport().size", PATCH)
        self.assertIn(
            "event.delta.pixel_delta(window.line_height(), viewport_size)",
            PATCH,
        )
        self.assertIn("ScrollDelta::Pixels(delta) => !delta.y.is_zero()", PATCH)
        self.assertIn("ScrollDelta::Lines(delta) => delta.y != 0.", PATCH)
        self.assertIn("ScrollDelta::Pages(delta) => delta.y != 0.", PATCH)
        self.assertIn("table_state.scroll_handle.viewport().size", PATCH)
        self.assertIn(
            "event.delta.pixel_delta(line_height, viewport_size)",
            PATCH,
        )
        self.assertIn("executor: gpui::BackgroundExecutor", PATCH)
        self.assertIn("executor.timer(duration).await", PATCH)
        self.assertIn("cx.background_executor().clone()", PATCH)
        self.assertIn("-        dispatcher: cx.background_executor().dispatcher().clone(),", PATCH)
        self.assertIn("+        executor: cx.background_executor().clone(),", PATCH)
        self.assertIn("@@ -2382,1 +2382,6 @@", PATCH)

    def test_scroll_patch_hunk_line_counts_are_valid(self):
        lines = PATCH.splitlines()
        for index, line in enumerate(lines):
            match = re.match(
                r"^@@ -([0-9]+)(?:,([0-9]+))? \+([0-9]+)(?:,([0-9]+))? @@",
                line,
            )
            if not match:
                continue
            old_expected = int(match.group(2) or "1")
            new_expected = int(match.group(4) or "1")
            old_actual = 0
            new_actual = 0
            for patch_line in lines[index + 1:]:
                if patch_line.startswith("@@ ") or patch_line.startswith("--- "):
                    break
                if patch_line.startswith((" ", "-")):
                    old_actual += 1
                if patch_line.startswith((" ", "+")):
                    new_actual += 1
            self.assertEqual(old_actual, old_expected, line)
            self.assertEqual(new_actual, new_expected, line)

    def test_fedora_prep_python_transforms_share_one_valid_heredoc(self):
        self.assertEqual(SPEC.count("python3 - <<'PY'"), 1)
        self.assertEqual(len(re.findall(r"(?m)^PY$", SPEC)), 1)
        heredoc_start = SPEC.index("python3 - <<'PY'")
        heredoc_end = SPEC.index("\nPY\n", heredoc_start)
        heredoc = SPEC[heredoc_start:heredoc_end]
        for source_path in (
            "crates/theme_settings/src/theme_settings.rs",
            "crates/markdown/src/mermaid.rs",
            "crates/livekit_client/src/livekit_client/playback.rs",
        ):
            self.assertIn(source_path, heredoc)

    def test_fedora_prep_removes_the_obsolete_macos_app_nap_call(self):
        self.assertIn("crates/livekit_client/src/livekit_client/playback.rs", SPEC)
        self.assertIn("executor.prevent_app_nap", SPEC)
        self.assertIn("App Nap is a macOS-only concern; Fedora builds target Linux.", SPEC)
        self.assertIn("Expected exactly one obsolete BackgroundExecutor::prevent_app_nap call", SPEC)

    def test_existing_theme_and_mermaid_consumers_handle_pages(self):
        self.assertGreaterEqual(
            SPEC.count("ScrollDelta::Pages(pages) => pages.y"),
            2,
        )

    def test_validation_builds_binaries_without_publishing(self):
        self.assertIn("work/zed-rc-gpui-scroll-api", WORKFLOW)
        self.assertIn("rpmbuild --rebuild", WORKFLOW)
        self.assertIn("Build and validate all five binary RPM packages", WORKFLOW)
        self.assertNotIn("  publish:", WORKFLOW)
        self.assertNotIn("gh release create", WORKFLOW)
        self.assertNotIn("gh release upload", WORKFLOW)
        self.assertNotIn("contents: write", WORKFLOW)


if __name__ == "__main__":
    unittest.main()

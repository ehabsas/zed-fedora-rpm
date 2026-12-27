#!/usr/bin/env python3
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = (ROOT / "zed.spec").read_text()
BUILDER = (ROOT / "scripts/build-srpm.sh").read_text()
GPUI_PATCHER = (ROOT / "scripts/apply-gpui-patches.sh").read_text()
WORKFLOW = (ROOT / ".github/workflows/validate.yml").read_text()
RELEASE_WORKFLOW = (ROOT / ".github/workflows/release.yml").read_text()
RTL_RC_WORKFLOW = (ROOT / ".github/workflows/rtl-rc-release.yml").read_text()

PATCHES = [
    "zed-editor-rtl-cursor.patch",
    "zed-editor-rtl-movement.patch",
    "zed-editor-rtl-navigation.patch",
    "markdown-preview-bidi-alignment.patch",
    "zed-cli-restore-window.patch",
    "zed-search-input-rtl.patch",
    "zed-editor-rtl-selection.patch",
    "gpui-rtl-cursor.patch",
    "gpui-rtl-direction.patch",
    "gpui-wgpu-rtl-glyph-order.patch",
    "gpui-rtl-selection-background.patch",
    "gpui-rtl-selection-highlight.patch",
]
GPUI_PATCHES = PATCHES[7:]
SOURCES = [
    "zed-nautilus.py",
    "zed-caja.py",
    "zed-dolphin.desktop",
    "zed-nemo-selected.nemo_action",
    "zed-nemo-background.nemo_action",
]


class RtlPackagingTests(unittest.TestCase):
    def test_cargo_uses_its_native_default_parallelism(self):
        self.assertNotRegex(SPEC, r"(?m)^\s*export CARGO_BUILD_JOBS=")
        self.assertIn("Leave CARGO_BUILD_JOBS unset", SPEC)

    def test_bundled_private_libraries_are_not_global_provides(self):
        self.assertIn(
            "%global __provides_exclude_from ^%{_libdir}/zed/lib/.*$",
            SPEC,
        )
        # Keep automatic Requires generation enabled for real runtime dependencies.
        self.assertNotIn("%global __requires_exclude", SPEC)
        self.assertNotIn("%global __requires_exclude_from", SPEC)

    def test_release_and_pinned_gpui_revision(self):
        self.assertRegex(SPEC, r"(?m)^Release:\s+[1-9][0-9]*%\{\?dist\}$")
        self.assertIn(
            "%global gpui_rtl_rev 72729192efec27c9f1072f5fba3c272dc38ee2fa",
            SPEC,
        )

    def test_every_patch_is_declared_and_applied(self):
        for index, name in enumerate(PATCHES):
            with self.subTest(patch=name):
                self.assertTrue((ROOT / "patches" / name).is_file())
                self.assertRegex(
                    SPEC, rf"(?m)^Patch{index}:\s+{re.escape(name)}$"
                )
                if index < 7:
                    self.assertIn(
                        f"patch --batch --forward -p{1 if index == 3 else 0} < %{{PATCH{index}}}",
                        SPEC,
                    )
                else:
                    self.assertIn(name, GPUI_PATCHER)

    def test_gpui_stays_a_separate_pinned_git_dependency(self):
        self.assertIn("Source6:        gpui-%{gpui_rtl_rev}.tar.gz", SPEC)
        self.assertIn("Source7:        apply-gpui-patches.sh", SPEC)
        self.assertIn("cargo fetch --locked", GPUI_PATCHER)
        self.assertIn("cargo metadata --format-version 1 --locked", GPUI_PATCHER)
        self.assertIn("git+https://github.com/zed-industries/gpui?rev=", GPUI_PATCHER)
        self.assertIn("%{SOURCE7} \"%{gpui_rtl_rev}\" \"%{_sourcedir}\"", SPEC)
        self.assertNotIn('[patch."https://github.com/zed-industries/gpui"]', SPEC)
        self.assertNotIn("vendor/gpui/crates/", SPEC)
        self.assertNotIn("perf-event = { package = ", SPEC)
        self.assertNotIn("sed -i", SPEC)
        self.assertNotIn("cat >> Cargo.toml", SPEC)

    def test_gpui_archive_is_only_used_to_validate_patch_context(self):
        self.assertIn('GPUI_VALIDATION_DIR="../gpui-validation"', SPEC)
        self.assertIn("tar -xzf %{SOURCE6}", SPEC)
        for name in GPUI_PATCHES:
            self.assertIn(name, BUILDER)
        self.assertIn('rm -rf "${GPUI_VALIDATION_DIR}"', SPEC)

    def test_builder_packages_the_patcher_and_checksums(self):
        self.assertIn(
            'install -m 0755 /work/scripts/apply-gpui-patches.sh',
            BUILDER,
        )
        self.assertIn("apply-gpui-patches.sh > /work/dist/zed-source-", BUILDER)
        self.assertNotIn("zed-sources-", BUILDER)
        self.assertIn("rpmbuild -bp", BUILDER)
        self.assertIn("rpmbuild -bs", BUILDER)
        self.assertNotIn("rpmbuild --rebuild", BUILDER)

    def test_gpui_patcher_targets_the_real_cargo_checkout(self):
        self.assertIn('package.get("name") != "gpui"', GPUI_PATCHER)
        self.assertIn("package.get(\"source\")", GPUI_PATCHER)
        self.assertIn("manifest.parent.parent.parent", GPUI_PATCHER)
        self.assertIn('patch --batch --forward -p0 -d "${GPUI_ROOT}"', GPUI_PATCHER)
        self.assertIn('printf \'Expected one Cargo checkout', GPUI_PATCHER)

    def test_file_manager_sources_and_subpackages(self):
        for index, name in enumerate(SOURCES, 1):
            with self.subTest(source=name):
                self.assertTrue((ROOT / "packaging" / name).is_file())
                self.assertRegex(
                    SPEC, rf"(?m)^Source{index}:\s+{re.escape(name)}$"
                )
                self.assertIn(name, BUILDER)
        for package in ("zed-nautilus", "zed-caja", "zed-nemo", "zed-dolphin"):
            self.assertIn(f"%package -n {package}", SPEC)
            self.assertIn(f"%files -n {package}", SPEC)

    def test_fedora_neutral_srpm_naming(self):
        self.assertIn('FEDORA_VERSION="$(rpm -E', BUILDER)
        self.assertIn('"/work/dist/$' + "{NVR}.src.rpm" + '"', BUILDER)
        self.assertNotIn(".fc44.src.rpm", BUILDER)

    def test_push_ci_is_validation_only_for_fedora_44_45(self):
        self.assertIn("integration/**", WORKFLOW)
        self.assertIn("fedora-version: [44, 45]", WORKFLOW)
        self.assertIn("tests/test_rtl_packaging.py", WORKFLOW)
        self.assertIn("scripts/apply-gpui-patches.sh", WORKFLOW)
        self.assertIn("rpmspec --parse /src/zed.spec", WORKFLOW)
        self.assertIn("test_rpm_license_layout.sh", WORKFLOW)
        self.assertNotIn("build-rpm:", WORKFLOW)
        self.assertNotRegex(WORKFLOW, r"(?m)^\s*rpmbuild\s+-(?:ba|bb|bc|bi|br)\b")
        self.assertNotIn("rpmbuild --rebuild", WORKFLOW)

    def test_release_resolution_is_idempotent_without_force(self):
        self.assertIn('FORCE: ${{ inputs.force }}', RELEASE_WORKFLOW)
        self.assertIn('if [[ "${VERSION}" == "${LAST_VERSION}" ]]; then', RELEASE_WORKFLOW)
        self.assertIn('if [[ "${FORCE}" == "true" ]]; then', RELEASE_WORKFLOW)
        self.assertIn("SHOULD_BUILD=false", RELEASE_WORKFLOW)
        self.assertIn('sort_by(ltrimstr("v") | split(".") | map(tonumber)) | last // empty', RELEASE_WORKFLOW)
        self.assertIn('if [[ "${SHOULD_BUILD}" == "true" ]]; then', RELEASE_WORKFLOW)
        self.assertIn("needs.resolve.outputs.should_build == 'true'", RELEASE_WORKFLOW)

    def test_rtl_rc_validates_all_five_binary_packages(self):
        for package in ("zed", "zed-nautilus", "zed-caja", "zed-nemo", "zed-dolphin"):
            self.assertIn(package, RTL_RC_WORKFLOW)
        self.assertIn("EXPECTED_NAMES=(zed zed-nautilus zed-caja zed-nemo zed-dolphin)", RTL_RC_WORKFLOW)
        self.assertIn('"${#EXPECTED_NAMES[@]}"', RTL_RC_WORKFLOW)
        self.assertIn('FOUND_NAMES["${NAME}"]=1', RTL_RC_WORKFLOW)
        self.assertIn('install -m 0644 "${RPM}" "${OUT}/"', RTL_RC_WORKFLOW)

    def test_validation_runs_srpm_preparation_without_binary_compile(self):
        self.assertIn("Validate SRPM preparation (no binary compile)", WORKFLOW)
        self.assertIn("scripts/build-srpm.sh", WORKFLOW)
        self.assertIn('zed-source-${VERSION}.sha256', WORKFLOW)
        self.assertNotIn("rpmbuild --rebuild", WORKFLOW)
        self.assertNotIn("script/bundle-linux", WORKFLOW)

if __name__ == "__main__":
    unittest.main()

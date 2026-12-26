#!/usr/bin/env python3
from pathlib import Path
import re
import unittest
ROOT = Path(__file__).resolve().parents[1]
SPEC = (ROOT / "zed.spec").read_text()
BUILDER = (ROOT / "scripts/build-srpm.sh").read_text()
WORKFLOW = (ROOT / ".github/workflows/validate.yml").read_text()
PATCHES = [
"zed-editor-rtl-cursor.patch","zed-editor-rtl-movement.patch","zed-editor-rtl-navigation.patch",
"markdown-preview-bidi-alignment.patch","zed-cli-restore-window.patch","zed-search-input-rtl.patch",
"zed-editor-rtl-selection.patch","gpui-rtl-cursor.patch","gpui-rtl-direction.patch",
"gpui-wgpu-rtl-glyph-order.patch","gpui-rtl-selection-background.patch","gpui-rtl-selection-highlight.patch"]
SOURCES = ["zed-nautilus.py","zed-caja.py","zed-dolphin.desktop","zed-nemo-selected.nemo_action","zed-nemo-background.nemo_action"]
GPUI_CRATES = {
"bench_metrics":"crates/bench_metrics","derive_refineable":"crates/refineable/derive_refineable",
"gpui":"crates/gpui","gpui_apple":"crates/gpui_apple","gpui_d3d11":"crates/gpui_d3d11",
"gpui_ios":"crates/gpui_ios","gpui_linux":"crates/gpui_linux","gpui_macos":"crates/gpui_macos",
"gpui_macros":"crates/gpui_macros","gpui_platform":"crates/gpui_platform",
"gpui_shared_string":"crates/gpui_shared_string","gpui_util":"crates/gpui_util",
"gpui_web":"crates/gpui_web","gpui_wgpu":"crates/gpui_wgpu","gpui_windows":"crates/gpui_windows",
"http_client":"crates/http_client","refineable":"crates/refineable","scheduler":"crates/scheduler",
"sum_tree":"crates/sum_tree"}
class RtlPackagingTests(unittest.TestCase):
    def test_cargo_uses_its_native_default_parallelism(self):
        self.assertNotRegex(SPEC, r"(?m)^\s*export CARGO_BUILD_JOBS=")
        self.assertIn("Leave CARGO_BUILD_JOBS unset", SPEC)

    def test_release_and_pinned_gpui_revision(self):
        self.assertRegex(SPEC,r"(?m)^Release:\s+13%\{\?dist\}$")
        self.assertIn("%global gpui_rtl_rev 72729192efec27c9f1072f5fba3c272dc38ee2fa",SPEC)
    def test_every_patch_is_declared_copied_and_applied(self):
        for i,name in enumerate(PATCHES):
            with self.subTest(patch=name):
                self.assertTrue((ROOT/"patches"/name).is_file())
                self.assertRegex(SPEC,rf"(?m)^Patch{i}:\s+{re.escape(name)}$")
                self.assertIn(name,BUILDER)
                self.assertIn(f"patch --batch --forward -p{1 if i==3 else 0} < %{{PATCH{i}}}",SPEC)
    def test_gpui_patches_apply_inside_the_vendor_tree(self):
        for index in range(7, 12):
            self.assertIn(
                f"(cd vendor/gpui && patch --batch --forward -p0 < %{{PATCH{index}}})",
                SPEC,
            )

    def test_all_gpui_workspace_crates_are_patched_locally(self):
        self.assertIn('[patch."https://github.com/zed-industries/gpui"]',SPEC)
        self.assertIn('perf-event = { package = "perf-event2", version = "0.7.4" }', SPEC)
        self.assertIn("sed -i", SPEC)
        self.assertLess(SPEC.index("sed -i"), SPEC.index("cat >> Cargo.toml"))
        for name,path in GPUI_CRATES.items():
            with self.subTest(crate=name):
                self.assertIn(f'{name} = {{ path = "vendor/gpui/{path}" }}',SPEC)
    def test_gpui_archive_and_offline_prep(self):
        self.assertIn("Source6:        gpui-%{gpui_rtl_rev}.tar.gz",SPEC)
        self.assertIn("tar -xzf %{SOURCE6} -C vendor/gpui --strip-components=1",SPEC)
        self.assertIn("gpui-$"+"{GPUI_RTL_REV}.tar.gz",BUILDER)
        self.assertIn("rpmbuild -bp --nodeps",BUILDER)
        self.assertIn('tar -tzf "${TOPDIR}/SOURCES/gpui-${GPUI_RTL_REV}.tar.gz" | grep -Fx "gpui-${GPUI_RTL_REV}/Cargo.toml" >/dev/null', BUILDER)
        self.assertNotIn("grep -Fqx", BUILDER)
    def test_file_manager_sources_and_subpackages(self):
        for i,name in enumerate(SOURCES,1):
            with self.subTest(source=name):
                self.assertTrue((ROOT/"packaging"/name).is_file())
                self.assertRegex(SPEC,rf"(?m)^Source{i}:\s+{re.escape(name)}$")
                self.assertIn(name,BUILDER)
        for package in ("zed-nautilus","zed-caja","zed-nemo","zed-dolphin"):
            self.assertIn(f"%package -n {package}",SPEC)
            self.assertIn(f"%files -n {package}",SPEC)
    def test_fedora_neutral_srpm_naming(self):
        self.assertIn('FEDORA_VERSION="$(rpm -E',BUILDER)
        self.assertIn('"/work/dist/$'+"{NVR}.src.rpm"+'"',BUILDER)
        self.assertNotIn(".fc44.src.rpm",BUILDER)
    def test_ci_covers_integration_and_fedora_44_45(self):
        self.assertIn("integration/**",WORKFLOW)
        self.assertIn("fedora-version: [44, 45]",WORKFLOW)
        self.assertIn("tests/test_rtl_packaging.py",WORKFLOW)
        self.assertIn('-e "VERSION=${VERSION}"',WORKFLOW)
        self.assertIn('-e "RELEASE=${RELEASE}"',WORKFLOW)
        self.assertIn("build-rpm:", WORKFLOW)
        self.assertIn("rpmbuild --rebuild", WORKFLOW)
        self.assertIn("zed-srpm-fedora-45", WORKFLOW)
if __name__ == "__main__":
    unittest.main()

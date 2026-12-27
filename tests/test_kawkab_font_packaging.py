from pathlib import Path
import unittest


class KawkabFontPackagingTests(unittest.TestCase):
    def test_font_package_is_noarch_and_uses_fedora_font_macros(self):
        spec = Path("packaging/kawkab-mono-fonts.spec").read_text()
        self.assertIn("%fontpkg", spec)
        self.assertIn("%fontfiles", spec)
        self.assertIn("fonts-rpm-macros", spec)
        build = Path("scripts/build-font-srpm.sh").read_text()
        self.assertIn("grep -Fxq noarch", build)
        self.assertIn("%global fontlicenses  OFL.txt", spec)

    def test_zed_recommends_font_and_overrides_only_upstream_defaults(self):
        spec = Path("zed.spec").read_text()
        patch = Path("patches/zed-kawkab-font-defaults.patch").read_text()
        self.assertIn("Recommends:     kawkab-mono-fonts", spec)
        self.assertNotIn("Requires:       kawkab-mono-fonts", spec)
        self.assertIn("%{PATCH12}", spec)
        self.assertIn('"buffer_font_family": "Kawkab Mono"', patch)
        self.assertIn('"ui_font_family": "Kawkab Mono"', patch)
        self.assertIn('"font_family": "Kawkab Mono"', patch)
        self.assertNotIn("settings.json", spec)

    def test_build_and_publish_font_before_zed(self):
        workflow = Path(".github/workflows/copr-publish.yml").read_text()
        self.assertLess(workflow.index("Submit Kawkab Mono font SRPM first"),
                        workflow.index("Submit Zed SRPM after Kawkab Mono succeeds"))
        self.assertIn("kawkab-font-copr-builds-succeeded", workflow)
        self.assertIn("zed-copr-builds-succeeded", workflow)

    def test_font_source_is_version_pinned(self):
        spec = Path("packaging/kawkab-mono-fonts.spec").read_text()
        self.assertIn("/v%{version}/kawkab-mono-%{version}.zip", spec)
        self.assertIn("/v%{version}/OFL.txt", spec)


if __name__ == "__main__":
    unittest.main()

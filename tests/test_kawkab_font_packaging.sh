#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."
grep -Fq 'Recommends:     kawkab-mono-fonts' zed.spec
if grep -Fq 'Requires:       kawkab-mono-fonts' zed.spec; then
  echo 'Kawkab Mono must remain a weak dependency, not a hard requirement.' >&2
  exit 1
fi
grep -Fq 'Patch12:         zed-kawkab-font-defaults.patch' zed.spec
grep -Fq 'patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p0 < %{PATCH12}' zed.spec
grep -Fq '"buffer_font_family": "Kawkab Mono"' patches/zed-kawkab-font-defaults.patch
grep -Fq '"ui_font_family": "Kawkab Mono"' patches/zed-kawkab-font-defaults.patch
grep -Fq '"font_family": "Kawkab Mono"' patches/zed-kawkab-font-defaults.patch
grep -Fq '%fontpkg' packaging/kawkab-mono-fonts.spec
grep -Fq '%fontfiles' packaging/kawkab-mono-fonts.spec
grep -Fq 'fonts-rpm-macros' packaging/kawkab-mono-fonts.spec
grep -Fq '%global fontlicenses  OFL.txt' packaging/kawkab-mono-fonts.spec
grep -Fq 'rpmbuild -ba' scripts/build-font-srpm.sh
grep -Fq 'sha256sum --check -' scripts/build-font-srpm.sh
grep -Fq 'kawkab-mono-fonts-0.501-1.fc44.src.rpm' .github/workflows/release.yml
grep -Fq 'Submit Kawkab Mono font SRPM first' .github/workflows/copr-publish.yml
grep -Fq 'Submit Zed SRPM after Kawkab Mono succeeds' .github/workflows/copr-publish.yml
echo "Kawkab Mono packaging integration checks passed."

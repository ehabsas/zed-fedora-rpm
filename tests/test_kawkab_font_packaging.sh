#!/usr/bin/env bash
set -Eeuo pipefail
grep -Fq 'Requires:       kawkab-mono-fonts' zed.spec
grep -Fq 'Patch12:         zed-kawkab-font-defaults.patch' zed.spec
grep -Fq 'patch --batch --forward -p1 < %{PATCH12}' zed.spec
grep -Fq '"buffer_font_family": "Kawkab Mono"' patches/zed-kawkab-font-defaults.patch
grep -Fq '"ui_font_family": "Kawkab Mono"' patches/zed-kawkab-font-defaults.patch
grep -Fq '"font_family": "Kawkab Mono"' patches/zed-kawkab-font-defaults.patch
grep -Fq 'BuildArch:      noarch' packaging/kawkab-mono-fonts.spec
grep -Fq '%_font_pkg *' packaging/kawkab-mono-fonts.spec
grep -Fq '%license OFL.txt' packaging/kawkab-mono-fonts.spec
grep -Fq 'fontpackages-filesystem' packaging/kawkab-mono-fonts.spec
grep -Fq 'kawkab-mono-fonts-0.501-1.fc44.src.rpm' .github/workflows/release.yml
grep -Fq 'Submit Kawkab Mono font SRPM first' .github/workflows/copr-publish.yml
grep -Fq 'Submit Zed SRPM after the font is available' .github/workflows/copr-publish.yml
echo "Kawkab Mono packaging integration checks passed."

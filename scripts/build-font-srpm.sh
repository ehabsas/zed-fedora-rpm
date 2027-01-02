#!/usr/bin/env bash
set -Eeuo pipefail

FONT_VERSION="0.501"
FONT_RELEASE="1"
FONT_ZIP_SHA256="11c06f57dddefaf0166d74caaa072865ab6ff8d34076e7ec5d2c20edda145666"
FONT_OFL_SHA256="d0bb837bd4b170f869602be4ce7164bd692ff77a9842ade72c7f09fa013f79db"
TOPDIR="/work/font-rpmbuild"
mkdir -p "${TOPDIR}"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS} /work/dist

dnf -y install rpm-build fonts-rpm-macros fontconfig unzip curl coreutils findutils
curl --proto '=https' --tlsv1.2 --fail --location --retry 3 --retry-all-errors \
  "https://github.com/aiaf/kawkab-mono/releases/download/v${FONT_VERSION}/kawkab-mono-${FONT_VERSION}.zip" \
  --output "${TOPDIR}/SOURCES/kawkab-mono-${FONT_VERSION}.zip"
curl --proto '=https' --tlsv1.2 --fail --location --retry 3 --retry-all-errors \
  "https://raw.githubusercontent.com/aiaf/kawkab-mono/v${FONT_VERSION}/OFL.txt" \
  --output "${TOPDIR}/SOURCES/OFL.txt"

printf '%s  %s\n' \
  "${FONT_ZIP_SHA256}" "${TOPDIR}/SOURCES/kawkab-mono-${FONT_VERSION}.zip" \
  "${FONT_OFL_SHA256}" "${TOPDIR}/SOURCES/OFL.txt" | sha256sum --check -

unzip -t "${TOPDIR}/SOURCES/kawkab-mono-${FONT_VERSION}.zip"
cp /work/packaging/kawkab-mono-fonts.spec "${TOPDIR}/SPECS/kawkab-mono-fonts.spec"
rpmbuild -ba --define "_topdir ${TOPDIR}" "${TOPDIR}/SPECS/kawkab-mono-fonts.spec"

mapfile -t SRPMS < <(find "${TOPDIR}/SRPMS" -type f -name "kawkab-mono-fonts-${FONT_VERSION}-*.src.rpm" -size +0c)
[[ "${#SRPMS[@]}" -eq 1 ]] || {
  echo "Expected exactly one Kawkab Mono SRPM; found ${#SRPMS[@]}" >&2
  exit 1
}

mapfile -t BINARY_RPMS < <(find "${TOPDIR}/RPMS" -type f -name "kawkab-mono-fonts-*.noarch.rpm" -size +0c)
[[ "${#BINARY_RPMS[@]}" -eq 1 ]] || {
  echo "Expected exactly one Kawkab Mono noarch binary RPM; found ${#BINARY_RPMS[@]}" >&2
  exit 1
}
BINARY_RPM="${BINARY_RPMS[0]}"
rpm -qp --qf '%{ARCH}' "${BINARY_RPM}" | grep -Fxq noarch
rpm -qp --requires "${BINARY_RPM}" > "${TOPDIR}/binary-requires.txt"
grep -Eq '^(fonts-filesystem|fontpackages-filesystem)( |$)' "${TOPDIR}/binary-requires.txt" || {
  echo "Font RPM is missing its Fedora font filesystem dependency." >&2
  exit 1
}
rpm -qpl "${BINARY_RPM}" > "${TOPDIR}/binary-files.txt"
FONT_COUNT="$(grep -Ec '/fonts/.*[.]ttf$' "${TOPDIR}/binary-files.txt" || true)"
[[ "${FONT_COUNT}" -eq 3 ]] || {
  echo "Expected three installed Kawkab Mono TTF faces; found ${FONT_COUNT}." >&2
  cat "${TOPDIR}/binary-files.txt" >&2
  exit 1
}
grep -q '/OFL.txt$' "${TOPDIR}/binary-files.txt" || {
  echo "Font RPM does not include the OFL license." >&2
  exit 1
}

NVR="$(rpm -qp --qf '%{NAME}-%{VERSION}-%{RELEASE}' "${SRPMS[0]}")"
EXPECTED="kawkab-mono-fonts-${FONT_VERSION}-${FONT_RELEASE}.fc$(rpm -E '%fedora')"
[[ "${NVR}" == "${EXPECTED}" ]] || {
  echo "Unexpected Kawkab Mono SRPM NVR: ${NVR} (expected ${EXPECTED})" >&2
  exit 1
}
install -pm0644 "${SRPMS[0]}" "/work/dist/${NVR}.src.rpm"
(
  cd "${TOPDIR}/SOURCES"
  sha256sum "kawkab-mono-${FONT_VERSION}.zip" OFL.txt > "/work/dist/kawkab-mono-${FONT_VERSION}.sha256"
)
echo "Built and verified ${NVR}.src.rpm plus its noarch binary RPM."

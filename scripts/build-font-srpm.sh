#!/usr/bin/env bash
set -Eeuo pipefail
FONT_VERSION="0.501"
FONT_RELEASE="1"
TOPDIR="/work/font-rpmbuild"
mkdir -p "${TOPDIR}"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS} /work/dist
dnf -y install rpm-build fonts-rpm-macros fontconfig unzip curl coreutils findutils
curl --proto '=https' --tlsv1.2 --fail --location --retry 3 --retry-all-errors \
  "https://github.com/aiaf/kawkab-mono/releases/download/v${FONT_VERSION}/kawkab-mono-${FONT_VERSION}.zip" \
  --output "${TOPDIR}/SOURCES/kawkab-mono-${FONT_VERSION}.zip"
curl --proto '=https' --tlsv1.2 --fail --location --retry 3 --retry-all-errors \
  "https://raw.githubusercontent.com/aiaf/kawkab-mono/v${FONT_VERSION}/OFL.txt" \
  --output "${TOPDIR}/SOURCES/OFL.txt"
unzip -t "${TOPDIR}/SOURCES/kawkab-mono-${FONT_VERSION}.zip"
cp /work/packaging/kawkab-mono-fonts.spec "${TOPDIR}/SPECS/kawkab-mono-fonts.spec"
rpmbuild -ba --define "_topdir ${TOPDIR}" "${TOPDIR}/SPECS/kawkab-mono-fonts.spec"
mapfile -t SRPMS < <(find "${TOPDIR}/SRPMS" -maxdepth 1 -type f -name "kawkab-mono-fonts-${FONT_VERSION}-*.src.rpm" -size +0c)
[[ "${#SRPMS[@]}" -eq 1 ]] || { echo "Expected exactly one Kawkab Mono SRPM; found ${#SRPMS[@]}" >&2; exit 1; }
BINARY_RPM="$(find "${TOPDIR}/RPMS/noarch" -maxdepth 1 -type f -name 'kawkab-mono-fonts-*.noarch.rpm' -size +0c | head -n1)"
[[ -n "${BINARY_RPM}" ]] || { echo "Kawkab Mono noarch binary RPM was not built." >&2; exit 1; }
rpm -qp --requires "${BINARY_RPM}" | grep -Eq '^(fonts-filesystem|fontpackages-filesystem)( |$)' || {
  echo "Font RPM is missing its Fedora font filesystem dependency." >&2
  exit 1
}
rpm -qpl "${BINARY_RPM}" | grep -Eq '/fonts/.*\\.ttf
EXPECTED="kawkab-mono-fonts-${FONT_VERSION}-${FONT_RELEASE}.fc$(rpm -E '%fedora')"
[[ "${NVR}" == "${EXPECTED}" ]] || { echo "Unexpected Kawkab Mono SRPM NVR: ${NVR} (expected ${EXPECTED})" >&2; exit 1; }
install -pm0644 "${SRPMS[0]}" "/work/dist/${NVR}.src.rpm"
(cd "${TOPDIR}/SOURCES" && sha256sum "kawkab-mono-${FONT_VERSION}.zip" OFL.txt > "/work/dist/kawkab-mono-${FONT_VERSION}.sha256")
echo "Built ${NVR}.src.rpm"
 || {
  echo "Font RPM does not contain installed TTF files." >&2
  exit 1
}
rpm -qpl "${BINARY_RPM}" | grep -q '/OFL.txt
EXPECTED="kawkab-mono-fonts-${FONT_VERSION}-${FONT_RELEASE}.fc$(rpm -E '%fedora')"
[[ "${NVR}" == "${EXPECTED}" ]] || { echo "Unexpected Kawkab Mono SRPM NVR: ${NVR} (expected ${EXPECTED})" >&2; exit 1; }
install -pm0644 "${SRPMS[0]}" "/work/dist/${NVR}.src.rpm"
(cd "${TOPDIR}/SOURCES" && sha256sum "kawkab-mono-${FONT_VERSION}.zip" OFL.txt > "/work/dist/kawkab-mono-${FONT_VERSION}.sha256")
echo "Built ${NVR}.src.rpm"
 || {
  echo "Font RPM does not include the OFL license." >&2
  exit 1
}
NVR="$(rpm -qp --qf '%{NAME}-%{VERSION}-%{RELEASE}' "${SRPMS[0]}")"
EXPECTED="kawkab-mono-fonts-${FONT_VERSION}-${FONT_RELEASE}.fc$(rpm -E '%fedora')"
[[ "${NVR}" == "${EXPECTED}" ]] || { echo "Unexpected Kawkab Mono SRPM NVR: ${NVR} (expected ${EXPECTED})" >&2; exit 1; }
install -pm0644 "${SRPMS[0]}" "/work/dist/${NVR}.src.rpm"
(cd "${TOPDIR}/SOURCES" && sha256sum "kawkab-mono-${FONT_VERSION}.zip" OFL.txt > "/work/dist/kawkab-mono-${FONT_VERSION}.sha256")
echo "Built ${NVR}.src.rpm"

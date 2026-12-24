#!/usr/bin/env bash
set -Eeuo pipefail

VERSION="${1:?Usage: build-srpm.sh VERSION RELEASE}"
RELEASE="${2:?Usage: build-srpm.sh VERSION RELEASE}"
[[ "${VERSION}" =~ ^[0-9]+\.[0-9]+\.[0-9]+([.-][0-9A-Za-z.-]+)?$ ]]
[[ "${RELEASE}" =~ ^[0-9]+$ ]]

dnf -y install rpm-build curl jq tar gzip git patch
TOPDIR="/work/rpmbuild"
mkdir -p "${TOPDIR}"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS} /work/dist

API_CURL_ARGS=(--proto =https --tlsv1.2 --fail --location --retry 3 --retry-all-errors
  --header "Accept: application/vnd.github+json")
if [[ -n "${GITHUB_TOKEN:-}" ]]; then
  API_CURL_ARGS+=(--header "Authorization: Bearer ${GITHUB_TOKEN}")
fi
REF_JSON="$(curl "${API_CURL_ARGS[@]}" \
  "https://api.github.com/repos/zed-industries/zed/git/ref/tags/v${VERSION}")"
OBJECT_TYPE="$(jq -r ".object.type" <<< "${REF_JSON}")"
OBJECT_SHA="$(jq -r ".object.sha" <<< "${REF_JSON}")"
while [[ "${OBJECT_TYPE}" == "tag" ]]; do
  TAG_JSON="$(curl "${API_CURL_ARGS[@]}" \
    "https://api.github.com/repos/zed-industries/zed/git/tags/${OBJECT_SHA}")"
  OBJECT_TYPE="$(jq -r ".object.type" <<< "${TAG_JSON}")"
  OBJECT_SHA="$(jq -r ".object.sha" <<< "${TAG_JSON}")"
done
[[ "${OBJECT_TYPE}" == "commit" && "${OBJECT_SHA}" =~ ^[0-9a-f]{40}$ ]]

curl --proto =https --tlsv1.2 --fail --location --retry 3 --retry-all-errors \
  "https://github.com/zed-industries/zed/archive/${OBJECT_SHA}.tar.gz" \
  --output "${TOPDIR}/SOURCES/upstream-${VERSION}.tar.gz"
mkdir -p "${TOPDIR}/BUILD/source"
tar -xzf "${TOPDIR}/SOURCES/upstream-${VERSION}.tar.gz" -C "${TOPDIR}/BUILD/source"
test -d "${TOPDIR}/BUILD/source/zed-${OBJECT_SHA}"
mv "${TOPDIR}/BUILD/source/zed-${OBJECT_SHA}" "${TOPDIR}/BUILD/zed-${VERSION}"
# Normalize archive ordering, timestamps, and ownership; omit gzip's timestamp/name.
tar --sort=name --mtime='@0' --owner=0 --group=0 --numeric-owner \
  -cf - -C "${TOPDIR}/BUILD" "zed-${VERSION}" | \
  gzip -n > "${TOPDIR}/SOURCES/v${VERSION}.tar.gz"
rm -rf "${TOPDIR}/BUILD/source" "${TOPDIR}/SOURCES/upstream-${VERSION}.tar.gz"

printf "%s\n" "${OBJECT_SHA}" > "/work/dist/zed-source-${VERSION}.commit"
(
  cd "${TOPDIR}/SOURCES"
  sha256sum "v${VERSION}.tar.gz" > "/work/dist/zed-source-${VERSION}.sha256"
)

cp /work/zed.spec "${TOPDIR}/SPECS/zed.spec"
# Keep this explicit source list in sync with Patch0..Patch9 in zed.spec.
install -m 0644 /work/patches/zed-editor-rtl-cursor.patch "${TOPDIR}/SOURCES/zed-editor-rtl-cursor.patch"
install -m 0644 /work/patches/gpui-rtl-cursor.patch "${TOPDIR}/SOURCES/gpui-rtl-cursor.patch"
install -m 0644 /work/patches/gpui-rtl-direction.patch "${TOPDIR}/SOURCES/gpui-rtl-direction.patch"
install -m 0644 /work/patches/zed-editor-rtl-navigation.patch "${TOPDIR}/SOURCES/zed-editor-rtl-navigation.patch"
install -m 0644 /work/patches/zed-editor-rtl-movement.patch "${TOPDIR}/SOURCES/zed-editor-rtl-movement.patch"
install -m 0644 /work/patches/gpui-wgpu-rtl-glyph-order.patch "${TOPDIR}/SOURCES/gpui-wgpu-rtl-glyph-order.patch"
install -m 0644 /work/patches/markdown-preview-bidi-alignment.patch "${TOPDIR}/SOURCES/markdown-preview-bidi-alignment.patch"
install -m 0644 /work/patches/gpui-rtl-selection-background.patch "${TOPDIR}/SOURCES/gpui-rtl-selection-background.patch"
install -m 0644 /work/patches/zed-cli-restore-window.patch "${TOPDIR}/SOURCES/zed-cli-restore-window.patch"
install -m 0644 /work/patches/zed-search-input-rtl.patch "${TOPDIR}/SOURCES/zed-search-input-rtl.patch"
install -m 0644 /work/packaging/zed-nautilus.py "${TOPDIR}/SOURCES/zed-nautilus.py"
install -m 0644 /work/packaging/zed-dolphin.desktop "${TOPDIR}/SOURCES/zed-dolphin.desktop"
install -m 0644 /work/packaging/zed-nemo-selected.nemo_action "${TOPDIR}/SOURCES/zed-nemo-selected.nemo_action"
install -m 0644 /work/packaging/zed-nemo-background.nemo_action "${TOPDIR}/SOURCES/zed-nemo-background.nemo_action"
install -m 0644 /work/packaging/zed-caja.py "${TOPDIR}/SOURCES/zed-caja.py"
rpmbuild -bs --define "_topdir ${TOPDIR}" "${TOPDIR}/SPECS/zed.spec"
# Exercise %prep to verify the normalized archive root and deterministic Git snapshot.
rpmbuild -bp --nodeps --define "_topdir ${TOPDIR}" "${TOPDIR}/SPECS/zed.spec"

mapfile -t SRPMS < <(find "${TOPDIR}/SRPMS" -maxdepth 1 -type f -name "zed-${VERSION}-${RELEASE}*.src.rpm" -size +0c)
if [[ "${#SRPMS[@]}" -ne 1 ]]; then
  echo "Expected exactly one SRPM; found ${#SRPMS[@]}" >&2
  find "${TOPDIR}/SRPMS" -maxdepth 1 -type f -print
  exit 1
fi
install -m 0644 "${SRPMS[0]}" "/work/dist/zed-${VERSION}-${RELEASE}.fc44.src.rpm"
NVR="$(rpm -qp --qf '%{NAME}-%{VERSION}-%{RELEASE}' "/work/dist/zed-${VERSION}-${RELEASE}.fc44.src.rpm")"
[[ "${NVR}" == "zed-${VERSION}-${RELEASE}.fc44" ]]
echo "Built ${NVR}.src.rpm from upstream commit ${OBJECT_SHA}"

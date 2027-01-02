#!/usr/bin/env bash
set -Eeuo pipefail
VERSION="${1:?Usage: build-srpm.sh VERSION RELEASE}"
RELEASE="${2:?Usage: build-srpm.sh VERSION RELEASE}"
[[ "${VERSION}" =~ ^[0-9]+\.[0-9]+\.[0-9]+([.-][0-9A-Za-z.-]+)?$ ]]
[[ "${RELEASE}" =~ ^[0-9]+$ ]]
dnf -y install rpm-build curl jq tar gzip git patch python3 coreutils findutils
FEDORA_VERSION="$(rpm -E '%fedora')"
[[ "${FEDORA_VERSION}" == "44" || "${FEDORA_VERSION}" == "45" ]] || {
  echo "Unsupported Fedora version: ${FEDORA_VERSION} (expected 44 or 45)" >&2
  exit 1
}
GPUI_RTL_REV="$(awk '$1 == "%global" && $2 == "gpui_rtl_rev" { print $3; exit }' /work/zed.spec)"
RUST_TOOLCHAIN="$(awk '$1 == "%global" && $2 == "rust_toolchain" { print $3; exit }' /work/zed.spec)"
[[ "${GPUI_RTL_REV}" =~ ^[0-9a-f]{40}$ ]] || {
  echo "Could not parse %global gpui_rtl_rev from zed.spec." >&2
  exit 1
}
[[ -n "${RUST_TOOLCHAIN}" ]] || {
  echo "Could not parse %global rust_toolchain from zed.spec." >&2
  exit 1
}
TOPDIR="/work/rpmbuild"
mkdir -p "${TOPDIR}"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS} /work/dist
rm -f "${TOPDIR}/SRPMS/"*.src.rpm
API_CURL_ARGS=(--proto =https --tlsv1.2 --fail --location --retry 3 --retry-all-errors
  --header "Accept: application/vnd.github+json")
if [[ -n "${GITHUB_TOKEN:-}" ]]; then
  API_CURL_ARGS+=(--header "Authorization: Bearer ${GITHUB_TOKEN}")
fi
REF_JSON="$(curl "${API_CURL_ARGS[@]}" "https://api.github.com/repos/zed-industries/zed/git/ref/tags/v${VERSION}")"
OBJECT_TYPE="$(jq -r ".object.type" <<< "${REF_JSON}")"
OBJECT_SHA="$(jq -r ".object.sha" <<< "${REF_JSON}")"
while [[ "${OBJECT_TYPE}" == "tag" ]]; do
  TAG_JSON="$(curl "${API_CURL_ARGS[@]}" "https://api.github.com/repos/zed-industries/zed/git/tags/${OBJECT_SHA}")"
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
python3 - "${TOPDIR}/BUILD/zed-${VERSION}/Cargo.lock" "${GPUI_RTL_REV}" <<'PY'
import re
import sys
import tomllib
from pathlib import Path

lock_path, expected_rev = sys.argv[1:]
lock = tomllib.loads(Path(lock_path).read_text(encoding="utf-8"))
matches = [package for package in lock.get("package", []) if package.get("name") == "gpui"]
if len(matches) != 1:
    raise SystemExit(f"Expected exactly one gpui package in Cargo.lock; found {len(matches)}")
source = matches[0].get("source", "")
match = re.fullmatch(
    r"git\+https://github\.com/zed-industries/gpui\?rev=([0-9a-f]{40})#\1",
    source,
)
if not match:
    raise SystemExit(f"Unexpected gpui Cargo.lock source: {source}")
if match.group(1) != expected_rev:
    raise SystemExit(
        f"Cargo.lock pins GPUI {match.group(1)} but zed.spec uses {expected_rev}"
    )
PY
grep -Fxq "channel = \"${RUST_TOOLCHAIN}\"" "${TOPDIR}/BUILD/zed-${VERSION}/rust-toolchain.toml" || {
  echo "Upstream rust-toolchain.toml does not match %global rust_toolchain ${RUST_TOOLCHAIN}." >&2
  exit 1
}
tar --sort=name --mtime='@0' --owner=0 --group=0 --numeric-owner \
  -cf - -C "${TOPDIR}/BUILD" "zed-${VERSION}" | gzip -n > "${TOPDIR}/SOURCES/v${VERSION}.tar.gz"
rm -rf "${TOPDIR}/BUILD/source" "${TOPDIR}/SOURCES/upstream-${VERSION}.tar.gz"
PATCHES=(
  zed-editor-rtl-cursor.patch zed-editor-rtl-movement.patch
  zed-editor-rtl-navigation.patch markdown-preview-bidi-alignment.patch
  zed-cli-restore-window.patch zed-search-input-rtl.patch
  zed-editor-rtl-selection.patch zed-kawkab-font-defaults.patch gpui-rtl-cursor.patch
  gpui-rtl-direction.patch gpui-wgpu-rtl-glyph-order.patch
  gpui-rtl-selection-background.patch gpui-rtl-selection-highlight.patch
)
for patch_file in "${PATCHES[@]}"; do
  install -m 0644 "/work/patches/${patch_file}" "${TOPDIR}/SOURCES/${patch_file}"
done
INTEGRATIONS=(
  zed-nautilus.py zed-caja.py zed-dolphin.desktop
  zed-nemo-selected.nemo_action zed-nemo-background.nemo_action
)
for source_file in "${INTEGRATIONS[@]}"; do
  install -m 0644 "/work/packaging/${source_file}" "${TOPDIR}/SOURCES/${source_file}"
done
install -m 0755 /work/scripts/apply-gpui-patches.sh "${TOPDIR}/SOURCES/apply-gpui-patches.sh"
curl --proto =https --tlsv1.2 --fail --location --retry 3 --retry-all-errors \
  "https://github.com/zed-industries/gpui/archive/${GPUI_RTL_REV}.tar.gz" \
  --output "${TOPDIR}/SOURCES/gpui-${GPUI_RTL_REV}.tar.gz"
tar -tzf "${TOPDIR}/SOURCES/gpui-${GPUI_RTL_REV}.tar.gz" | grep -Fx "gpui-${GPUI_RTL_REV}/Cargo.toml" >/dev/null
(
  cd "${TOPDIR}/SOURCES"
  sha256sum v"${VERSION}".tar.gz gpui-"${GPUI_RTL_REV}".tar.gz "${PATCHES[@]}" "${INTEGRATIONS[@]}" apply-gpui-patches.sh > /work/dist/zed-source-"${VERSION}".sha256
)
printf "%s\n" "${OBJECT_SHA}" > "/work/dist/zed-source-${VERSION}.commit"
printf "%s\n" "${GPUI_RTL_REV}" > "/work/dist/zed-gpui-${VERSION}.commit"
cp /work/zed.spec "${TOPDIR}/SPECS/zed.spec"
rpmbuild -bp --nodeps --define "_topdir ${TOPDIR}" "${TOPDIR}/SPECS/zed.spec"
rpmbuild -bs --define "_topdir ${TOPDIR}" "${TOPDIR}/SPECS/zed.spec"
mapfile -t SRPMS < <(find "${TOPDIR}/SRPMS" -maxdepth 1 -type f -name "zed-${VERSION}-*.src.rpm" -size +0c)
if [[ "${#SRPMS[@]}" -ne 1 ]]; then
  echo "Expected exactly one SRPM; found ${#SRPMS[@]}" >&2
  find "${TOPDIR}/SRPMS" -maxdepth 1 -type f -print
  exit 1
fi
NVR="$(rpm -qp --qf '%{NAME}-%{VERSION}-%{RELEASE}' "${SRPMS[0]}")"
EXPECTED_NVR="zed-${VERSION}-${RELEASE}.fc${FEDORA_VERSION}"
if [[ "${NVR}" != "${EXPECTED_NVR}" ]]; then
  echo "Unexpected SRPM NVR: ${NVR} (expected ${EXPECTED_NVR})" >&2
  exit 1
fi
install -m 0644 "${SRPMS[0]}" "/work/dist/${NVR}.src.rpm"
echo "Built ${NVR}.src.rpm from Zed commit ${OBJECT_SHA} with GPUI ${GPUI_RTL_REV}"

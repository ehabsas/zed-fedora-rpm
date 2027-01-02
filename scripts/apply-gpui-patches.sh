#!/usr/bin/env bash
set -Eeuo pipefail

GPUI_REV="${1:?Usage: apply-gpui-patches.sh GPUI_REV PATCH_DIR}"
PATCH_DIR="${2:?Usage: apply-gpui-patches.sh GPUI_REV PATCH_DIR}"
EXPECTED_SOURCE="git+https://github.com/zed-industries/gpui?rev=${GPUI_REV}#"

command -v cargo >/dev/null
command -v python3 >/dev/null
command -v patch >/dev/null

# Fetch through Cargo first so we modify the exact source Cargo will compile.
cargo fetch --locked
METADATA_FILE="$(mktemp)"
trap 'rm -f "${METADATA_FILE}"' EXIT
cargo metadata --format-version 1 --locked > "${METADATA_FILE}"

mapfile -t GPUI_ROOTS < <(
    python3 - "${METADATA_FILE}" "${EXPECTED_SOURCE}" <<'PY'
import json
import sys
from pathlib import Path

metadata_path, expected_source = sys.argv[1:]
metadata = json.loads(Path(metadata_path).read_text())
roots = set()

for package in metadata["packages"]:
    if package.get("name") != "gpui":
        continue
    if not (package.get("source") or "").startswith(expected_source):
        continue

    manifest = Path(package["manifest_path"]).resolve()
    root = manifest.parent.parent.parent
    root_manifest = root / "Cargo.toml"
    if not root_manifest.is_file():
        raise SystemExit(f"GPUI workspace manifest is missing: {root_manifest}")
    if "[workspace]" not in root_manifest.read_text():
        raise SystemExit(f"GPUI checkout is not a Cargo workspace: {root_manifest}")
    roots.add(str(root))

for root in sorted(roots):
    print(root)
PY
)

if [[ "${#GPUI_ROOTS[@]}" -ne 1 ]]; then
    printf 'Expected one Cargo checkout for GPUI revision %s; found %s\n' \
        "${GPUI_REV}" "${#GPUI_ROOTS[@]}" >&2
    printf 'Cargo GPUI roots: %s\n' "${GPUI_ROOTS[*]:-<none>}" >&2
    exit 1
fi

GPUI_ROOT="${GPUI_ROOTS[0]}"
PATCHES=(
    gpui-rtl-cursor.patch
    gpui-rtl-direction.patch
    gpui-wgpu-rtl-glyph-order.patch
    gpui-rtl-selection-background.patch
    gpui-rtl-selection-highlight.patch
)

printf 'Applying GPUI RTL patches to Cargo Git checkout: %s\n' "${GPUI_ROOT}"
for patch_file in "${PATCHES[@]}"; do
    test -s "${PATCH_DIR}/${patch_file}"
    patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p0 -d "${GPUI_ROOT}" \
        -i "${PATCH_DIR}/${patch_file}"
done

printf 'Applied %s GPUI patches to pinned revision %s\n' \
    "${#PATCHES[@]}" "${GPUI_REV}"

#!/usr/bin/env bash
set -Eeuo pipefail

SOURCE_DIR="${1:?Usage: test-gpui-rtl.sh ZED_SOURCE_DIR}"
GPUI_DIR="${SOURCE_DIR}/vendor/gpui"
[[ -f "${GPUI_DIR}/Cargo.toml" ]]
[[ -f "${GPUI_DIR}/crates/gpui/src/text_system/line.rs" ]]

# Install the SPEC's native build requirements so GPUI's Linux test-support
# feature can compile in the same Fedora environment used for RPM validation.
dnf -y install dnf-plugins-core
dnf builddep -y /work/zed.spec

if ! command -v rustup >/dev/null 2>&1; then
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | \
        sh -s -- -y --no-modify-path --default-toolchain none
fi
export PATH="${HOME}/.cargo/bin:${PATH}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-${GPUI_DIR}/target}"
rustup toolchain install 1.100.0 --profile minimal

# These tests exercise the exact GPUI revision and patch embedded in the SRPM.
# Run the complete text-system test group, not only the new cursor unit tests.
cargo +1.100.0 test \
    --manifest-path "${GPUI_DIR}/Cargo.toml" \
    -p gpui --lib --features test-support \
    --jobs "${CARGO_BUILD_JOBS:-2}" \
    text_system::

# Compile the editor crate against the patched local GPUI dependency so the
# visual navigation backport is type-checked as part of the same source tree.
cargo +1.100.0 check \
    --manifest-path "${SOURCE_DIR}/Cargo.toml" \
    -p editor \
    --jobs "${CARGO_BUILD_JOBS:-2}"

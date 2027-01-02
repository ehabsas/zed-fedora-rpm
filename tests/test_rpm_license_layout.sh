#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."

command -v rpmbuild >/dev/null
command -v rpm >/dev/null
test -f zed.spec

WORK="$(mktemp -d)"
trap 'rm -rf "${WORK}"' EXIT
TOPDIR="${WORK}/rpmbuild"
mkdir -p "${TOPDIR}"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS}

# Reuse the actual license directives from zed.spec, rather than duplicating
# a second, hand-maintained %files section in this test.
awk '
    /^%files$/ { in_files = 1; next }
    /^%files[[:space:]]/ { in_files = 0 }
    /^%changelog$/ { in_files = 0 }
    in_files && /^%license[[:space:]]/ { print }
' zed.spec > "${WORK}/license-files.list"

test "$(wc -l < "${WORK}/license-files.list")" -eq 3
grep -Fxq '%license %{_licensedir}/zed/LICENSE-GPL' "${WORK}/license-files.list"
grep -Fxq '%license %{_licensedir}/zed/LICENSE-APACHE' "${WORK}/license-files.list"
grep -Fxq '%license %{_licensedir}/zed/licenses.md' "${WORK}/license-files.list"

cat > "${TOPDIR}/SPECS/license-layout-test.spec" <<'SPEC'
Name:           zed-license-layout-test
Version:        1
Release:        1%{?dist}
Summary:        Regression test for Zed license file placement
License:        GPL-3.0-or-later AND Apache-2.0
BuildArch:      noarch

%description
Builds the exact license file directives extracted from zed.spec.

%install
install -Dpm 0644 /dev/null "%{buildroot}%{_licensedir}/zed/LICENSE-GPL"
install -Dpm 0644 /dev/null "%{buildroot}%{_licensedir}/zed/LICENSE-APACHE"
install -Dpm 0644 /dev/null "%{buildroot}%{_licensedir}/zed/licenses.md"

%files
SPEC

cat "${WORK}/license-files.list" >> "${TOPDIR}/SPECS/license-layout-test.spec"

rpmbuild -bb "${TOPDIR}/SPECS/license-layout-test.spec" \
    --define "_topdir ${TOPDIR}"

RPM_FILE="$(find "${TOPDIR}/RPMS" -type f -name '*.rpm' -print -quit)"
test -n "${RPM_FILE}"

for license in LICENSE-GPL LICENSE-APACHE licenses.md; do
    rpm -qpl "${RPM_FILE}" | grep -Fx "/usr/share/licenses/zed/${license}"
    rpm -qp --licensefiles "${RPM_FILE}" | grep -Fx "/usr/share/licenses/zed/${license}"
done

echo "Zed SPEC license directives passed the RPM build test."

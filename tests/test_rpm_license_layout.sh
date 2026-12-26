#!/usr/bin/env bash
set -Eeuo pipefail

command -v rpmbuild >/dev/null
command -v rpm >/dev/null

WORK="$(mktemp -d)"
trap 'rm -rf "${WORK}"' EXIT
TOPDIR="${WORK}/rpmbuild"
mkdir -p "${TOPDIR}"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS}

cat > "${TOPDIR}/SPECS/license-layout-test.spec" <<'SPEC'
Name:           zed-license-layout-test
Version:        1
Release:        1%{?dist}
Summary:        Regression test for Fedora license file placement
License:        MIT
BuildArch:      noarch

%description
A minimal package validating the %{_licensedir} path used by zed.spec.

%install
install -Dpm 0644 /dev/null "%{buildroot}%{_licensedir}/zed/licenses.md"

%files
%license %{_licensedir}/zed/licenses.md
SPEC

rpmbuild -bb "${TOPDIR}/SPECS/license-layout-test.spec" \
    --define "_topdir ${TOPDIR}"

RPM_FILE="$(find "${TOPDIR}/RPMS" -type f -name '*.rpm' -print -quit)"
test -n "${RPM_FILE}"

rpm -qpl "${RPM_FILE}" | grep -Fx '/usr/share/licenses/zed/licenses.md'
rpm -qp --licensefiles "${RPM_FILE}" | grep -Fx '/usr/share/licenses/zed/licenses.md'

echo "RPM license placement test passed."

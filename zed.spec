%global debug_package %{nil}

Name:           zed
Version:        1.33.0
Release:        3%{?dist}
Packager:       Ehab El-Gedawy <ehabsas@gmail.com>
Summary:        High-performance, multiplayer code editor
License:        GPL-3.0-or-later
URL:            https://zed.dev/
Source0:        https://github.com/zed-industries/zed/archive/refs/tags/v%{version}.tar.gz

ExclusiveArch:  x86_64 aarch64

BuildRequires:  alsa-lib-devel
BuildRequires:  binutils
BuildRequires:  clang
BuildRequires:  cmake
BuildRequires:  curl
BuildRequires:  desktop-file-utils
BuildRequires:  fontconfig-devel
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  gettext
BuildRequires:  gzip
BuildRequires:  git
BuildRequires:  glib2-devel
BuildRequires:  jq
BuildRequires:  libva-devel
BuildRequires:  libxcb-devel
BuildRequires:  libxkbcommon-x11-devel
BuildRequires:  libzstd-devel
BuildRequires:  llvm
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  musl-gcc
BuildRequires:  openssl-devel
BuildRequires:  patchelf
BuildRequires:  perl-File-Compare
BuildRequires:  perl-File-Copy
BuildRequires:  perl-FindBin
BuildRequires:  perl-IPC-Cmd
BuildRequires:  pipewire-devel
BuildRequires:  pkgconf-pkg-config
BuildRequires:  sqlite-devel
BuildRequires:  tar
BuildRequires:  vulkan-loader-devel
BuildRequires:  wayland-devel

%description
Zed is a high-performance, multiplayer code editor designed for speed and
collaboration. This package provides the native Linux editor and command-line
interface, integrated with Fedora's RPM and desktop environments.

%prep
%autosetup -n zed-%{version}

# The upstream Linux bundler records the source revision with git. GitHub's
# release archive has no .git directory, so create a deterministic local one.
git init
git add -A
GIT_AUTHOR_DATE='2000-01-01T00:00:00Z' \
GIT_COMMITTER_DATE='2000-01-01T00:00:00Z' \
git -c user.name='Fedora RPM Build' \
    -c user.email='rpm-build@localhost' \
    commit -m 'Fedora source snapshot'

%build
export PATH="${HOME}/.cargo/bin:${PATH}"
export ZED_UPDATE_EXPLANATION="Zed is managed by RPM. Update it with DNF."
export CC=/usr/bin/clang
export LLD=/usr/bin/ld.lld

curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | \
    sh -s -- -y --no-modify-path --default-toolchain none

rustup toolchain install 1.100.0 --profile minimal \
    --component rustfmt --component clippy --component rust-analyzer --component rust-src \
    --target wasm32-wasip2 --target wasm32-unknown-unknown

env -u RUSTFLAGS -u CARGO_ENCODED_RUSTFLAGS ./script/bundle-linux --skip-sentry

%check
# Keep the synthetic source revision stable across identical SRPM rebuilds.
test "$(git log -1 --format=%aI)" = "2000-01-01T00:00:00+00:00"
test "$(git log -1 --format=%cI)" = "2000-01-01T00:00:00+00:00"
BUNDLE="target/release/zed-linux-$(uname -m).tar.gz"
test -s "${BUNDLE}"
# Zed v1.33.0 gates automatic polling on the compile-time/runtime explanation.
# Require the package-manager message to be embedded in the final application.
tar -xOf "${BUNDLE}" zed.app/bin/zed | strings | \
    grep -Fq "Zed is managed by RPM. Update it with DNF."
tar -tzf "target/release/zed-linux-$(uname -m).tar.gz" | \
    grep -qx 'zed.app/bin/zed'
tar -tzf "target/release/zed-linux-$(uname -m).tar.gz" | \
    grep -qx 'zed.app/libexec/zed-editor'
tar -tzf "target/release/zed-linux-$(uname -m).tar.gz" | \
    grep -qx 'zed.app/licenses.md'

%install
install -d "%{buildroot}%{_bindir}"
install -d "%{buildroot}%{_libdir}/zed"
tar -xzf "target/release/zed-linux-$(uname -m).tar.gz" \
    -C "%{buildroot}%{_libdir}/zed" --strip-components=1

# Fedora RPM QA rejects the redundant system-library RPATH. System library
# directories are already in the dynamic loader default search path.
patchelf --set-rpath '$ORIGIN/../lib' \
    "%{buildroot}%{_libdir}/zed/libexec/zed-editor"

ln -s "../%{_lib}/zed/bin/zed" "%{buildroot}%{_bindir}/zed"

install -Dpm 0755 \
    "%{buildroot}%{_libdir}/zed/share/applications/dev.zed.Zed.desktop" \
    "%{buildroot}%{_datadir}/applications/dev.zed.Zed.desktop"
desktop-file-validate "%{buildroot}%{_datadir}/applications/dev.zed.Zed.desktop"
install -Dpm 0644 \
    "%{buildroot}%{_libdir}/zed/share/icons/hicolor/512x512/apps/zed.png" \
    "%{buildroot}%{_datadir}/icons/hicolor/512x512/apps/zed.png"
install -Dpm 0644 \
    "%{buildroot}%{_libdir}/zed/share/icons/hicolor/1024x1024/apps/zed.png" \
    "%{buildroot}%{_datadir}/icons/hicolor/1024x1024/apps/zed.png"

rm -rf "%{buildroot}%{_libdir}/zed/share"

%files
%license LICENSE-GPL LICENSE-APACHE
%license %{_libdir}/zed/licenses.md
%{_bindir}/zed
%exclude %{_libdir}/zed/licenses.md
%{_libdir}/zed/
%{_datadir}/applications/dev.zed.Zed.desktop
%{_datadir}/icons/hicolor/512x512/apps/zed.png
%{_datadir}/icons/hicolor/1024x1024/apps/zed.png

%changelog
* Tue Dec 22 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-3
- Update Zed to 1.33.0.
- Build and package the upstream release for Fedora.

* Mon Dec 21 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-2
- Add Fedora packager identity and rebuild the package.

* Mon Dec 21 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-1
- Update Zed to 1.33.0.
- Build and package the upstream release for Fedora.

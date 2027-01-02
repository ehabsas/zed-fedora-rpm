%global debug_package %{nil}

# Keep bundled Zed libraries private; do not advertise them as system-wide providers.
%global __provides_exclude_from ^%{_libdir}/zed/lib/.*$

%global gpui_rtl_rev 72729192efec27c9f1072f5fba3c272dc38ee2fa
%global rust_toolchain 1.100.0
%global rustup_version 1.29.4

Name:           zed
Version:        1.33.0
Release:        32%{?dist}
Packager:       Ehab El-Gedawy <ehabsas@gmail.com>
Summary:        High-performance, multiplayer code editor
License:        GPL-3.0-or-later AND Apache-2.0
URL:            https://zed.dev/
Source0:        https://github.com/zed-industries/zed/archive/refs/tags/v%{version}.tar.gz

Source1:        zed-nautilus.py
Source2:        zed-caja.py
Source3:        zed-dolphin.desktop
Source4:        zed-nemo-selected.nemo_action
Source5:        zed-nemo-background.nemo_action
Source6:        gpui-%{gpui_rtl_rev}.tar.gz
Source7:        apply-gpui-patches.sh
Patch0:         zed-editor-rtl-cursor.patch
Patch1:         zed-editor-rtl-movement.patch
Patch2:         zed-editor-rtl-navigation.patch
Patch3:         markdown-preview-bidi-alignment.patch
Patch4:         zed-cli-restore-window.patch
Patch5:         zed-search-input-rtl.patch
Patch6:         zed-editor-rtl-selection.patch
Patch7:         gpui-rtl-cursor.patch
Patch8:         gpui-rtl-direction.patch
Patch9:         gpui-wgpu-rtl-glyph-order.patch
Patch10:         gpui-rtl-selection-background.patch
Patch11:         gpui-rtl-selection-highlight.patch
Patch12:         zed-kawkab-font-defaults.patch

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
BuildRequires:  patch
BuildRequires:  python3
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

Recommends:     kawkab-mono-fonts

%description
Zed is a high-performance, multiplayer code editor designed for speed and
collaboration. This package provides the native Linux editor and command-line
interface, integrated with Fedora's RPM and desktop environments.

%package -n zed-nautilus
Summary:        Open files and folders in Zed from Nautilus
Requires:       zed%{?_isa} = %{version}-%{release}
Requires:       nautilus-python

%description -n zed-nautilus
Adds an optional Open in Zed action to the Nautilus file manager.

%package -n zed-caja
Summary:        Open files and folders in Zed from Caja
Requires:       zed%{?_isa} = %{version}-%{release}
Requires:       python3-caja

%description -n zed-caja
Adds an optional Open in Zed action to the Caja file manager.

%package -n zed-nemo
Summary:        Open files and folders in Zed from Nemo
Requires:       zed%{?_isa} = %{version}-%{release}
Requires:       nemo-python

%description -n zed-nemo
Adds optional selected-file and current-folder actions to the Nemo file manager.

%package -n zed-dolphin
Summary:        Open files and folders in Zed from Dolphin
Requires:       zed%{?_isa} = %{version}-%{release}
Requires:       dolphin

%description -n zed-dolphin
Adds an optional Open in Zed service menu to the Dolphin file manager.

%prep
%autosetup -N -n zed-%{version}

# Apply Zed patches in dependency order. Zero fuzz keeps patch drift visible.
patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p0 < %{PATCH0}
patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p0 < %{PATCH1}
patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p0 < %{PATCH2}
patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p0 < %{PATCH3}
patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p0 < %{PATCH4}
patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p0 < %{PATCH5}
patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p0 < %{PATCH6}
patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p0 < %{PATCH12}

# Validate GPUI patches against the exact upstream Git revision without
# adding GPUI to Zed's Cargo workspace or rewriting Cargo.toml/Cargo.lock.
GPUI_VALIDATION_DIR="../gpui-validation"
rm -rf "${GPUI_VALIDATION_DIR}"
install -d "${GPUI_VALIDATION_DIR}"
tar -xzf %{SOURCE6} -C "${GPUI_VALIDATION_DIR}" --strip-components=1
(
    cd "${GPUI_VALIDATION_DIR}"
    patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p0 < %{PATCH7}
    patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p0 < %{PATCH8}
    patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p0 < %{PATCH9}
    patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p0 < %{PATCH10}
    patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p0 < %{PATCH11}
)
rm -rf "${GPUI_VALIDATION_DIR}"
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
# Leave CARGO_BUILD_JOBS unset so Cargo uses its native host parallelism.
export CC=/usr/bin/clang
export LLD=/usr/bin/ld.lld

case "$(uname -m)" in
    x86_64) RUSTUP_SHA256=dd881cd289f588cae10e098b675fe77e2dc66cba7246a2ef2381f33a0f363c13 ;;
    aarch64) RUSTUP_SHA256=62688ed6e38d7331725d3d7d6029811188350be85d74f07f6edf22929a8a9125 ;;
    *) echo "Unsupported architecture for rustup: $(uname -m)" >&2; exit 1 ;;
esac
curl --proto '=https' --tlsv1.2 --fail --location \
    "https://static.rust-lang.org/rustup/archive/%{rustup_version}/$(uname -m)-unknown-linux-gnu/rustup-init" \
    --output rustup-init
printf '%s  rustup-init\n' "${RUSTUP_SHA256}" | sha256sum --check -
chmod +x rustup-init
./rustup-init -y --no-modify-path --default-toolchain none
rm -f rustup-init

rustup toolchain install %{rust_toolchain} --profile minimal \
    --component rustfmt --component clippy --component rust-analyzer --component rust-src \
    --target wasm32-wasip2 --target wasm32-unknown-unknown

# Keep Zed's upstream Git dependency and lockfile intact. Cargo fetches GPUI
# at the revision pinned by Zed; apply our patches to that Git checkout only.
%{SOURCE7} "%{gpui_rtl_rev}" "%{_sourcedir}"

env -u RUSTFLAGS -u CARGO_ENCODED_RUSTFLAGS ./script/bundle-linux --skip-sentry

%check
# Keep the synthetic source revision stable across identical SRPM rebuilds.
test "$(git log -1 --format=%aI)" = "2000-01-01T00:00:00Z"
test "$(git log -1 --format=%cI)" = "2000-01-01T00:00:00Z"
BUNDLE="target/release/zed-linux-$(uname -m).tar.gz"
test -s "${BUNDLE}"
# Zed v1.33.0 gates automatic polling on the compile-time/runtime explanation.
# Require the package-manager message to be embedded in the final application.
tar -xOf "${BUNDLE}" zed.app/libexec/zed-editor | strings | \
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

install -Dpm 0644 LICENSE-GPL \
    "%{buildroot}%{_licensedir}/zed/LICENSE-GPL"
install -Dpm 0644 LICENSE-APACHE \
    "%{buildroot}%{_licensedir}/zed/LICENSE-APACHE"
install -Dpm 0644 \
    "%{buildroot}%{_libdir}/zed/licenses.md" \
    "%{buildroot}%{_licensedir}/zed/licenses.md"
rm -f "%{buildroot}%{_libdir}/zed/licenses.md"


# Optional file-manager integrations are split into separate subpackages.
install -Dpm 0644 %{SOURCE1} \
    "%{buildroot}%{_datadir}/nautilus-python/extensions/zed.py"
install -Dpm 0644 %{SOURCE2} \
    "%{buildroot}%{_datadir}/caja-python/extensions/zed.py"
install -Dpm 0644 %{SOURCE3} \
    "%{buildroot}%{_datadir}/kio/servicemenus/zed.desktop"
install -Dpm 0644 %{SOURCE4} \
    "%{buildroot}%{_datadir}/nemo/actions/zed-selected.nemo_action"
install -Dpm 0644 %{SOURCE5} \
    "%{buildroot}%{_datadir}/nemo/actions/zed-background.nemo_action"

rm -rf "%{buildroot}%{_libdir}/zed/share"

%files
%dir %{_licensedir}/zed
%license %{_licensedir}/zed/LICENSE-GPL
%license %{_licensedir}/zed/LICENSE-APACHE
%license %{_licensedir}/zed/licenses.md
%{_bindir}/zed
%{_libdir}/zed/
%{_datadir}/applications/dev.zed.Zed.desktop
%{_datadir}/icons/hicolor/512x512/apps/zed.png
%{_datadir}/icons/hicolor/1024x1024/apps/zed.png


%files -n zed-nautilus
%license %{_licensedir}/zed/LICENSE-GPL
%{_datadir}/nautilus-python/extensions/zed.py

%files -n zed-caja
%license %{_licensedir}/zed/LICENSE-GPL
%{_datadir}/caja-python/extensions/zed.py

%files -n zed-nemo
%license %{_licensedir}/zed/LICENSE-GPL
%{_datadir}/nemo/actions/zed-selected.nemo_action
%{_datadir}/nemo/actions/zed-background.nemo_action

%files -n zed-dolphin
%license %{_licensedir}/zed/LICENSE-GPL
%{_datadir}/kio/servicemenus/zed.desktop

%changelog
* Sat Jan 02 2027 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-32
- Rebuild all patches against pinned upstream revisions and reject fuzz.
- Fix startup delay caused by the blocking window restore wait.
- Preserve changelog history across packaging releases of the same version.
- Validate the pinned GPUI revision and Rust toolchain during SRPM preparation.
- Update license metadata to include Apache-2.0 components.

* Sun Dec 27 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-31
- Update Zed to 1.33.0.
- Build and package the upstream release for Fedora.
- Upstream v1.33.0 (2026-12-16):
  - This week's release adds experimental controls for when Zed can automatically download npm
  -   packages and run npm commands. It also includes macOS Quick Look in the Project Panel, a way
  -   to open terminal output in an editor tab, support for more Mermaid diagrams in Markdown
  -   preview, and faster editing in multibuffers.
  - Features
  - AI
  - Added the agent.terminal_output_limit_bytes setting to control how much output the agent's
  -   terminal tool returns. (#62956; thanks lepalepa)
  - Added the agents sidebar: import threads command to open the agent thread import dialog.
  -   (#67781; thanks seongheum-choi)
  - Improved safeguards for prompts imported via zed://agent. Zed now collapses consecutive blank
  -   lines and requires you to scroll to the end of long prompts before sending them. (#68235)
  - Improved performance while inline assists stream changes that replace existing lines. (#67832;
  -   thanks ptweezy)
  - Git
  - Improved redraw performance in the Git Panel for large, fully expanded flat lists. (#67822;
  -   thanks Yugveer06)
  - Improved redraw performance in the Uncommitted Changes view with many changed files. (#67791)
  - Languages
  - Added support for C4 and other previously unsupported Mermaid diagrams in Markdown preview.
  -   (#67920; thanks maruschin)
  - Added support for language servers choosing which completion is selected when suggestions
  -   appear. (#67801)
  - Improved performance in Python and other files after Jupyter kernels load. (#67825; thanks
  -   ptweezy)
  - Improved rendering and refresh performance for run indicators in files with many runnable items,
  -   such as large test files. (#67826, #67877; thanks ptweezy)
  - Improved run indicator performance in large Rust files. (#67882; thanks ptweezy)
  - Improved syntax highlighting speed when opening the first file of a language. (#67844)
  - Terminal
  - Added “Open Output in Editor” and “Open Selection in Editor” to the terminal context menu to
  -   open terminal output or selected text in a new editor tab. (#67744; thanks joeledwardson)
  - Improved terminal performance while a large selection is active. (#67896; thanks ptweezy)
  - macOS
  - Added Quick Look previews for local files in the Project Panel, available from the context menu
  -   or with cmd-y. (#67202; thanks nik-makarov)
  - Improved text layout speed. (#67600; thanks mingo023)
  - Windows
  - Improved sandboxed Zed Agent terminal commands to use Git Bash when Git for Windows 2.98 or
  -   later is installed. (#67922)
  - Other
  - Added experimental controls for automatic npm downloads and command execution. Configure npm
  -   rules in experimental.permissions.resources with resource set to npm. (#66991)
  - Improved editing performance in multibuffers with many excerpts from the same file. (#67776,
  -   #67876, #67908; thanks ptweezy)
  - Improved performance and memory use when joining lines, holding Backspace, or making other edits
  -   that move backward through a file. (#67907; thanks ptweezy)
  - Improved text rendering performance. (#67917)
  - Improved editor rendering performance. (#67796, #67805; thanks ptweezy)
  - Improved rendering performance in panes with many tabs. (#67804; thanks ptweezy)
  - Improved rendering performance while the buffer search bar is open. (#67810; thanks ptweezy)
  - Bug Fixes
  - Fixed a memory leak after accepting inline assists. (#67812; thanks ptweezy)
  - Fixed a memory leak from images in agent threads. (#67824; thanks ptweezy)
  - Fixed ChatGPT Subscription model discovery getting stuck after a startup network error. (#67666;
  -   thanks 0x12th)
  - Fixed high memory usage in project search when one file has many matches. A file with more than
  -   10,001 matches now shows only the first 10,001. (#67720; thanks VectorPointer)
  - Fixed inline Git blame marking unchanged lines as uncommitted in encodings such as Shift_JIS and
  -   Windows-1252, and on the first line of UTF-8 files committed with a byte order mark. (#66953;
  -   thanks dmytrodanilenkov)
  - Fixed pressing Enter between parentheses in C# stripping the new line's indentation and moving
  -   the cursor to the line with the closing parenthesis. (#67754)
  - Fixed removed projects and their language servers remaining in memory when the sidebar kept
  -   their workspace open. (#67775; thanks vitaliytv)
  - Fixed reversed right-to-left text on Windows, including when styling splits the text into
  -   multiple runs. (#67281; thanks zvikara)
  - Fixed Rust doc test run indicators running another item's test. (#67882; thanks ptweezy)
  - Fixed SSH remotes failing with “Client exited with exit_code 0” when the SSH server reports exit
  -   status 0 for failed commands, as Tailscale SSH can on macOS. (#67751; thanks MarvinJWendt)
  - Fixed the active input method conversion segment not being highlighted and the cursor not
  -   following it on Wayland. (#67417; thanks metintlhclk)
  - Fixed the diff hunk Stage/Restore toolbar covering the line being edited. (#67752)
  - Fixed the Git Panel and its project staying in memory after closing their window. (#67817;
  -   thanks ptweezy)
  - Fixed VS Code launch configurations being ignored when fields such as compounds contain trailing
  -   commas. (#66816; thanks IbrahimKhan12)
  - Fixed windows on macOS sometimes no longer updating after an external display woke from sleep or
  -   reconnected. (#67878)
  - Fixed a crash when Tailwind language server settings were set to a non-object value. (#68028;
  -   thanks yashwanth1208)
  - Fixed a crash when inserting and removing a quotation mark before consecutive escape sequences
  -   in JSON files. (#68294)
  - Fixed a memory leak from status notifications. (#67818; thanks ptweezy)
  - Fixed a memory leak when closing a window with the git: view commit picker open. (#67813; thanks
  -   ptweezy)
  - Fixed agent thread search matching hidden Markdown link destinations. (#67354; thanks lazerg)
  - Fixed extra indentation when pasting lines whose first line is blank. (#61894; thanks
  -   IbrahimKhan12)
  - Fixed Git Graph references remaining collapsed when the Refs column has room for more labels.
  -   (#66932; thanks manavkdubey)
  - Fixed Git Panel list shortcuts interfering with typing in the commit message model picker and
  -   embedded branch search. (#67695; thanks Yugveer06)
  - Fixed invalid window handle errors when closing windows on Windows. (#67847)
  - Fixed long number field values overflowing and hiding their trailing digits. (#60933; thanks
  -   saberoueslati)
  - Fixed Markdown preview tables, alert quotes, and code-block controls using colors from the
  -   editor theme instead of the selected preview theme. (#67779; thanks Yugveer06)
  - Fixed MCP tool calls not notifying the server when they time out. (#67919; thanks zaidrain06)
  - Fixed Mermaid diagram code not being selectable in Markdown preview and an invisible character
  -   being copied with selections that span a diagram. (#67816; thanks Tahinli)
  - Fixed multi-word snippet completion ranking so exact matches appear first. (#67774; thanks
  -   weirane)
  - Fixed project search not using selected text from the left side of a split Git diff. (#67732;
  -   thanks yumosx)
  - Fixed Pyrefly starting for Python files when ... is used in the language_servers setting.
  -   (#67748; thanks lingyaochu)
  - Fixed tab not returning focus to the editor from buffer search. (#67767; thanks IbrahimKhan12)
  - Fixed tab switcher: open in active pane filtering out results when the same file was open in a
  -   multibuffer and the cursor was on one of its excerpts. (#67464)
  - Fixed text from macOS dead keys and input methods being inserted at the previous cursor position
  -   after clicking elsewhere. (#67975; thanks smitbarmase for earlier work)
  - Fixed the editor: cut command leaving the final line behind when cutting the whole line.
  -   (#67248; thanks lucytang1)
  - Fixed the editor scrollbar staying visible in auto mode when a cursor was off-screen and cursor
  -   markers were turned off. (#67795)
  - Fixed the outline modal previewing items on hover. (#67784)
  - Fixed the toolbar code actions menu jumping to the top-left of the window when it didn't fit
  -   beside its button. (#67866, #67870; thanks Yugveer06)
  - Fixed Windows mouse wheel scroll settings not applying until Zed was restarted. (#67871; thanks
  -   Yugveer06)
  - Fixed Zed.exe <path> on Windows saving cli_default_open_behavior without asking. (#67827; thanks
  -   Karthik-beta)
  - Breaking Changes and Notices
  - Added loading limits for images referenced by file path or URL: 128 MiB for local files and 32
  -   MiB for remote images. Remote downloads time out after 60 seconds. (#68008, #68029)
  - Removed the retired GPT-4, GPT-5, GPT-5 Mini, GPT-5 Nano, and o3 models from the OpenAI
  -   provider's built-in model list. (#68107)

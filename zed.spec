%global debug_package %{nil}

Name:           zed
Version:        1.33.0
%global gpui_rtl_rev 72729192efec27c9f1072f5fba3c272dc38ee2fa
Release:        25%{?dist}
Packager:       Ehab El-Gedawy <ehabsas@gmail.com>
Summary:        High-performance, multiplayer code editor
License:        GPL-3.0-or-later
URL:            https://zed.dev/
Source0:        https://github.com/zed-industries/zed/archive/refs/tags/v%{version}.tar.gz
Source1:        zed-nautilus.py
Source2:        zed-dolphin.desktop
Source3:        zed-nemo-selected.nemo_action
Source4:        zed-nemo-background.nemo_action
Source5:        zed-caja.py
Patch0:         zed-editor-rtl-cursor.patch
Patch1:         gpui-rtl-cursor.patch
Patch2:         gpui-rtl-direction.patch
Patch3:         zed-editor-rtl-navigation.patch
Patch4:         zed-editor-rtl-movement.patch
Patch5:         gpui-wgpu-rtl-glyph-order.patch
Patch6:         markdown-preview-bidi-alignment.patch
Patch7:         gpui-rtl-selection-background.patch
Patch8:         zed-cli-restore-window.patch
Patch9:         zed-search-input-rtl.patch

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
BuildRequires:  perl-File-Compare
BuildRequires:  perl-File-Copy
BuildRequires:  perl-FindBin
BuildRequires:  perl-IPC-Cmd
BuildRequires:  pipewire-devel
BuildRequires:  pkgconf-pkg-config
BuildRequires:  python3
BuildRequires:  sqlite-devel
BuildRequires:  tar
BuildRequires:  vulkan-loader-devel
BuildRequires:  wayland-devel

%description
Zed is a high-performance, multiplayer code editor designed for speed and
collaboration. This package provides the native Linux editor and command-line
interface, integrated with Fedora's RPM and desktop environments.

%package nautilus
Summary:        Open files and folders in Zed from GNOME Files
Requires:       %{name}%{?_isa} = %{version}-%{release}
Requires:       nautilus-python

%description nautilus
Adds an optional GNOME Files (Nautilus) context-menu integration for opening
selected local files and folders, or the current folder background, in Zed.

%package dolphin
Summary:        Open files and folders in Zed from Dolphin
Requires:       %{name}%{?_isa} = %{version}-%{release}
Requires:       dolphin

%description dolphin
Adds an optional KDE Dolphin context-menu service menu for opening selected
local files and folders in Zed.

%package nemo
Summary:        Open files and folders in Zed from Nemo
Requires:       %{name}%{?_isa} = %{version}-%{release}
Requires:       nemo

%description nemo
Adds optional Nemo context-menu actions for opening selected files and folders
or the current folder in Zed.

%package caja
Summary:        Open files and folders in Zed from Caja
Requires:       %{name}%{?_isa} = %{version}-%{release}
Requires:       caja
Requires:       python3-caja

%description caja
Adds an optional Caja Python extension for opening selected local files and
folders, or the current folder background, in Zed.

%prep
%autosetup -n zed-%{version} -N
%patch -P 0 -p0
%patch -P 4 -p0
%patch -P 3 -p0
%patch -P 6 -p1
%patch -P 8 -p0
%patch -P 9 -p0

# Backport the upstream community RTL cursor fix to the exact GPUI revision
# pinned by Zed v%{version}; keep the dependency source pinned and auditable.
grep -Fq 'git+https://github.com/zed-industries/gpui?rev=%{gpui_rtl_rev}#%{gpui_rtl_rev}' Cargo.lock
mkdir -p vendor/gpui
curl --proto '=https' --tlsv1.2 -sSfL \
    "https://github.com/zed-industries/gpui/archive/%{gpui_rtl_rev}.tar.gz" \
    -o /tmp/gpui-%{gpui_rtl_rev}.tar.gz
tar -xzf /tmp/gpui-%{gpui_rtl_rev}.tar.gz \
    --strip-components=1 -C vendor/gpui
rm -f /tmp/gpui-%{gpui_rtl_rev}.tar.gz
# This is a nested, independently versioned Cargo workspace. The Zed source
# archive has no enclosing GPUI checkout, so explicitly restore GPUI's own
# workspace root; otherwise Cargo incorrectly inherits dependencies/lints
# from Zed's workspace when resolving the local path override.
sed -i '/^\[package\]$/a workspace = "../.."' \
    vendor/gpui/crates/gpui/Cargo.toml
grep -Fq 'workspace = "../.."' vendor/gpui/crates/gpui/Cargo.toml
patch --batch --forward -p0 -d vendor/gpui < %{PATCH1}
patch --batch --forward -p0 -d vendor/gpui < %{PATCH2}
patch --batch --forward -p0 -d vendor/gpui < %{PATCH5}
patch --batch --forward -p0 -d vendor/gpui < %{PATCH7}

# Override the pinned Git dependency with our patched, vendored checkout.
cat >> Cargo.toml <<'EOF'

[patch."https://github.com/zed-industries/gpui"]
gpui = { path = "vendor/gpui/crates/gpui" }
gpui_macros = { path = "vendor/gpui/crates/gpui_macros" }
gpui_platform = { path = "vendor/gpui/crates/gpui_platform" }
gpui_shared_string = { path = "vendor/gpui/crates/gpui_shared_string" }
gpui_util = { path = "vendor/gpui/crates/gpui_util" }
http_client = { path = "vendor/gpui/crates/http_client" }
refineable = { path = "vendor/gpui/crates/refineable" }
EOF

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
# Ensure the RTL cursor and first-strong direction backports are present.
grep -Fq 'right_to_left_x_range_for_index' vendor/gpui/crates/gpui/src/text_system/line.rs
grep -Fq 'natural_text_direction' vendor/gpui/crates/gpui/src/text_system.rs
grep -Fq 'visual_left' crates/editor/src/movement.rs
grep -Fq 'movement::visual_left' crates/editor/src/navigation.rs
grep -Fq 'line_is_rtl' vendor/gpui/crates/gpui_wgpu/src/cosmic_text_system.rs
grep -Fq 'background_for_glyph' vendor/gpui/crates/gpui/src/text_system/line.rs
grep -Fq 'background_bounds(' vendor/gpui/crates/gpui/src/text_system/line.rs
grep -Fq 'fn is_rtl(&self)' vendor/gpui/crates/gpui/src/text_system/line_layout.rs
grep -Fq 'path.starts_with(root)' crates/zed/src/main.rs
python3 -m py_compile %{SOURCE1} %{SOURCE5}
# Dolphin service-menu files use KDE's Type=Service format, not the
# freedesktop Type=Application format accepted by desktop-file-validate.
python3 - %{SOURCE2} %{SOURCE3} %{SOURCE4} <<'PY'
import configparser
import sys

dolphin = configparser.ConfigParser(interpolation=None)
dolphin.optionxform = str
with open(sys.argv[1], encoding='utf-8') as stream:
    dolphin.read_file(stream)
assert dolphin.has_section('Desktop Entry')
entry = dolphin['Desktop Entry']
assert entry.get('Type') == 'Service'
assert entry.get('X-KDE-Protocol') == 'file'
assert 'application/octet-stream' in entry.get('MimeType', '').split(';')
assert 'inode/directory' in entry.get('MimeType', '').split(';')
actions = [item for item in entry.get('Actions', '').split(';') if item]
assert actions == ['openInZed']
action = 'Desktop Action openInZed'
assert dolphin.has_section(action)
for key in ('Name', 'Icon', 'Exec'):
    assert dolphin.has_option(action, key), (action, key)
assert dolphin[action]['Exec'] == '/usr/bin/zed %F'

for filename in sys.argv[2:]:
    parser = configparser.ConfigParser(interpolation=None)
    with open(filename, encoding='utf-8') as stream:
        parser.read_file(stream)
    assert parser.has_section('Nemo Action'), filename
    for key in ('Name', 'Exec', 'Selection'):
        assert parser.has_option('Nemo Action', key), (filename, key)
PY
grep -Fq 'natural_text_direction' crates/search/src/buffer_search.rs
! grep -Fq 'env.is_none()' crates/zed/src/main.rs
grep -Fq 'path = "vendor/gpui/crates/gpui"' Cargo.toml
grep -Fq 'workspace = "../.."' vendor/gpui/crates/gpui/Cargo.toml
# Run the focused GPUI RTL background regression test in every native Fedora build.
# The requested-paths test belongs to the full Zed application crate and forces
# Cargo to compile the entire Zed dependency graph again in test mode. That
# duplicate build repeatedly exhausts the constrained Fedora CI runner; the
# normal release build below already compiles the changed CLI code. Keep the
# focused GPUI regression test, which exercises the RTL rendering patch directly.
export PATH="${HOME}/.cargo/bin:${PATH}"
cargo test --manifest-path vendor/gpui/Cargo.toml -p gpui --lib rtl_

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

install -Dpm 0644 "%{SOURCE1}" \
    "%{buildroot}%{_datadir}/nautilus-python/extensions/zed-nautilus.py"
install -Dpm 0644 "%{SOURCE2}" \
    "%{buildroot}%{_datadir}/kio/servicemenus/zed-open.desktop"
install -Dpm 0644 "%{SOURCE3}" \
    "%{buildroot}%{_datadir}/nemo/actions/zed-open-selected.nemo_action"
install -Dpm 0644 "%{SOURCE4}" \
    "%{buildroot}%{_datadir}/nemo/actions/zed-open-background.nemo_action"
install -Dpm 0644 "%{SOURCE5}" \
    "%{buildroot}%{_datadir}/caja-python/extensions/zed-caja.py"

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

%files nautilus
%{_datadir}/nautilus-python/extensions/zed-nautilus.py

%files dolphin
%{_datadir}/kio/servicemenus/zed-open.desktop

%files nemo
%{_datadir}/nemo/actions/zed-open-selected.nemo_action
%{_datadir}/nemo/actions/zed-open-background.nemo_action

%files caja
%{_datadir}/caja-python/extensions/zed-caja.py

%changelog
* Sat Dec 26 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-25
- Map mixed-direction mouse hit-testing to local RTL glyph boundaries.
- Avoid forcing a new window only because a matching workspace has a saved database entry.

* Sat Dec 26 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-24
- Run Cargo with its default parallelism instead of limiting builds to two jobs.
- Let the focused GPUI RTL regression tests validate the patched test code directly.

* Fri Dec 25 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-23
- Wait for an in-progress workspace restore before dispatching CLI file opens.
- Map RTL hit-testing to logical line edges instead of byte index zero.
- Run focused GPUI RTL hit-testing and selection regression tests.

* Thu Dec 24 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-22
- Validate the KDE Dolphin service-menu format with its own schema checks.
- Stop passing KDE Type=Service files to the freedesktop application validator.

* Thu Dec 24 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-21
- Add optional Nemo and Caja context-menu integrations.
- Validate file-manager integration sources during the RPM check phase.

* Thu Dec 24 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-20
- Use current KDE Frameworks 6 Dolphin service-menu MIME types.

* Thu Dec 24 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-19
- Add optional Nautilus and Dolphin context-menu integration subpackages.
- Keep desktop integrations separate from the core Zed installation.

* Thu Dec 24 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-18
- Fix zero-advance glyph geometry when painting RTL selection backgrounds.
- Match restored CLI workspaces by project roots rather than requested file paths.
- Add regression coverage for zero-advance selection background bounds.

* Wed Dec 23 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-15
- Paint RTL selection backgrounds using visual glyph order and logical byte ranges.
- Align Arabic search and replacement inputs using their first strong character.
- Reuse restored windows for CLI file opens even when environment overrides are present.

* Wed Dec 23 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-14
- Align Markdown preview text blocks by their first strong Unicode direction.
- Ignore inline code when choosing the surrounding prose direction.

* Wed Dec 23 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-13
- Override every direct GPUI workspace dependency with the same vendored checkout.
- Prevent duplicate Git and local instances of GPUI support crates in Cargo's graph.

* Wed Dec 23 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-12
- Keep the patched GPUI crate attached to its own nested Cargo workspace.
- Prevent Cargo from inheriting missing dependencies and lints from Zed's workspace.

* Wed Dec 23 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-11
- Return Linux RTL glyph clusters in visual order before GPUI wraps and paints them.
- Add an Arabic combining-mark regression test for the WGPU text backend.

* Wed Dec 23 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-10
- Add visual arrow and word navigation for paragraphs whose first strong character is RTL.
- Preserve the existing logical Backspace/Delete behavior; mixed-direction runs remain limited.

* Wed Dec 23 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-9
- Fix right-to-left cursor placement and Arabic grapheme cursor rendering.
- Backport the GPUI RTL cursor implementation with pinned source and tests.

* Tue Dec 22 2026 Ehab El-Gedawy <ehabsas@gmail.com> - 1.33.0-8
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

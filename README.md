# Zed for Fedora

Native Fedora RPM packaging for [Zed](https://zed.dev), built from upstream source with Fedora-native RPM tooling.

- **Upstream:** Zed `1.33.0` (current SPEC version)
- **Fedora:** 44 and 45
- **Architectures:** `x86_64` and `aarch64`
- **COPR:** [ehabsas/zed](https://copr.fedorainfracloud.org/coprs/ehabsas/zed/)
- **Packaging repository:** [ehabsas/zed-fedora-rpm](https://github.com/ehabsas/zed-fedora-rpm)

## Install

```bash
sudo dnf copr enable ehabsas/zed
sudo dnf install zed
```

The main `zed` package is sufficient to run the editor. File-manager integrations are optional subpackages; install only the integration for the file manager you use (see [Package layout and dependencies](#package-layout-and-dependencies)).

## What's included

### Zed and Fedora integration

- Builds the official upstream source release into a native RPM; it does not repackage an upstream prebuilt Linux binary.
- Ships the Zed editor, its CLI (`zed`), desktop entry, application icons, and license files.
- Recommends the separately packaged `kawkab-mono-fonts` RPM as a weak dependency; DNF installs it automatically when available and weak dependencies are enabled, but Zed remains installable without it. The release pipeline publishes the font before the first Zed COPR build and records that success so later Zed releases do not resubmit the same font SRPM.
- Uses Kawkab Mono by default for editor buffers, the complete UI, and the integrated terminal. Agent and Markdown surfaces inherit the UI/editor defaults. Explicit user settings continue to override these defaults.
- Keeps Zed's bundled private libraries under `%{_libdir}/zed/lib`; they are not advertised as system-wide RPM capabilities.
- Lets RPM generate runtime ELF `Requires` for external shared libraries. The private-library `Provides` filter does **not** disable runtime `Requires` generation.
- Removes the redundant system-library RPATH from `zed-editor`; system library directories are already in the dynamic loader's default search path.
- Disables upstream self-update polling. Updates are delivered through Fedora RPM/DNF.
- Preserves normal session restoration when `zed` is launched without arguments. When an explicit project or file path is supplied, the CLI opens that target without also restoring unrelated windows from the previous session.
- Uses Cargo's native parallelism (no forced `CARGO_BUILD_JOBS` limit).

### Arabic RTL patches and test status

The package carries a set of Zed and GPUI patches for Arabic/right-to-left editing, including cursor placement, movement/navigation, selection, search input, Markdown preview bidi alignment, and WGPU glyph ordering/selection rendering.

**Current test result:** the Arabic-language/RTL fixes have been tested on the maintainer's Fedora machine and are working as expected. The corresponding COPR build has also completed successfully. This confirms the packaging/build path and the tested Arabic behavior; it does not mean every remaining desktop issue is resolved.

GPUI remains Zed's pinned Cargo Git dependency. The build applies the GPUI patches to the exact GPUI checkout Cargo fetched, without rewriting Zed's Cargo workspace or lockfile. A separate pinned GPUI source archive is used to validate patch applicability during source preparation.

### Optional file-manager integrations

The integrations are split into independent RPM subpackages:

- `zed-nautilus`: Open in Zed from Nautilus.
- `zed-caja`: Open in Zed from Caja.
- `zed-nemo`: selected-file and current-folder actions in Nemo.
- `zed-dolphin`: Open in Zed service menu for Dolphin.

## Package layout and dependencies

The dependency graph below describes the **RPM package-level dependencies** declared by this SPEC. Fedora may install additional transitive dependencies of the named integration packages.

```text
zed-nautilus --\
zed-caja -------+--> zed - - -> kawkab-mono-fonts (recommended)
zed-nemo -------+
zed-dolphin ----/
```

| RPM package | Depends on | Purpose |
|---|---|---|
| `zed` | Recommends `kawkab-mono-fonts` as a weak dependency; also has automatically generated runtime dependencies for its ELF binaries/shared objects and required system capabilities | Main editor and CLI; Kawkab Mono is the preferred default font when installed. Zed can still be installed without it. |
| `kawkab-mono-fonts` | `fonts-filesystem` | Independent noarch package containing all Kawkab Mono font weights and the OFL license. |
| `zed-nautilus` | Exact matching `zed%{?_isa} = %{version}-%{release}`; `nautilus-python` | Nautilus extension. |
| `zed-caja` | Exact matching `zed%{?_isa} = %{version}-%{release}`; `python3-caja` | Caja extension. |
| `zed-nemo` | Exact matching `zed%{?_isa} = %{version}-%{release}`; `nemo-python` | Nemo actions. |
| `zed-dolphin` | Exact matching `zed%{?_isa} = %{version}-%{release}`; `dolphin` | Dolphin service menu. |

**Dependency direction:** each integration package depends on the matching build of `zed`, not the other way around. Installing `zed` alone does not require Nautilus, Caja, Nemo, or Dolphin. Kawkab Mono is recommended rather than required: DNF normally installs the font when available, unless weak dependencies are disabled (for example, with `--setopt=install_weak_deps=False`). Installing an integration also asks DNF to install its corresponding file-manager Python/plugin package; that package in turn brings in its own Fedora dependencies.

### Runtime shared-library dependencies

The main package's ELF dependencies are generated by RPM from the binaries and shared objects in the built package. They are therefore tied to the actual Fedora build and architecture, rather than maintained as a manually hard-coded list in the SPEC. They include the system interfaces Zed uses (for example audio, GLib/GIO, X11/XCB, Wayland, and related runtime libraries).

Zed also bundles some libraries privately in `%{_libdir}/zed/lib`. Those bundled copies must not become global RPM `Provides`: doing so can make DNF believe that installing Zed satisfies a system-wide library requirement even though the provider is a private copy inside Zed's directory. The SPEC excludes only that private directory from automatic `Provides` generation and deliberately leaves automatic `Requires` generation enabled.

To inspect the exact dependencies of a built RPM on your Fedora system:

```bash
rpm -qp --requires ./zed-*.rpm | sort
rpm -qp --provides ./zed-*.rpm | sort
```

### Build dependencies (not installed as Zed runtime dependencies)

The SPEC's `BuildRequires` are build-environment packages. They are not a list of packages that users need to install to run Zed.

| Build purpose | Build requirements |
|---|---|
| Native toolchain | `clang`, `gcc`, `gcc-c++`, `llvm`, `lld`, `binutils`, `make`, `cmake`, `musl-gcc` |
| Graphics, desktop, audio and system development headers | `alsa-lib-devel`, `fontconfig-devel`, `glib2-devel`, `libva-devel`, `libxcb-devel`, `libxkbcommon-x11-devel`, `libzstd-devel`, `pipewire-devel`, `sqlite-devel`, `vulkan-loader-devel`, `wayland-devel`, `openssl-devel` |
| Packaging and source preparation | `rpm-build` (builder environment), `git`, `curl`, `jq`, `tar`, `gzip`, `patch`, `patchelf`, `python3`, `gettext`, `desktop-file-utils`, `pkgconf-pkg-config` |
| Perl modules used by the build | `perl-File-Compare`, `perl-File-Copy`, `perl-FindBin`, `perl-IPC-Cmd` |

The build installs the required Rust toolchain and WebAssembly targets through rustup during the build; these are not Fedora RPM runtime dependencies.

## Packaging fixes and known issues

### Fixed in the current packaging

- **Bundled-library provider pollution:** earlier RPMs exposed bundled libraries from `%{_libdir}/zed/lib` as global RPM `Provides`, including bundled X11/XCB, Xau, libstdc++, systemd, and xkbcommon libraries. This could cause incorrect dependency/provider resolution. The current SPEC filters that private directory from `Provides` while retaining automatic external runtime `Requires`.
- **Redundant RPATH:** the packaged editor's redundant system-library RPATH is removed during `%install`, avoiding Fedora RPM QA complaints.
- **Unwanted self-updates:** upstream automatic update polling is disabled so DNF remains the package update mechanism.
- **Package splitting:** file-manager integrations are separate optional subpackages, so users of one file manager do not need the others.
- **CLI window restoration:** launching `zed` without arguments restores the previous session normally; launching `zed /path/to/project` or `zed /path/to/file` opens the requested target without bringing unrelated previous-session windows along. Opening multiple Zed windows has been tested and is working.
- **Startup delay from blocking restore:** the CLI restore patch no longer waits for every restored window before opening the requested startup target. Explicit paths open directly, while normal session restoration keeps upstream's bounded restore wait, avoiding a startup delay when restoration is slow.
- **Patch drift:** all patches were regenerated against the pinned Zed and GPUI revisions, and source preparation now applies them with `--fuzz=0` so future upstream drift fails early instead of being silently accepted.

### Known limitations and remaining bugs

- The Arabic RTL changes have passed the maintainer's practical test on their Fedora machine. However, this is not a claim that every Fedora/Wayland desktop combination or every mixed-direction text scenario has been exhaustively tested. Broader GUI testing is still useful, especially for mixed Arabic/English paragraphs, cursor behavior, selection, and line wrapping.
- The regular CI workflow validates workflow syntax, Python regression tests, shell syntax, SPEC parsing, license layout, and SRPM source preparation. It intentionally does **not** compile the full Zed binary on every push. Full Fedora/architecture builds are performed by the COPR release pipeline or the manually triggered RTL RC workflow.
- RPMs published for the experimental RTL RC are unsigned; their SHA256 digests are checked. The stable COPR flow is separate.

## Release and build automation

### Stable release

The scheduled release workflow checks upstream once per day; it can also be started manually with an optional version and a `force` input. It also builds the independent Kawkab Mono noarch SRPM from its versioned upstream archive and includes it in the same GitHub Release.

1. Resolve and validate a published stable upstream Zed release.
2. Compare it with the latest published packaging release. Already-published versions are skipped unless `force` is explicitly enabled; older versions are not packaged as downgrades.
3. Generate the upstream-derived RPM changelog and updated SPEC.
4. Build one architecture-independent SRPM.
5. Commit the generated SPEC update to `main`.
6. Publish the SRPM and packaging/source metadata as a GitHub Release, pointing new release tags at that SPEC commit.
7. Submit that same SRPM to COPR for Fedora 44/45 on `x86_64` and `aarch64`.
8. Monitor all four COPR chroots until each reaches a terminal state. The release is marked successful only after all four builds pass.

GitHub Releases for stable versions contain source/build artifacts and metadata (the SPEC, SRPM, upstream source checksum/commit information, changelog, BUILDINFO, and SHA256SUMS), **not binary RPMs**. Installable stable binary RPMs are published by COPR. Changelog generation keeps earlier packaging releases of the same upstream version while still refusing to duplicate an exact NVR.

If a COPR submission or chroot fails, inspect the per-chroot result and log links in the workflow output first. If the failure happened before a COPR build was created (there is no `*-copr-build-submitted` marker in the release body), you can retry **Actions → Submit Zed SRPM to COPR** with the same version and the RPM Release number from the SRPM filename. Do not assume a failed submission means no COPR build was created: once a submission marker exists, the workflow deliberately refuses to resubmit the same SRPM. In that case reconcile the existing COPR build, or publish a new SRPM/release with an incremented RPM Release number.

### Experimental Arabic RTL release candidate

The `Build and publish Zed Arabic RTL RC` workflow is manually triggered from `main`. It builds and validates one SRPM, rebuilds the binary RPMs natively for Fedora 44/45 on both architectures, verifies all five expected package names, and publishes the RPMs, SPEC, patches, build information, and checksums as a GitHub pre-release. It does not publish to COPR or change the stable release.

## Repository configuration

- Configure the `COPR_CONFIG` GitHub Actions secret with the complete `copr-cli` configuration.
- Enable these COPR chroots: `fedora-44-x86_64`, `fedora-45-x86_64`, `fedora-44-aarch64`, and `fedora-45-aarch64`.
- The source build requires network access in the COPR buildroot; the COPR submission enables it explicitly.
- RPM signing is not configured for the experimental RTL RC.

## License

Packaging files are MIT licensed. Zed remains subject to its upstream license.

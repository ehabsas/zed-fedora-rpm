# Zed for Fedora

Native Fedora RPM packaging for [Zed](https://zed.dev), built from upstream source.

## Install
```bash
sudo dnf copr enable ehabsas/zed
sudo dnf install zed
```
COPR: https://copr.fedorainfracloud.org/coprs/ehabsas/zed/

## Release pipeline

GitHub Actions resolves upstream stable Zed releases, generates the RPM changelog from GitHub release history, downloads the upstream source archive, and creates **one architecture-independent SRPM**.

The GitHub Release contains the single SRPM, exact SPEC, upstream-derived changelog, build metadata, and SHA256SUMS. After publishing it, GitHub Actions submits the same SRPM to COPR for Fedora 44/45 on x86_64 and aarch64.

After submission, GitHub Actions monitors all four COPR chroots (Fedora 44/45 on x86_64/aarch64) until each reaches a terminal state. The workflow succeeds only when all four builds succeed; a failed, canceled, missing, or timed-out chroot fails the workflow. The GitHub Release is marked with a success marker only after all four builds pass, preventing duplicate submissions on later runs.

If submission or a chroot build fails, inspect the per-chroot result/log links in the workflow output, then retry **Actions → Submit Zed SRPM to COPR** with the existing version and the RPM Release number from the SRPM filename (for example, `1` or `3`); the existing GitHub Release is reused.

## Packaging behavior

- Zed is built from upstream source by COPR.
- GPUI remains Zed's pinned Cargo Git dependency; the packaging build applies the RTL patches to Cargo's fetched GPUI checkout without rewriting Zed's Cargo workspace or lockfile.
- Upstream self-updating is disabled; updates are delivered through DNF.
- Configure the COPR_CONFIG repository secret with the complete copr-cli configuration.
- Enable chroots: fedora-44-x86_64, fedora-45-x86_64, fedora-44-aarch64, fedora-45-aarch64.
- Zed's source build requires network access in the COPR buildroot; the submission explicitly enables it.
- RPM signing is not configured.

Packaging files are MIT licensed; Zed remains subject to its upstream license.

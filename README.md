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

**GitHub Actions stops as soon as COPR accepts the submission.** It does not monitor chroots, verify build results, or download binary RPMs. COPR owns all four binary builds and their publication.

If COPR submission fails, retry **Actions → Submit Zed SRPM to COPR** with the existing version and the RPM Release number from the SRPM filename (for example, `1` or `3`); the existing GitHub Release is reused.

## Packaging behavior

- Zed is built from upstream source by COPR.
- Upstream self-updating is disabled; updates are delivered through DNF.
- Configure the COPR_CONFIG repository secret with the complete copr-cli configuration.
- Enable chroots: fedora-44-x86_64, fedora-45-x86_64, fedora-44-aarch64, fedora-45-aarch64.
- Zed's source build requires network access in the COPR buildroot; the submission explicitly enables it.
- RPM signing is not configured.

Packaging files are MIT licensed; Zed remains subject to its upstream license.

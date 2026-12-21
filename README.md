# Zed for Fedora

Native Fedora RPM packaging for [Zed](https://zed.dev), built from source.

This repository maintains the RPM spec and automated COPR build integration for Fedora 44 and Fedora 45 on x86_64 and aarch64.

## Install from COPR

The `ehabsas/zed` COPR repository provides native Fedora RPM packages for supported Fedora releases and architectures.

1. Enable the COPR repository:

   ```bash
   sudo dnf copr enable ehabsas/zed
   ```

2. Install Zed:

   ```bash
   sudo dnf install zed
   ```

To update Zed when a newer package is published, use:

```bash
sudo dnf upgrade --refresh zed
```

To remove Zed:

```bash
sudo dnf remove zed
```

For more information about the COPR project, visit [ehabsas/zed on Fedora COPR](https://copr.fedorainfracloud.org/coprs/ehabsas/zed/).

## Packaging goals

- Build Zed from the upstream source release.
- Install the editor and CLI in system locations managed by RPM.
- Disable the upstream self-update mechanism; updates are delivered through DNF.
- Use RPM-native changelog generation with rpmautospec.
- Publish successful builds to the `ehabsas/zed` COPR project.

## Build and verification workflows

## Single release pipeline

Run **Zed Fedora release pipeline** once from the GitHub Actions tab. It runs every stage sequentially without requiring additional manual workflow runs:

1. Submit the current packaging commit to COPR for Fedora 44/45 on x86_64/aarch64.
2. Poll the COPR build until all four chroots reach terminal states; fail immediately if any chroot fails.
3. Download and verify the published RPM artifact from each chroot.
4. Generate the source RPM and release metadata from the exact packaging commit.
5. Create or update the versioned GitHub Release with `zed.spec`, the upstream source archive, SRPM, `CHANGELOG`, `BUILDINFO`, and `SHA256SUMS`.

The upstream release checker also dispatches this same pipeline automatically when it opens a draft update PR for a newer stable Zed release. Binary RPMs remain hosted by COPR; GitHub Releases contain source and provenance assets only.

A release is considered complete only after all four chroots succeed and all source assets are published.

After successful verification, the workflow creates or updates a GitHub Release tagged `vVERSION` and uploads source-oriented release assets only (not binary RPMs):

- `zed.spec` — Fedora packaging recipe.
- `zed-VERSION.src.rpm` — source RPM generated from the exact packaging commit.
- `vVERSION.tar.gz` — matching upstream source archive.
- `CHANGELOG` — changelog embedded in the source RPM.
- `BUILDINFO` — COPR build ID, source commit, and verified chroots.
- `SHA256SUMS` — SHA-256 checksums for the release files.

The binary RPMs remain hosted by COPR. GitHub Release publication runs only after all four chroots pass and their published RPMs have been downloaded and checked.

## License

Packaging files in this repository are provided under the MIT License. Zed itself remains subject to its upstream license.

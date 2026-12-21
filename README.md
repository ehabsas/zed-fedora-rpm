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
- Include upstream stable release notes since the last successfully published package in the RPM changelog.
- Add a Fedora packaging/build entry under Ehab El-Gedawy's name for every upstream update.
- Publish successful builds to the `ehabsas/zed` COPR project.

## Single release pipeline

Run **Zed Fedora release pipeline** once from the GitHub Actions tab. It runs every stage sequentially without requiring additional manual workflow runs:

1. Submit the current packaging commit to COPR for Fedora 44/45 on x86_64/aarch64.
2. Poll the COPR build until all four chroots reach terminal states; fail immediately if any chroot fails.
3. Download and verify the published RPM artifact from each chroot.
4. Generate the source RPM and release metadata from the exact packaging commit.
5. Create or update the versioned GitHub Release with `zed.spec`, the upstream source archive, SRPM, the complete RPM `CHANGELOG`, `BUILDINFO`, and `SHA256SUMS`.

The upstream release checker also dispatches this same pipeline automatically when it opens a draft update PR for a newer stable Zed release. Binary RPMs remain hosted by COPR; GitHub Releases contain source and provenance assets only.

The RPM changelog is generated in `zed.spec` by the upstream checker. Its baseline is the latest versioned GitHub Release in this packaging repository (published only after a successful four-chroot build); the first run falls back to the current spec version. It includes every intervening upstream stable release note and a top Fedora packaging/build entry. A release is considered complete only after all four chroots succeed and all source assets are published.

## License

Packaging files in this repository are provided under the MIT License. Zed itself remains subject to its upstream license.

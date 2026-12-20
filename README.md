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

The COPR submission and verification stages are separate GitHub Actions workflows:

- **COPR build** submits the current commit to COPR and reports the COPR Build ID. Its `verify` input is enabled by default, which dispatches the separate verification workflow automatically.
- **COPR verify** accepts an existing COPR Build ID, polls all four Fedora 44/45 x86_64/aarch64 chroots until they finish, and checks that non-empty Zed RPMs can be downloaded for each chroot.
- Disable the `verify` input to submit a build without starting verification. Verification can then be started independently from the Actions tab using the returned COPR Build ID.

A release is considered available only after all four chroots succeed and the RPM artifacts are verified.

## License

Packaging files in this repository are provided under the MIT License. Zed itself remains subject to its upstream license.

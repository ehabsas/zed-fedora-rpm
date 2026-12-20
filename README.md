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

## Build status

The packaging and build workflow are under active development. A release is considered available only after the COPR builds complete successfully for the target Fedora chroots.

## License

Packaging files in this repository are provided under the MIT License. Zed itself remains subject to its upstream license.

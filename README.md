# Zed for Fedora

Native Fedora RPM packaging for [Zed](https://zed.dev), built from source.

This repository maintains the RPM spec and automated COPR build integration for Fedora 44 and Fedora 45 on x86_64 and aarch64.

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

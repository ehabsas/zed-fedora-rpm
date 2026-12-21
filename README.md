# Zed for Fedora

Native Fedora RPM packaging for [Zed](https://zed.dev), built from upstream source.

This repository builds Fedora 44 and Fedora 45 packages for x86_64 and aarch64, and publishes binary RPMs to the `ehabsas/zed` COPR project.

## Install from COPR

```bash
sudo dnf copr enable ehabsas/zed
sudo dnf install zed
```

Project: https://copr.fedorainfracloud.org/coprs/ehabsas/zed/

## Fully automated release pipeline

Run **Fully automated Zed RPM release** once from GitHub Actions, or let its six-hour schedule detect upstream stable releases.

1. Resolve the latest stable release from the official `zed-industries/zed` GitHub Releases API. A version with an existing packaging GitHub Release is skipped; use the explicit **force** option only when a rebuild is intended.
2. Generate the RPM `%changelog` from actual upstream GitHub release notes since the last packaging release. The Fedora packaging entry is added separately, and previous SPEC changelog entries are preserved.
3. Build Zed from source in Fedora 44 and 45 environments on native x86_64 and aarch64 GitHub runners. Fedora 44 builds also produce architecture-specific SRPMs for COPR.
4. Validate all four binary RPMs, both SRPMs, SPEC, changelog, and upstream source archive. Generate and verify global SHA256 checksums.
5. Publish the GitHub Release immediately after successful local builds. COPR is not a prerequisite for GitHub publication.
6. Commit the generated `zed.spec` to `main`, with a guard against overwriting concurrent SPEC changes.
7. Only after GitHub publication succeeds, invoke **Publish existing Zed GitHub Release to COPR**. It downloads the already-published SRPMs, submits x86_64 and aarch64 builds, monitors all four chroots through the COPR API, then verifies each package in the COPR built-packages API and public repository metadata and confirms the published RPM URL is downloadable.

If COPR fails, the GitHub Release and its assets remain published. Retry COPR using **Actions → Publish existing Zed GitHub Release to COPR → Run workflow** and enter the existing version. This downloads the published SRPMs and does not rebuild Zed or recreate its GitHub Release.

A release that already exists is never rebuilt implicitly, even if a previous COPR attempt failed. If an existing release is missing an SRPM, the COPR retry reports the missing asset rather than silently rebuilding.

## Upstream changelog

`scripts/generate-rpm-changelog.py` reads the official GitHub Releases API. It validates the target stable tag and the previous packaging baseline, includes every stable upstream release in the intervening range, and refuses to write an incomplete changelog. No blog posts or static release summaries are used.

## COPR setup

The COPR project must have these chroots enabled:

- `fedora-44-x86_64`
- `fedora-45-x86_64`
- `fedora-44-aarch64`
- `fedora-45-aarch64`

Configure the existing GitHub Actions repository secret:

- `COPR_CONFIG` — complete copr-cli configuration file content.

Never commit COPR credentials.

## Packaging behavior

- Zed is built from source using the upstream release archive and the repository's RPM SPEC.
- The package disables upstream self-updating; updates are delivered through DNF.
- Binary RPMs are published by COPR. GitHub Releases contain verified RPM/SRPM and source/provenance assets.
- RPM signing is not configured.

## License

Packaging files in this repository are provided under the MIT License. Zed itself remains subject to its upstream license.

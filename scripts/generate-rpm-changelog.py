#!/usr/bin/env python3
"""Generate Zed's RPM changelog from upstream GitHub Releases."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import textwrap
import urllib.request
from pathlib import Path

UPSTREAM = "zed-industries/zed"
VERSION_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
CHANGELOG_HEADER_RE = re.compile(
    r"(?m)^\* .*? - (\d+\.\d+\.\d+)-(\d+)(?:\.fc\d+)?\s*$"
)


def version_tuple(value: str):
    match = VERSION_RE.fullmatch(value)
    return tuple(map(int, match.groups())) if match else None


def github_json(url: str, token: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "zed-fedora-rpm-release",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
MONTHS = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)


def rpm_changelog_date(moment: dt.datetime) -> str:
    """Format an RPM changelog date without depending on the process locale."""
    return (
        f"{WEEKDAYS[moment.weekday()]} {MONTHS[moment.month - 1]} "
        f"{moment.day:02d} {moment.year}"
    )


def escape_rpm_changelog(value: str) -> str:
    """Escape raw, untrusted text. Apply exactly once, after line wrapping."""
    return value.replace("%", "%%")


def normalize_history(value: str) -> str:
    """Make every run of % even, without changing already escaped history."""
    return re.sub(r"%+", lambda m: m[0] + "%" * (len(m[0]) % 2), value)


def wrap_and_escape_note(note: str, width: int = 96) -> list[str]:
    """Wrap untrusted text first, then escape each complete output line."""
    wrapped = textwrap.wrap(note, width=width, subsequent_indent="  ") or [note]
    return [escape_rpm_changelog(part) for part in wrapped]


def clean_notes(body: str):
    result = []
    in_fence = False
    for raw in (body or "").splitlines():
        line = raw.strip()
        if line.startswith(chr(96) * 3):
            in_fence = not in_fence
            continue
        if in_fence or not line or line in {"---", "***"}:
            continue
        if line.startswith("#"):
            line = line.lstrip("#").strip()
        line = re.sub(r"^[-*+]\s+", "", line)
        line = re.sub(r"^\d+[.)]\s+", "", line)
        line = re.sub(r"!?\[([^\]]+)\]\([^)]+\)", r"\1", line)
        line = line.replace(chr(96), "")
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            result.append(line)
    return result


def next_rpm_release(spec_text: str, target_version: str) -> int:
    version_match = re.search(r"(?m)^Version:\s+(\S+)$", spec_text)
    release_match = re.search(r"(?m)^Release:\s+(\d+)(?:%\{\?dist\})?$", spec_text)
    if not version_match or not release_match:
        raise ValueError("Could not parse current SPEC Version and numeric Release")
    current_release = int(release_match.group(1))
    return current_release + 1 if version_match.group(1) == target_version else 1


def historical_changelog_entries(old: str, target_version: str) -> str:
    """Keep all older packaging history once, including earlier releases of this version."""
    del target_version
    entries = re.split(r"(?m)(?=^\* )", old.strip())
    kept = []
    seen = set()
    for entry in entries:
        entry = entry.strip()
        if not entry:
            continue
        header = CHANGELOG_HEADER_RE.search(entry)
        if header:
            version, release = header.groups()
            nvr = (version, release)
            if nvr in seen:
                continue
            seen.add(nvr)
        kept.append(entry)
    return "\n\n".join(normalize_history(entry) for entry in kept)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    parser.add_argument("--spec", default="zed.spec")
    parser.add_argument("--output", required=True)
    parser.add_argument("--token", default=os.environ.get("GITHUB_TOKEN", ""))
    parser.add_argument("--base-version", required=True)
    args = parser.parse_args()

    target = tuple(map(int, args.version.split(".")))
    base = tuple(map(int, args.base_version.split(".")))
    if target < base:
        raise SystemExit(f"Target {args.version} is older than changelog baseline {args.base_version}")

    releases = []
    page = 1
    found_target = False
    found_base = False
    while page <= 30:
        rows = github_json(
            f"https://api.github.com/repos/{UPSTREAM}/releases?per_page=100&page={page}",
            args.token,
        )
        if not rows:
            break
        for release in rows:
            parsed = version_tuple(release.get("tag_name", ""))
            if not parsed or release.get("draft") or release.get("prerelease"):
                continue
            if parsed == target:
                found_target = True
            if parsed == base:
                found_base = True
            # Always include the target release itself. On the first packaging
            # run, the baseline falls back to the current SPEC version, so a
            # strict "base < release" test would otherwise omit all upstream notes.
            if parsed == target or base < parsed < target:
                releases.append((parsed, release))
        if found_base and found_target:
            break
        page += 1

    if not found_target:
        raise SystemExit(f"Upstream stable release v{args.version} was not found in GitHub Releases")
    if args.base_version != args.version and not found_base:
        raise SystemExit(f"Could not find changelog baseline v{args.base_version}; refusing incomplete changelog")

    releases.sort(key=lambda item: item[0])
    if not releases or releases[-1][0] != target:
        raise SystemExit("The upstream release range is incomplete; refusing to write the SPEC")

    path = Path(args.spec)
    spec = path.read_text(encoding="utf-8")
    if spec.count("%changelog") != 1:
        raise SystemExit("Expected exactly one %changelog section")

    rpm_release = next_rpm_release(spec, args.version)

    today = rpm_changelog_date(dt.datetime.now(dt.timezone.utc))
    lines = [
        f"* {today} Ehab El-Gedawy <ehabsas@gmail.com> - {args.version}-{rpm_release}",
        f"- Update Zed to {args.version}.",
        "- Build and package the upstream release for Fedora.",
    ]
    for _, release in releases:
        tag = escape_rpm_changelog(release["tag_name"])
        published = release.get("published_at") or release.get("created_at") or ""
        date_label = escape_rpm_changelog(published[:10]) if published else "date unavailable"
        notes = clean_notes(release.get("body", ""))
        lines.append(f"- Upstream {tag} ({date_label}):")
        if not notes:
            notes = [(release.get("name") or tag).strip()]
        for note in notes:
            lines.extend(f"  - {part}" for part in wrap_and_escape_note(note))

    spec = re.sub(
        r"(?m)^Version:.*$",
        f"Version:        {args.version}",
        spec,
        count=1,
    )
    spec = re.sub(
        r"(?m)^Release:.*$",
        f"Release:        {rpm_release}%{{?dist}}",
        spec,
        count=1,
    )
    old = spec.split("%changelog", 1)[1].strip("\n")
    history = historical_changelog_entries(old, args.version)
    changelog = "%changelog\n" + "\n".join(lines) + "\n"
    if history:
        changelog += "\n" + history + "\n"
    result = spec.split("%changelog", 1)[0] + changelog
    Path(args.output).write_text(result, encoding="utf-8")
    first_entry = "\n".join(lines) + "\n"
    Path(f"changelog-{args.version}.txt").write_text(first_entry, encoding="utf-8")
    print(f"Generated changelog for Zed {args.version}; upstream releases included: {len(releases)}")


if __name__ == "__main__":
    main()

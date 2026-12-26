#!/usr/bin/env python3
"""Wait for all requested COPR chroots and fail if any one fails."""

from __future__ import annotations

import json
import sys
import time

from copr.v3 import Client
from copr.v3.exceptions import CoprException, CoprNoResultException

EXPECTED_CHROOTS = {
    "fedora-44-x86_64",
    "fedora-45-x86_64",
    "fedora-44-aarch64",
    "fedora-45-aarch64",
}
TERMINAL_STATES = {"succeeded", "failed", "canceled", "cancelled", "skipped", "forked", "error"}
SUCCESS_STATE = "succeeded"
POLL_INTERVAL_SECONDS = 60
TIMEOUT_SECONDS = 5 * 60 * 60 + 30 * 60


def field(record, *names):
    for name in names:
        value = record.get(name)
        if value is not None:
            return value
    return None


def main() -> int:
    if len(sys.argv) != 2 or not sys.argv[1].isdigit():
        print("Usage: monitor-copr-build.py BUILD_ID", file=sys.stderr)
        return 2

    build_id = int(sys.argv[1])
    client = Client.create_from_config_file()
    deadline = time.monotonic() + TIMEOUT_SECONDS
    latest = {}

    print(f"Monitoring COPR build {build_id} for all four Fedora chroots.", flush=True)
    while time.monotonic() < deadline:
        latest = {}
        for name in EXPECTED_CHROOTS:
            try:
                latest[name] = dict(client.build_chroot_proxy.get(build_id, name))
            except CoprNoResultException:
                # COPR may not have created this chroot task yet.
                continue
            except (CoprException, OSError) as error:
                # Transient API/network failures must not abort a long-running
                # monitor; the next polling cycle will retry this chroot.
                print(f"::warning::{name}: temporary COPR error: {error}", flush=True)
                continue

        missing = EXPECTED_CHROOTS - latest.keys()
        states = {
            name: str(field(latest[name], "status", "state") or "").lower()
            for name in EXPECTED_CHROOTS
            if name in latest
        }
        for name in sorted(EXPECTED_CHROOTS):
            state = states.get(name, "not reported")
            print(f"{name}: {state}", flush=True)

        if not missing and all(state in TERMINAL_STATES for state in states.values()):
            break

        time.sleep(POLL_INTERVAL_SECONDS)
    else:
        print(f"::error::Timed out waiting for COPR build {build_id}.", file=sys.stderr)
        for name in sorted(EXPECTED_CHROOTS):
            record = latest.get(name, {})
            print(f"{name}: {json.dumps(record, sort_keys=True)}", file=sys.stderr)
        return 1

    failed = False
    for name in sorted(EXPECTED_CHROOTS):
        record = latest[name]
        state = str(field(record, "status", "state") or "").lower()
        print(f"\n{name}: {state}")
        for label, key in (
            ("Build results", "result_url"),
            ("Backend log", "url_backend_log"),
            ("COPR build", "build_url"),
        ):
            url = record.get(key)
            if url:
                print(f"{label}: {url}")
        if state != SUCCESS_STATE:
            failed = True
            print(f"::error::COPR build failed for {name} (state: {state}).")

    if failed:
        print("::error::At least one Fedora chroot did not build successfully.")
        return 1

    print("All four Fedora 44/45 x86_64/aarch64 COPR builds succeeded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

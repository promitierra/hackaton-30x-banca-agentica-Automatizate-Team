#!/usr/bin/env python3
"""Pure parsing and decision helpers for `engram sync --status`.

This module is intentionally dependency-free and side-effect free so the bash
drivers can call it and the pytest suite can exercise it directly.

Wire format (one tab-separated record per call):
  parse-status  -> local\tremote\tpending
  decide        -> converged | import | export | stuck
"""

from __future__ import annotations

import re
import sys

_FIELD_RE = re.compile(r"^\s*([A-Za-z ]+):\s*(\d+)\s*$")


def parse_sync_status(text: str) -> dict[str, int]:
    """Parse `engram sync --status` (cloud-scoped as `--cloud --project P`) output into counts.

    Expected lines:
      Local chunks:    212
      Remote chunks:   0
      Pending import:  0
    Raises ValueError when any of the three counters is missing.
    """
    found: dict[str, int] = {}
    for line in text.splitlines():
        match = _FIELD_RE.match(line)
        if not match:
            continue
        label = match.group(1).strip().lower()
        value = int(match.group(2))
        if label == "local chunks":
            found["local"] = value
        elif label == "remote chunks":
            found["remote"] = value
        elif label == "pending import":
            found["pending"] = value

    missing = [name for name in ("local", "remote", "pending") if name not in found]
    if missing:
        raise ValueError(f"sync status missing counters: {', '.join(missing)}")
    return found


def decide(
    local: int,
    remote: int,
    pending: int,
    prev_local: int | None,
    prev_remote: int | None,
    prev_pending: int | None,
) -> str:
    """Choose the next convergence action from the current status.

    A status snapshot is considered converged only after it repeats unchanged
    with `pending == 0` and `local == remote`. Until then the driver keeps
    alternating import (pending work) and export (push local). A repeated
    snapshot that is not balanced is `stuck` and must be reported, never
    forced.
    """
    snapshot = (local, remote, pending)
    previous = None if prev_local is None else (prev_local, prev_remote, prev_pending)

    if previous is not None and snapshot == previous:
        if pending == 0 and local == remote:
            return "converged"
        return "stuck"
    if pending > 0:
        return "import"
    return "export"


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        sys.stderr.write("usage: engram_sync.py parse-status|decide ...\n")
        return 2
    command = argv[1]

    if command == "parse-status":
        try:
            counts = parse_sync_status(sys.stdin.read())
        except ValueError as exc:
            sys.stderr.write(f"engram_sync: {exc}\n")
            return 1
        sys.stdout.write(f"{counts['local']}\t{counts['remote']}\t{counts['pending']}\n")
        return 0

    if command == "decide":
        if len(argv) != 8:
            sys.stderr.write(
                "usage: engram_sync.py decide LOCAL REMOTE PENDING PREV_LOCAL PREV_REMOTE PREV_PENDING\n"
            )
            return 2
        if any(value == "" for value in argv[2:8]):
            sys.stderr.write("engram_sync: decide arguments must be integers (use -1 for 'no previous')\n")
            return 2
        try:
            local, remote, pending, prev_local, prev_remote, prev_pending = (
                int(value) for value in argv[2:8]
            )
        except ValueError:
            sys.stderr.write("engram_sync: decide arguments must be integers\n")
            return 2
        # A negative sentinel means "no previous snapshot yet".
        previous = None if min(prev_local, prev_remote, prev_pending) < 0 else (
            prev_local,
            prev_remote,
            prev_pending,
        )
        sys.stdout.write(
            decide(
                local,
                remote,
                pending,
                previous[0] if previous else None,
                previous[1] if previous else None,
                previous[2] if previous else None,
            )
            + "\n"
        )
        return 0

    sys.stderr.write(f"engram_sync: unknown command {command!r}\n")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

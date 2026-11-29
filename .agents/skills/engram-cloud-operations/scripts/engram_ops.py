#!/usr/bin/env python3
"""Pure parsing helpers for `engram doctor` and cloud grant responses.

Wire format (one tab-separated record per call):
  doctor-summary  -> status\ttotal\tok\twarnings\terrors\tblocked\tblocking(0|1)\tfailing_csv
  repair-actions  -> status\tempty(0|1)\taction_count\tdescription
  grant-find      -> present(0|1)\tcreated_at
  grant-created   -> created_at
"""

from __future__ import annotations

import json
import sys

_ACTION_KEYS = ("actions", "target_actions", "directory_repairs", "repairs", "superseded", "source_repairs")
_BLOCKING_RESULTS = {"error", "blocked"}


def parse_doctor_summary(report: dict) -> dict:
    """Summarise an `engram doctor --json` report.

    `blocking` is true when any check resolves to `error` or `blocked`.
    Warnings are surfaced but do not block; diagnostic-only warnings clear by
    ending sessions, never by deleting them.
    """
    summary = report.get("summary") or {}
    checks = report.get("checks") or []
    failing = [
        str(check.get("check_id", ""))
        for check in checks
        if str(check.get("result", "")).lower() in _BLOCKING_RESULTS
    ]
    errors = int(summary.get("errors", 0) or 0)
    blocked = int(summary.get("blocked", 0) or 0)
    return {
        "status": str(report.get("status", "unknown")),
        "total": int(summary.get("total", 0) or 0),
        "ok": int(summary.get("ok", 0) or 0),
        "warnings": int(summary.get("warnings", 0) or 0),
        "errors": errors,
        "blocked": blocked,
        "blocking": bool(errors or blocked or failing),
        "failing": ",".join(failing),
    }


def repair_actions(report: dict) -> dict:
    """Count declared repair actions across every action-bearing array.

    An empty set means there is no deterministic repair: the caller must stop
    and report instead of forcing a repair or inventing content.
    """
    total = 0
    for key in _ACTION_KEYS:
        value = report.get(key)
        if isinstance(value, list):
            total += len(value)
    status = str(report.get("status", "unknown"))
    return {
        "status": status,
        "empty": total == 0,
        "action_count": total,
        "description": f"status={status} actions={total}",
    }


def _as_grant_list(payload: object) -> list:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("grants", "items", "data"):
            nested = payload.get(key)
            if isinstance(nested, list):
                return nested
    return []


def grant_find(payload: object, project: str) -> dict:
    """Return whether `project` is present in a grants listing."""
    for grant in _as_grant_list(payload):
        if isinstance(grant, dict) and grant.get("project") == project:
            return {"present": True, "created_at": str(grant.get("created_at", ""))}
    return {"present": False, "created_at": ""}


def grant_created(payload: object) -> dict:
    """Extract `created_at` from a POST grant response."""
    if isinstance(payload, dict) and "grant" in payload and isinstance(payload["grant"], dict):
        payload = payload["grant"]
    created_at = ""
    if isinstance(payload, dict):
        created_at = str(payload.get("created_at", ""))
    return {"created_at": created_at}


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        sys.stderr.write(
            "usage: engram_ops.py doctor-summary|repair-actions|grant-find <project>|grant-created\n"
        )
        return 2
    command = argv[1]
    raw = sys.stdin.read()

    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError as exc:
        sys.stderr.write(f"engram_ops: invalid JSON on stdin: {exc}\n")
        return 1

    if command == "doctor-summary":
        summary = parse_doctor_summary(payload)
        sys.stdout.write(
            "\t".join(
                str(summary[key])
                for key in ("status", "total", "ok", "warnings", "errors", "blocked")
            )
            + f"\t{1 if summary['blocking'] else 0}\t{summary['failing']}\n"
        )
        return 0

    if command == "repair-actions":
        actions = repair_actions(payload)
        sys.stdout.write(
            f"{actions['status']}\t{1 if actions['empty'] else 0}\t"
            f"{actions['action_count']}\t{actions['description']}\n"
        )
        return 0

    if command == "grant-find":
        if len(argv) != 3:
            sys.stderr.write("usage: engram_ops.py grant-find <project>\n")
            return 2
        result = grant_find(payload, argv[2])
        sys.stdout.write(f"{1 if result['present'] else 0}\t{result['created_at']}\n")
        return 0

    if command == "grant-created":
        result = grant_created(payload)
        sys.stdout.write(f"{result['created_at']}\n")
        return 0

    sys.stderr.write(f"engram_ops: unknown command {command!r}\n")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

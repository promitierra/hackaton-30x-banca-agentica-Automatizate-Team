#!/usr/bin/env bash
# Gate Engram operations on `engram doctor` results.
#
# Behaviour:
#   - Runs a targeted `engram doctor --json` and blocks on any `error`/`blocked`
#     check. Warnings are reported but do not block.
#   - With --repair-check, inspects `doctor repair ... --dry-run` and STOPs
#     (exit 3) when the `actions` set is empty: no deterministic repair exists,
#     so the operator must report instead of forcing one. Non-empty actions are
#     reported for review; this gate never applies a repair by itself.
#
# Run it targeted (--project NAME). A global run can be blocked by unrelated
# projects (for example another project's sync_mutation_required_fields).
#
# Exit codes:
#   0 healthy (or only warnings)
#   2 a check resolved to error/blocked
#   3 dry-run declared no deterministic repair -> stop
#   6 could not parse doctor JSON
#
# Usage:
#   engram-doctor-gate.sh --project NAME
#   engram-doctor-gate.sh --project NAME --repair-check CODE
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ENGRAM_BIN="${ENGRAM_BIN:-engram}"
PYTHON_BIN="${PYTHON_BIN:-python3}"

project="" repair_check="" repair_project=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --project) project="${2:-}"; shift 2 ;;
    --project=*) project="${1#--project=}"; shift ;;
    --repair-check) repair_check="${2:-}"; shift 2 ;;
    --repair-check=*) repair_check="${1#--repair-check=}"; shift ;;
    --repair-project) repair_project="${2:-}"; shift 2 ;;
    --repair-project=*) repair_project="${1#--repair-project=}"; shift ;;
    -h|--help) printf 'usage: engram-doctor-gate.sh --project NAME [--repair-check CODE]\n'; exit 0 ;;
    *) printf 'engram-doctor-gate: unknown argument: %s\n' "$1" >&2; exit 2 ;;
  esac
done

if [[ -n "$project" ]]; then
  doctor_text="$("$ENGRAM_BIN" doctor --json --project "$project" 2>/dev/null)" \
    || { printf 'engram-doctor-gate: doctor failed for project %s\n' "$project" >&2; exit 2; }
else
  doctor_text="$("$ENGRAM_BIN" doctor --json 2>/dev/null)" \
    || { printf 'engram-doctor-gate: doctor failed\n' >&2; exit 2; }
fi

summary="$(printf '%s' "$doctor_text" | "$PYTHON_BIN" "$SCRIPT_DIR/engram_ops.py" doctor-summary 2>/dev/null)" \
  || { printf 'engram-doctor-gate: could not parse doctor JSON\n' >&2; exit 6; }
IFS=$'\t' read -r dstatus total ok warnings errors blocked blocking failing <<< "$summary"
printf 'doctor=%s total=%s ok=%s warnings=%s errors=%s blocked=%s\n' \
  "$dstatus" "$total" "$ok" "$warnings" "$errors" "$blocked"

if [[ "$blocking" == "1" ]]; then
  printf 'engram-doctor-gate: blocked by checks: %s\n' "$failing" >&2
  exit 2
fi
if [[ "$warnings" != "0" ]]; then
  printf 'engram-doctor-gate: warnings present; diagnostic-only warnings clear by ending sessions, never by deleting them.\n' >&2
fi

if [[ -n "$repair_check" ]]; then
  target_project="${repair_project:-$project}"
  [[ -n "$target_project" ]] || { printf 'engram-doctor-gate: --repair-check needs --project or --repair-project\n' >&2; exit 2; }
  repair_text="$("$ENGRAM_BIN" doctor repair --project "$target_project" --check "$repair_check" --dry-run 2>/dev/null)" \
    || { printf 'engram-doctor-gate: repair dry-run failed for check %s\n' "$repair_check" >&2; exit 2; }
  actions="$(printf '%s' "$repair_text" | "$PYTHON_BIN" "$SCRIPT_DIR/engram_ops.py" repair-actions 2>/dev/null)" \
    || { printf 'engram-doctor-gate: could not parse repair dry-run JSON\n' >&2; exit 6; }
  IFS=$'\t' read -r rstatus empty count desc <<< "$actions"
  if [[ "$empty" == "1" ]]; then
    printf 'engram-doctor-gate: check=%s dry-run=%s has no deterministic repair. Stop and report; do not invent content.\n' \
      "$repair_check" "$rstatus" >&2
    exit 3
  fi
  printf 'engram-doctor-gate: check=%s dry-run=%s actions=%s. Review, then apply once and re-check.\n' \
    "$repair_check" "$rstatus" "$count"
  printf 'engram-doctor-gate: detail: %s\n' "$desc"
fi

exit 0

#!/usr/bin/env bash
# Converge one Engram project between local and cloud storage.
#
# Sync is bidirectional and a single import or export is not enough. This
# driver alternates import (pending work) and export (push local) until two
# consecutive `engram sync --status` snapshots repeat with pending=0 and
# local==remote, verifying counts every pass instead of trusting an exit code.
#
# Exit codes:
#   0 converged
#   2 a sync command failed (non-auth)
#   3 cloud rejected the sync with 403 (missing per-principal grant)
#   4 fixed point reached but counts still differ (needs a human)
#   5 max passes exhausted
#   6 could not parse `engram sync --status`
#
# Usage:
#   engram-sync-converge.sh --project NAME [--max-passes N]
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ENGRAM_BIN="${ENGRAM_BIN:-engram}"
PYTHON_BIN="${PYTHON_BIN:-python3}"

project=""
max_passes=8
retry_sleep="${RETRY_SLEEP:-2}"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --project) project="${2:-}"; shift 2 ;;
    --project=*) project="${1#--project=}"; shift ;;
    --max-passes) max_passes="${2:-}"; shift 2 ;;
    --max-passes=*) max_passes="${1#--max-passes=}"; shift ;;
    -h|--help) printf 'usage: engram-sync-converge.sh --project NAME [--max-passes N]\n'; exit 0 ;;
    *) printf 'engram-sync-converge: unknown argument: %s\n' "$1" >&2; exit 2 ;;
  esac
done
[[ -n "$project" ]] || { printf 'engram-sync-converge: --project is required\n' >&2; exit 2; }

read_status() {
  "$ENGRAM_BIN" sync --cloud --project "$project" --status 2>&1
}

run_action() {
  local action="$1" attempt=1 output
  while :; do
    if [[ "$action" == "import" ]]; then
      output="$("$ENGRAM_BIN" sync --cloud --project "$project" --import 2>&1)" && { return 0; }
    else
      output="$("$ENGRAM_BIN" sync --cloud --project "$project" 2>&1)" && { return 0; }
    fi
    if printf '%s' "$output" | grep -qiE '403|forbidden|grant'; then
      printf 'engram-sync-converge: cloud rejected %s for %s (HTTP 403).\n' "$action" "$project" >&2
      printf '  Cause: the sync principal lacks a per-principal grant. ENGRAM_CLOUD_ALLOWED_PROJECTS is opaque and not the gate.\n' >&2
      printf '  Next: engram-cloud-grant-verify.sh --user-id <ID> --project %s (then re-run this script).\n' "$project" >&2
      return 3
    fi
    if [[ "$attempt" -le 1 ]]; then
      attempt=$((attempt + 1))
      sleep "$retry_sleep"
      continue
    fi
    printf 'engram-sync-converge: %s failed for %s:\n%s\n' "$action" "$project" "$output" >&2
    return 2
  done
}

parse_status() {
  local text="$1" parsed
  parsed="$(printf '%s' "$text" | "$PYTHON_BIN" "$SCRIPT_DIR/engram_sync.py" parse-status 2>/dev/null)" || return 1
  printf '%s' "$parsed"
}

prev_l=-1 prev_r=-1 prev_p=-1
converged=0
for (( pass = 1; pass <= max_passes; pass++ )); do
  status_text="$(read_status)" || { printf 'engram-sync-converge: sync --status failed for %s\n' "$project" >&2; exit 2; }
  counts="$(parse_status "$status_text")" || { printf 'engram-sync-converge: could not parse sync --status for %s:\n%s\n' "$project" "$status_text" >&2; exit 6; }
  IFS=$'\t' read -r l r p <<< "$counts"
  decision="$("$PYTHON_BIN" "$SCRIPT_DIR/engram_sync.py" decide "$l" "$r" "$p" "$prev_l" "$prev_r" "$prev_p")"
  printf 'pass=%s status=local:%s remote:%s pending:%s decision=%s\n' "$pass" "$l" "$r" "$p" "$decision"

  if [[ "$decision" == "converged" ]]; then
    converged=1
    break
  fi
  if [[ "$decision" == "stuck" ]]; then
    printf 'engram-sync-converge: fixed point without balance for %s (local=%s remote=%s pending=%s). Stop and report.\n' \
      "$project" "$l" "$r" "$p" >&2
    exit 4
  fi

  rc=0
  run_action "$decision" || rc=$?
  if [[ "$rc" -ne 0 ]]; then
    exit "$rc"
  fi
  prev_l="$l" prev_r="$r" prev_p="$p"
done
if [[ "$converged" -ne 1 ]]; then
  printf 'engram-sync-converge: max passes (%s) exhausted for %s without convergence.\n' "$max_passes" "$project" >&2
  exit 5
fi
printf 'engram-sync-converge: converged project=%s\n' "$project"

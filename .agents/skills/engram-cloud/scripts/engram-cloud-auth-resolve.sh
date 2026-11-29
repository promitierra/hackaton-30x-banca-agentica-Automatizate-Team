#!/usr/bin/env bash
# Resolve a Bitwarden Secrets Manager value into a child process without ever
# exposing it on argv or in logs.
#
# Why this exists: `bws run` aborts when the project contains duplicate key
# names (for example two JWT_SECRET entries). This script resolves a single
# named secret by id and injects it via the environment, which is not affected
# by unrelated duplicate keys.
#
# Known project key names (DEV MMLufer):
#   ENGRAM_CLOUD_SERVER, ENGRAM_CLOUD_TOKEN, ENGRAM_CLOUD_TOKEN_MMLUFER,
#   ENGRAM_CLOUD_ADMIN_TOKEN
#
# Usage:
#   engram-cloud-auth-resolve.sh --peek --key ENGRAM_CLOUD_TOKEN
#   engram-cloud-auth-resolve.sh --exec --key ENGRAM_CLOUD_TOKEN -- engram cloud status
#   engram-cloud-auth-resolve.sh --curl-auth-config --key ENGRAM_CLOUD_ADMIN_TOKEN | curl -K - ...
#
# Default output never contains the secret value. `--value` is an explicit,
# deliberate escape hatch; prefer `--exec` or `--curl-auth-config`.
set -euo pipefail

BWS_BIN="${BWS_BIN:-bws}"
JQ_BIN="${JQ_BIN:-jq}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
BWS_PROJECT_ID="${BWS_PROJECT_ID:-e5934637-20a5-4c5f-810d-b490005a2c5e}"
HERMES_ENV_FILE="${HERMES_ENV_FILE:-$HOME/.hermes/.env}"

die() { printf 'engram-cloud-auth-resolve: %s\n' "$*" >&2; exit 1; }

usage() {
  cat >&2 <<'USAGE'
usage: engram-cloud-auth-resolve.sh --key KEY [--peek | --value | --curl-auth-config]
       engram-cloud-auth-resolve.sh --exec --key KEY [--env NAME] -- CMD [ARGS...]
USAGE
}

load_bws_token() {
  if [[ -n "${BWS_ACCESS_TOKEN:-}" ]]; then
    return 0
  fi
  [[ -r "$HERMES_ENV_FILE" ]] || die "BWS_ACCESS_TOKEN unset and $HERMES_ENV_FILE is not readable"
  local line value
  while IFS= read -r line; do
    case "$line" in
      BWS_ACCESS_TOKEN=*)
        value="${line#BWS_ACCESS_TOKEN=}"
        value="${value%\"}"; value="${value#\"}"
        value="${value%\'}"; value="${value#\'}"
        [[ -n "$value" ]] || die "BWS_ACCESS_TOKEN is empty in $HERMES_ENV_FILE"
        export BWS_ACCESS_TOKEN="$value"
        return 0
        ;;
    esac
  done < "$HERMES_ENV_FILE"
  die "BWS_ACCESS_TOKEN not found in $HERMES_ENV_FILE"
}

find_secret_id() {
  local key="$1" listing
  listing="$("$BWS_BIN" secret list "$BWS_PROJECT_ID" -o json 2>/dev/null)" \
    || die "bws secret list failed for project $BWS_PROJECT_ID"
  local id duplicates
  # shellcheck disable=SC2016  # single quotes are intentional: jq owns $k
  id="$(printf '%s' "$listing" | "$JQ_BIN" -r --arg k "$key" \
    '[.[] | select(.key == $k)][0].id // empty')"
  # shellcheck disable=SC2016  # single quotes are intentional: jq owns $k
  duplicates="$(printf '%s' "$listing" | "$JQ_BIN" -r --arg k "$key" \
    '[.[] | select(.key == $k)] | length')"
  [[ -n "$id" ]] || die "secret key '$key' not found in project $BWS_PROJECT_ID"
  if [[ "${duplicates:-0}" -gt 1 ]]; then
    printf 'engram-cloud-auth-resolve: warning: %s appears %s times; using the first id (this is why bws run fails)\n' \
      "$key" "$duplicates" >&2
  fi
  printf '%s' "$id"
}

get_secret_value() {
  local id="$1" document
  document="$("$BWS_BIN" secret get "$id" -o json 2>/dev/null)" \
    || die "bws secret get failed for id $id"
  printf '%s' "$document" | "$JQ_BIN" -r '.value // empty'
}

main() {
  local key="" mode="peek" env_name="" exec_cmd=()
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --key) key="${2:-}"; shift 2 ;;
      --key=*) key="${1#--key=}"; shift ;;
      --env) env_name="${2:-}"; shift 2 ;;
      --peek) mode="peek"; shift ;;
      --value) mode="value"; shift ;;
      --curl-auth-config) mode="curl"; shift ;;
      --exec) mode="exec"; shift ;;
      --) shift; exec_cmd=("$@"); break ;;
      -h|--help) usage; return 0 ;;
      *) die "unknown argument: $1" ;;
    esac
  done

  [[ -n "$key" ]] || { usage; die "--key is required"; }
  load_bws_token
  local id value
  id="$(find_secret_id "$key")"
  value="$(get_secret_value "$id")"
  [[ -n "$value" ]] || die "secret '$key' resolved to an empty value"

  case "$mode" in
    peek) printf 'key=%s length=%s\n' "$key" "${#value}" ;;
    value) printf '%s' "$value" ;;
    curl) printf 'header = "Authorization: Bearer %s"\n' "$value" ;;
    exec)
      [[ ${#exec_cmd[@]} -gt 0 ]] || die "--exec requires a command after --"
      export "${env_name:-$key}=$value"
      exec "${exec_cmd[@]}"
      ;;
  esac
}

main "$@"

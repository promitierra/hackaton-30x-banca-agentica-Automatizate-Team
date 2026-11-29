#!/usr/bin/env bash
# Idempotently verify (and create if missing) a per-principal cloud grant.
#
# `engram cloud` has no grants subcommand. Grants are managed over the admin
# HTTP API:
#   GET  /admin/users/{id}/grants              -> list grants
#   POST /admin/users/{id}/grants {"project":X} -> 201, idempotent (same created_at)
#
# The bearer token is piped to `curl -K -` on stdin (via the bash builtin
# `printf`), so it never appears on any process argv or in logged output.
#
# Exit codes:
#   0 verified/created (idempotent)
#   2 usage error or missing token
#   3 admin API rejected the request (401/403)
#   4 POST did not return 201
#   5 grant not visible after POST
#   6 idempotency mismatch (created_at changed on repeat POST)
#
# Usage:
#   engram-cloud-grant-verify.sh --user-id ID --project NAME [--server URL]
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CURL_BIN="${CURL_BIN:-curl}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
server="${ENGRAM_CLOUD_SERVER:-https://engram.example.org}"
user_id=""
project=""
token_env="ENGRAM_CLOUD_ADMIN_TOKEN"

die() { printf 'engram-cloud-grant-verify: %s\n' "$*" >&2; exit "${GRANT_EXIT:-2}"; }

while [[ $# -gt 0 ]]; do
  case "$1" in
    --user-id) user_id="${2:-}"; shift 2 ;;
    --user-id=*) user_id="${1#--user-id=}"; shift ;;
    --project) project="${2:-}"; shift 2 ;;
    --project=*) project="${1#--project=}"; shift ;;
    --server) server="${2:-}"; shift 2 ;;
    --server=*) server="${1#--server=}"; shift ;;
    --admin-token-env) token_env="${2:-}"; shift 2 ;;
    -h|--help) printf 'usage: engram-cloud-grant-verify.sh --user-id ID --project NAME [--server URL]\n'; exit 0 ;;
    *) die "unknown argument: $1" ;;
  esac
done
[[ -n "$user_id" ]] || die "--user-id is required"
[[ "$user_id" =~ ^[0-9]+$ ]] || die "--user-id must be numeric (1=mmlufer/admin, 9=example-project-b/member)"
[[ -n "$project" ]] || die "--project is required"

token="${!token_env:-}"
[[ -n "$token" ]] || die "admin token env $token_env is empty; resolve it with engram-cloud-auth-resolve.sh"

base="${server%/}"
grants_url="$base/admin/users/$user_id/grants"
body_file="$(mktemp "${TMPDIR:-/tmp}/engram-grant.XXXXXX")"
trap 'rm -f "$body_file"' EXIT

# `printf` is a bash builtin, so the bearer value is never an argv of any
# exec'd process; curl reads the config from stdin via `-K -`.
http() {
  local method="$1" url="$2" payload="${3:-}" code
  if [[ -n "$payload" ]]; then
    code="$(printf 'header = "Authorization: Bearer %s"\n' "$token" | \
      "$CURL_BIN" -sS -K - -o "$body_file" -w '%{http_code}' \
        -X "$method" -H 'Content-Type: application/json' --data "$payload" "$url")"
  else
    code="$(printf 'header = "Authorization: Bearer %s"\n' "$token" | \
      "$CURL_BIN" -sS -K - -o "$body_file" -w '%{http_code}' -X "$method" "$url")"
  fi
  printf '%s' "$code"
}

payload="$("$PYTHON_BIN" -c 'import json,sys; print(json.dumps({"project": sys.argv[1]}))' "$project")"

code="$(http GET "$grants_url")"
case "$code" in
  200) ;;
  401|403) GRANT_EXIT=3 die "admin API rejected GET grants (HTTP $code); check the admin token and principal" ;;
  *) GRANT_EXIT=3 die "unexpected GET grants status: HTTP $code" ;;
esac

read_present() {
  "$PYTHON_BIN" "$SCRIPT_DIR/engram_ops.py" grant-find "$project" < "$body_file"
}

IFS=$'\t' read -r present created_at <<< "$(read_present)"
if [[ "$present" == "1" ]]; then
  printf 'grant=present user_id=%s project=%s created_at=%s source=existing idempotent=n/a\n' \
    "$user_id" "$project" "$created_at"
  exit 0
fi

code="$(http POST "$grants_url" "$payload")"
[[ "$code" == "201" ]] || GRANT_EXIT=4 die "POST grants expected 201, got HTTP $code"
IFS=$'\t' read -r created_first <<< "$("$PYTHON_BIN" "$SCRIPT_DIR/engram_ops.py" grant-created < "$body_file")"
[[ -n "$created_first" ]] || GRANT_EXIT=4 die "POST grants returned 201 without created_at"

code="$(http GET "$grants_url")"
[[ "$code" == "200" ]] || GRANT_EXIT=5 die "verify GET grants failed: HTTP $code"
IFS=$'\t' read -r present created_at <<< "$(read_present)"
[[ "$present" == "1" ]] || GRANT_EXIT=5 die "grant for $project not visible after POST"

# Repeat the idempotent write: a stable created_at proves POST is idempotent.
code="$(http POST "$grants_url" "$payload")"
[[ "$code" == "201" ]] || GRANT_EXIT=4 die "repeat POST grants expected 201, got HTTP $code"
IFS=$'\t' read -r created_second <<< "$("$PYTHON_BIN" "$SCRIPT_DIR/engram_ops.py" grant-created < "$body_file")"
[[ "$created_first" == "$created_second" ]] || GRANT_EXIT=6 die "grant not idempotent: created_at changed ($created_first -> $created_second)"

printf 'grant=created user_id=%s project=%s created_at=%s idempotent=true\n' \
  "$user_id" "$project" "$created_first"

#!/usr/bin/env bash
# Emit a deterministic SHA-256 manifest for a skill directory.
#
# Purpose: verify that a canonical skill body was replicated byte-for-byte.
# Transient artifacts created by tooling races (`__pycache__/`, `*.pyc`,
# `*.skill` archives, `*.zip`, `.atl/`, `.DS_Store`) are ignored so a manifest
# comparison does not fail because a background process wrote a cache mid-copy.
#
# Usage:
#   engram-skill-manifest.sh [--dir PATH] [--json]
set -euo pipefail

target_dir="."
json=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dir) target_dir="${2:-}"; shift 2 ;;
    --dir=*) target_dir="${1#--dir=}"; shift ;;
    --json) json=1; shift ;;
    -h|--help) printf 'usage: engram-skill-manifest.sh [--dir PATH] [--json]\n'; exit 0 ;;
    *) printf 'engram-skill-manifest: unknown argument: %s\n' "$1" >&2; exit 2 ;;
  esac
done
[[ -d "$target_dir" ]] || { printf 'engram-skill-manifest: not a directory: %s\n' "$target_dir" >&2; exit 2; }

if command -v shasum >/dev/null 2>&1; then
  hash_cmd=(shasum -a 256)
elif command -v sha256sum >/dev/null 2>&1; then
  hash_cmd=(sha256sum)
else
  printf 'engram-skill-manifest: no sha256 tool found (need shasum or sha256sum)\n' >&2
  exit 2
fi

# Collect files once into a NUL-delimited list so paths with spaces survive
# (bash 3.2 on macOS has no mapfile).
list_file="$(mktemp "${TMPDIR:-/tmp}/engram-manifest.XXXXXX")"
cleanup() { rm -f "$list_file"; }
trap cleanup EXIT

find "$target_dir" \
  \( -name '__pycache__' -o -name '.atl' \) -prune -o \
  -type f \
  ! -name '*.pyc' \
  ! -name '*.skill' \
  ! -name '*.zip' \
  ! -name '.DS_Store' \
  -print0 | LC_ALL=C sort -z > "$list_file"

if [[ "$json" -eq 1 ]]; then
  first=1
  printf '{"dir":"%s","files":[' "$target_dir"
  while IFS= read -r -d '' file; do
    rel="${file#"$target_dir"/}"
    sum="$("${hash_cmd[@]}" "$file" | awk '{print $1}')"
    [[ "$first" -eq 1 ]] || printf ','
    first=0
    printf '{"path":"%s","sha256":"%s"}' "$rel" "$sum"
  done < "$list_file"
  printf ']}\n'
  exit 0
fi

while IFS= read -r -d '' file; do
  rel="${file#"$target_dir"/}"
  hash="$("${hash_cmd[@]}" "$file" | awk '{print $1}')"
  printf '%s  %s\n' "$hash" "$rel"
done < "$list_file"

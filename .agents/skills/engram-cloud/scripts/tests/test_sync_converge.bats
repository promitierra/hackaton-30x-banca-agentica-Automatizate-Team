#!/usr/bin/env bats
# Tests for engram-sync-converge.sh: two-pass convergence, grant-403 hint,
# stuck detection, and malformed-status handling via a mocked `engram`.

setup() {
  SCRIPT="$BATS_TEST_DIRNAME/../engram-sync-converge.sh"
  export FIX="$BATS_TEST_DIRNAME/fixtures"
  export STATE_FILE="$BATS_TEST_TMPDIR/state"
  export ACTION_LOG="$BATS_TEST_TMPDIR/actions.log"
  export ENGRAM_ARGV_LOG="$BATS_TEST_TMPDIR/engram_argv.log"
  echo 1 > "$STATE_FILE"
  : > "$ACTION_LOG"
  : > "$ENGRAM_ARGV_LOG"
  export ENGRAM_MODE="${ENGRAM_MODE:-converge}"

  cat > "$BATS_TEST_TMPDIR/engram" <<'MOCK'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$ENGRAM_ARGV_LOG"
if [ "$1" = "sync" ]; then
  # Dispatch on the flag set, not on its position, so the mock stays faithful
  # to a real `engram sync ...` argv; the exact argv is asserted per test.
  case " $* " in
    *" --status "*)
      case "$ENGRAM_MODE" in
        malformed) cat "$FIX/sync_malformed.txt"; exit 0 ;;
        stuck) cat "$FIX/sync_stuck.txt"; exit 0 ;;
      esac
      n="$(cat "$STATE_FILE")"
      case "$n" in
        1) cat "$FIX/sync_initial.txt" ;;
        2) cat "$FIX/sync_after_import.txt" ;;
        3) cat "$FIX/sync_after_export.txt" ;;
        *) cat "$FIX/sync_converged.txt" ;;
      esac
      echo $((n + 1)) > "$STATE_FILE"
      exit 0
      ;;
    *" --import "*)
      echo import >> "$ACTION_LOG"; exit 0
      ;;
    *" --cloud "*)
      if [ "$ENGRAM_MODE" = "forbidden" ]; then
        echo "error: HTTP 403 forbidden: grant required" >&2
        exit 1
      fi
      echo export >> "$ACTION_LOG"; exit 0
      ;;
  esac
fi
exit 1
MOCK
  chmod +x "$BATS_TEST_TMPDIR/engram"
  export ENGRAM_BIN="$BATS_TEST_TMPDIR/engram"
  export RETRY_SLEEP=0
}

# Assert the exact argv of every `engram sync` invocation the driver made.
assert_argv_log() {
  if [ "$(cat "$ENGRAM_ARGV_LOG")" != "$1" ]; then
    printf 'engram argv mismatch\n--- expected ---\n%s\n--- actual ---\n%s\n' \
      "$1" "$(cat "$ENGRAM_ARGV_LOG")" >&2
    return 1
  fi
}

@test "converges through import/export alternation and reports each pass" {
  run "$SCRIPT" --project example-project-a
  [ "$status" -eq 0 ]
  [[ "$output" == *"decision=import"* ]]
  [[ "$output" == *"decision=export"* ]]
  [[ "$output" == *"converged project=example-project-a"* ]]
  [ "$(wc -l < "$ACTION_LOG" | tr -d ' ')" = "4" ]
  [ "$(sed -n '1p' "$ACTION_LOG")" = "import" ]
  [ "$(sed -n '2p' "$ACTION_LOG")" = "export" ]
  [ "$(sed -n '3p' "$ACTION_LOG")" = "import" ]
  [ "$(sed -n '4p' "$ACTION_LOG")" = "export" ]
  assert_argv_log "$(cat <<'EOF'
sync --cloud --project example-project-a --status
sync --cloud --project example-project-a --import
sync --cloud --project example-project-a --status
sync --cloud --project example-project-a
sync --cloud --project example-project-a --status
sync --cloud --project example-project-a --import
sync --cloud --project example-project-a --status
sync --cloud --project example-project-a
sync --cloud --project example-project-a --status
EOF
)"
}

@test "403 during sync exits 3 with the grant hint" {
  ENGRAM_MODE=forbidden run "$SCRIPT" --project example-project-a
  [ "$status" -eq 3 ]
  [[ "$output" == *"HTTP 403"* ]]
  [[ "$output" == *"ENGRAM_CLOUD_ALLOWED_PROJECTS is opaque"* ]]
  [[ "$output" == *"engram-cloud-grant-verify.sh"* ]]
  assert_argv_log "$(cat <<'EOF'
sync --cloud --project example-project-a --status
sync --cloud --project example-project-a --import
sync --cloud --project example-project-a --status
sync --cloud --project example-project-a
EOF
)"
}

@test "a repeated unbalanced snapshot is reported as stuck, not forced" {
  ENGRAM_MODE=stuck run "$SCRIPT" --project example-project-a
  [ "$status" -eq 4 ]
  [[ "$output" == *"fixed point without balance"* ]]
  assert_argv_log "$(cat <<'EOF'
sync --cloud --project example-project-a --status
sync --cloud --project example-project-a
sync --cloud --project example-project-a --status
EOF
)"
}

@test "unparseable status exits 6" {
  ENGRAM_MODE=malformed run "$SCRIPT" --project example-project-a
  [ "$status" -eq 6 ]
  [[ "$output" == *"could not parse sync --status"* ]]
  assert_argv_log "sync --cloud --project example-project-a --status"
}

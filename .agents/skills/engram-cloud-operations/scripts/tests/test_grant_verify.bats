#!/usr/bin/env bats
# Tests for engram-cloud-grant-verify.sh: idempotent POST, GET verification,
# bearer-on-stdin (never argv), and failure classification.

setup() {
  SCRIPT="$BATS_TEST_DIRNAME/../engram-cloud-grant-verify.sh"
  export FIX="$BATS_TEST_DIRNAME/fixtures"
  export CURL_MODE="${CURL_MODE:-create}"
  export CURL_ARGV_LOG="$BATS_TEST_TMPDIR/curl_argv.log"
  export CURL_STDIN_LOG="$BATS_TEST_TMPDIR/curl_stdin.log"
  export CURL_COUNT="$BATS_TEST_TMPDIR/curl_count"
  : > "$CURL_ARGV_LOG"
  : > "$CURL_STDIN_LOG"
  echo 0 > "$CURL_COUNT"
  export ENGRAM_CLOUD_ADMIN_TOKEN="fake-admin-token"

  cat > "$BATS_TEST_TMPDIR/curl" <<'MOCK'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$CURL_ARGV_LOG"
cat >> "$CURL_STDIN_LOG"
method="GET"; url=""; out=""
while [ $# -gt 0 ]; do
  case "$1" in
    -X) method="$2"; shift 2 ;;
    -o) out="$2"; shift 2 ;;
    -w) shift 2 ;;
    -H) shift 2 ;;
    --data) shift 2 ;;
    -sS|-K) shift ;;
    -) shift ;;
    *) url="$1"; shift ;;
  esac
done
count="$(cat "$CURL_COUNT")"; count=$((count + 1)); echo "$count" > "$CURL_COUNT"

case "$CURL_MODE" in
  auth) echo '{}' > "$out"; echo 401; exit 0 ;;
  present) cat "$FIX/grants_list_present.json" > "$out"; echo 200; exit 0 ;;
  postfail)
    if [ "$method" = "POST" ]; then echo '{}' > "$out"; echo 500; else echo '[]' > "$out"; echo 200; fi
    exit 0 ;;
esac

case "$count" in
  1) echo '[]' > "$out"; echo 200 ;;
  2) cat "$FIX/grant_post.json" > "$out"; echo 201 ;;
  3) cat "$FIX/grants_list_present.json" > "$out"; echo 200 ;;
  *) cat "$FIX/grant_post.json" > "$out"; echo 201 ;;
esac
MOCK
  chmod +x "$BATS_TEST_TMPDIR/curl"
  export CURL_BIN="$BATS_TEST_TMPDIR/curl"
}

@test "creates a missing grant and proves POST idempotency" {
  run "$SCRIPT" --user-id 9 --project example-project-b
  [ "$status" -eq 0 ]
  [[ "$output" == *"grant=created user_id=9 project=example-project-b"* ]]
  [[ "$output" == *"created_at=2026-10-04T12:00:00Z"* ]]
  [[ "$output" == *"idempotent=true"* ]]
}

@test "an existing grant is a no-op read, not a second write" {
  CURL_MODE=present run "$SCRIPT" --user-id 9 --project example-project-b
  [ "$status" -eq 0 ]
  [[ "$output" == *"grant=present"* ]]
  [[ "$output" == *"source=existing"* ]]
}

@test "bearer goes on curl stdin and never on argv" {
  run "$SCRIPT" --user-id 9 --project example-project-b
  [ "$status" -eq 0 ]
  grep -q 'Authorization: Bearer fake-admin-token' "$CURL_STDIN_LOG"
  ! grep -q 'fake-admin-token' "$CURL_ARGV_LOG"
}

@test "admin API 401 exits 3" {
  CURL_MODE=auth run "$SCRIPT" --user-id 9 --project example-project-b
  [ "$status" -eq 3 ]
  [[ "$output" == *"HTTP 401"* ]]
}

@test "non-201 POST exits 4" {
  CURL_MODE=postfail run "$SCRIPT" --user-id 9 --project example-project-b
  [ "$status" -eq 4 ]
  [[ "$output" == *"expected 201"* ]]
}

@test "non-numeric user id fails usage" {
  run "$SCRIPT" --user-id abc --project example-project-b
  [ "$status" -eq 2 ]
}

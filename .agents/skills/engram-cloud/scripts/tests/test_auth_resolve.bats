#!/usr/bin/env bats
# Tests for engram-cloud-auth-resolve.sh: BWS duplicate-key workaround,
# no-token-on-argv, and explicit output modes.

setup() {
  SCRIPT="$BATS_TEST_DIRNAME/../engram-cloud-auth-resolve.sh"
  export BWS_LIST_FIXTURE="$BATS_TEST_DIRNAME/fixtures/bws_secret_list.json"
  export BWS_ARGV_LOG="$BATS_TEST_TMPDIR/bws_argv.log"
  : > "$BWS_ARGV_LOG"
  export HERMES_ENV_FILE="$BATS_TEST_DIRNAME/fixtures/hermes-env.fixture"
  unset BWS_ACCESS_TOKEN

  cat > "$BATS_TEST_TMPDIR/bws" <<'MOCK'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$BWS_ARGV_LOG"
case "$1" in
  secret)
    case "$2" in
      list) cat "$BWS_LIST_FIXTURE"; exit 0 ;;
      get) jq -r --arg id "$3" '.[] | select(.id == $id)' "$BWS_LIST_FIXTURE"; exit 0 ;;
    esac
    ;;
  run)
    echo "bws run should never be invoked" >&2
    exit 42
    ;;
esac
exit 1
MOCK
  chmod +x "$BATS_TEST_TMPDIR/bws"
  export BWS_BIN="$BATS_TEST_TMPDIR/bws"
  export JQ_BIN="jq"
}

@test "--peek reports key and length but never the value" {
  run "$SCRIPT" --peek --key ENGRAM_CLOUD_TOKEN
  [ "$status" -eq 0 ]
  [[ "$output" == *"key=ENGRAM_CLOUD_TOKEN length=18"* ]]
  [[ "$output" != *"fake-runtime-token"* ]]
}

@test "--exec injects the secret into the child environment, not argv" {
  run "$SCRIPT" --exec --key ENGRAM_CLOUD_TOKEN -- bash -c 'printf "%s" "${#ENGRAM_CLOUD_TOKEN}"'
  [ "$status" -eq 0 ]
  [ "$output" = "18" ]
  ! grep -q 'fake-runtime-token' "$BWS_ARGV_LOG"
}

@test "--exec honors a custom env variable name" {
  run "$SCRIPT" --exec --key ENGRAM_CLOUD_TOKEN --env MY_TOKEN -- bash -c 'printf "%s" "${#MY_TOKEN}"'
  [ "$status" -eq 0 ]
  [ "$output" = "18" ]
}

@test "duplicate key names warn and do not fall back to bws run" {
  run "$SCRIPT" --peek --key JWT_SECRET
  [ "$status" -eq 0 ]
  [[ "$output" == *"appears 2 times"* ]]
  [[ "$output" == *"length=13"* ]]
  ! grep -qE '^run( |$)' "$BWS_ARGV_LOG"
}

@test "--curl-auth-config emits a curl -K config header" {
  run "$SCRIPT" --curl-auth-config --key ENGRAM_CLOUD_ADMIN_TOKEN
  [ "$status" -eq 0 ]
  [[ "$output" == 'header = "Authorization: Bearer fake-admin-token"' ]]
}

@test "BWS_ACCESS_TOKEN is loaded from the Hermes env file" {
  run "$SCRIPT" --peek --key ENGRAM_CLOUD_TOKEN
  [ "$status" -eq 0 ]
}

@test "missing key fails without printing a value" {
  run "$SCRIPT" --peek --key DOES_NOT_EXIST
  [ "$status" -ne 0 ]
  [[ "$output" == *"not found"* ]]
}

@test "missing BWS_ACCESS_TOKEN and unreadable env file fail closed" {
  HERMES_ENV_FILE="$BATS_TEST_TMPDIR/absent.env" run "$SCRIPT" --peek --key ENGRAM_CLOUD_TOKEN
  [ "$status" -ne 0 ]
  [[ "$output" == *"not readable"* ]]
}

#!/usr/bin/env bats
# Tests for engram-doctor-gate.sh: block on error/blocked checks and stop on an
# empty repair dry-run (no deterministic repair).

setup() {
  SCRIPT="$BATS_TEST_DIRNAME/../engram-doctor-gate.sh"
  export FIX="$BATS_TEST_DIRNAME/fixtures"
  export DOCTOR_MODE="${DOCTOR_MODE:-ok}"
  export REPAIR_MODE="${REPAIR_MODE:-empty}"

  cat > "$BATS_TEST_TMPDIR/engram" <<'MOCK'
#!/usr/bin/env bash
if [ "$1" = "doctor" ] && [ "$2" = "--json" ]; then
  if [ "$DOCTOR_MODE" = "blocked" ]; then cat "$FIX/doctor_blocked.json"; else cat "$FIX/doctor_ok.json"; fi
  exit 0
fi
if [ "$1" = "doctor" ] && [ "$2" = "repair" ]; then
  if [ "$REPAIR_MODE" = "actions" ]; then cat "$FIX/repair_actions.json"; else cat "$FIX/repair_empty.json"; fi
  exit 0
fi
exit 1
MOCK
  chmod +x "$BATS_TEST_TMPDIR/engram"
  export ENGRAM_BIN="$BATS_TEST_TMPDIR/engram"
}

@test "warnings do not block the gate" {
  run "$SCRIPT" --project example-project-a
  [ "$status" -eq 0 ]
  [[ "$output" == *"doctor=warning total=10 ok=9 warnings=1 errors=0 blocked=0"* ]]
}

@test "error and blocked checks block with the failing check ids" {
  DOCTOR_MODE=blocked run "$SCRIPT" --project example-project-a
  [ "$status" -eq 2 ]
  [[ "$output" == *"sync_mutation_required_fields"* ]]
  [[ "$output" == *"orphaned_observation_session"* ]]
}

@test "empty repair dry-run stops with exit 3" {
  run "$SCRIPT" --project example-project-a --repair-check sync_mutation_required_fields
  [ "$status" -eq 3 ]
  [[ "$output" == *"no deterministic repair"* ]]
}

@test "non-empty repair dry-run reports actions without applying" {
  REPAIR_MODE=actions run "$SCRIPT" --project example-project-a --repair-check orphaned_observation_session
  [ "$status" -eq 0 ]
  [[ "$output" == *"actions=1"* ]]
}

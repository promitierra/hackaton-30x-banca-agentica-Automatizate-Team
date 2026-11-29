#!/usr/bin/env bats
# Tests for engram-skill-manifest.sh: deterministic hashing that ignores
# transient tooling artifacts (__pycache__, *.skill, *.zip, .atl/).

setup() {
  SCRIPT="$BATS_TEST_DIRNAME/../engram-skill-manifest.sh"
  SKILL_DIR="$BATS_TEST_TMPDIR/skill"
  mkdir -p "$SKILL_DIR/references" "$SKILL_DIR/__pycache__" "$SKILL_DIR/.atl"
  echo "canonical body" > "$SKILL_DIR/SKILL.md"
  echo "reference" > "$SKILL_DIR/references/doc.md"
  echo "cache" > "$SKILL_DIR/__pycache__/mod.cpython-311.pyc"
  echo "archive" > "$SKILL_DIR/tooling.skill"
  echo "zip" > "$SKILL_DIR/tooling.zip"
  echo "registry" > "$SKILL_DIR/.atl/skill-registry.md"
  echo "ds" > "$SKILL_DIR/.DS_Store"
}

@test "lists real skill files and ignores transient artifacts" {
  run "$SCRIPT" --dir "$SKILL_DIR"
  [ "$status" -eq 0 ]
  [[ "$output" == *"  SKILL.md"* ]]
  [[ "$output" == *"  references/doc.md"* ]]
  [[ "$output" != *"__pycache__"* ]]
  [[ "$output" != *".skill"* ]]
  [[ "$output" != *".zip"* ]]
  [[ "$output" != *".atl/"* ]]
  [[ "$output" != *".DS_Store"* ]]
}

@test "output is deterministic across runs" {
  run "$SCRIPT" --dir "$SKILL_DIR"
  first="$output"
  run "$SCRIPT" --dir "$SKILL_DIR"
  [ "$output" = "$first" ]
}

@test "--json emits parseable relative paths" {
  run "$SCRIPT" --dir "$SKILL_DIR" --json
  [ "$status" -eq 0 ]
  paths="$(printf '%s' "$output" | python3 -c 'import json,sys; print(",".join(f["path"] for f in json.load(sys.stdin)["files"]))')"
  [[ "$paths" == *"SKILL.md"* ]]
  [[ "$paths" != *"__pycache__"* ]]
}

@test "a transient file appearing later does not change the manifest" {
  run "$SCRIPT" --dir "$SKILL_DIR"
  first="$output"
  echo "late" > "$SKILL_DIR/__pycache__/late.pyc"
  echo "late" > "$SKILL_DIR/late.skill"
  run "$SCRIPT" --dir "$SKILL_DIR"
  [ "$output" = "$first" ]
}

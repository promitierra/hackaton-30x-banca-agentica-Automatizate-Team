# Engram doctor: checks, repairs, and stop conditions

`engram doctor` is read-only and reports `ok` / `warning` / `error` / `blocked`
across ten checks. Repair is a separate, explicit command; never treat a repair
as a reason to skip the re-check. `scripts/engram-doctor-gate.sh` parses the
report, blocks on `error`/`blocked`, and stops when a dry-run declares no
deterministic repair.

## Invocation

```bash
engram doctor [--json] [--project PROJECT] [--check CODE]
engram doctor repair --project PROJECT --check CODE (--plan|--dry-run|--apply)
engram doctor repair [--project PROJECT] --check sync_mutation_required_fields (--plan|--dry-run|--apply)   # default: --dry-run
engram doctor repair --project PROJECT --check invalid_session_identity --replacement-id ID [--source-id SOURCE] (--plan|--dry-run|--apply)
```

Repair prints JSON (`actions`, `counts`, `status`) even without `--json`.
`--project` is required for every repair check except
`sync_mutation_required_fields`.

## Run targeted, not global

Prefer `engram doctor --project <name>` for the project under work. A global
run can be `blocked` by unrelated projects (observed: another project's
`sync_mutation_required_fields`, 32 findings) while the targeted project is
`10/10 ok`. A global block is not a block on the current project.

## Check inventory

| Check | Repairable | Notes |
|---|---|---|
| `ambiguous_active_runtime_sessions` | No — diagnostic only | Several active runtime sessions match one project/directory. End stale candidates; never delete them. |
| `invalid_session_identity` | Yes | Needs `--replacement-id` (optionally `--source-id`). |
| `manual_session_name_project_mismatch` | Yes | Manual-save session name disagrees with its project. |
| `orphaned_observation_session` | Yes | Observations referencing a missing session. |
| `orphaned_pending_relations` | Yes | Both-endpoint-absent relations; spans all projects. |
| `session_project_directory_mismatch` | Yes, when evidence exists | Needs `git_remote` evidence; a directory without a remote yields an empty action set. |
| `sqlite_lock_contention` | No — diagnostic only | Journal mode and busy timeout only. |
| `sync_mutation_required_fields` | Attemptable, often empty | Legacy mutation journal rejected by the current cloud envelope. |
| `sync_target_closed_space` | Yes | Removes `sync_state` rows outside the closed set. Review unacknowledged mutations first. |
| `unowned_session_project` | No — diagnostic only | Assign ownership with `engram projects rescue-ownership`. |

Diagnostic-only checks have no repair path: `ambiguous_active_runtime_sessions`,
`sqlite_lock_contention`, `unowned_session_project`.

## Repair procedure

1. Run `engram doctor` with the token resolved into the same process, so cloud
   checks describe the client, not the daemon's cached state.
2. Dry-run first and read `actions` / `counts`. Never apply blind.
3. Empty `actions` means no deterministic repair exists: stop and report.
4. Apply once, then re-run `doctor` for the same check.
5. If it still fails, stop. Do not apply a second time, invent content, or run
   remirror/bootstrap to force a pass.

## Deleting versus ending sessions

Sessions own observations. To clear an ambiguity, end the session — never
delete it. `engram delete session` refuses a session that still owns
observations, and forcing around that check would orphan them. Confirm a
candidate is stale from combined evidence (`ended_at IS NULL`, no runtime lease,
directory absent on this host, old `started_at`); one criterion proves nothing.

## Client-side write classification

A `mem_save` / `mem_save_prompt` / `mem_session_summary` /
`mem_capture_passive` failure with `could not confirm Engram session
registration` is a client session classification, not a daemon or token fault.
The OpenCode plugin treats a session with a `parentID` as a sub-agent and
refuses session-attributed writes; the same write succeeds through the `engram`
CLI. A session can also start as a root and later reveal a `parentID`; writes
then begin failing without any store change. Do not debug the daemon or token.

For the calibrated exits — use the runtime's authoritative session, or register
exactly one stable transparent ID, or save through the session-independent CLI
path — see the companion `engram-cloud` reference
`../engram-cloud/references/session-identity-and-cli-saves.md`.

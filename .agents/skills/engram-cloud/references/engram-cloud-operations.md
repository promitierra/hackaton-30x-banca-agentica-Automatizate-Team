# Engram Cloud Operations Reference

## Configure and verify

```text
bws secret get <SECRET_ID> -o json | jq -r .value   # see bws-secret-resolution.md
engram --version
engram cloud config --server https://engram.example.org
engram cloud status
```

Check `https://engram.example.org/health` and expect HTTP 200.
`/version` and `/api/version` return 404 ("version not publicly exposed"), not
downtime. `/dashboard/version` returns 303 to the auth gate. Authenticate the
dashboard at `/dashboard/login`; the login form POSTs a token and returns a
cookie. The admin API rejects a bearer token on `/dashboard/*`.

Read the deployment's compose/service image tag and status with authenticated
read-only access. Confirm the intended 2.x image, a completed deployment, and
preserved persistent volumes. **Never use compose update responses as
diagnostics**: they may contain plaintext environment values.

## Client configuration variables

The CLI reads these at runtime, so set them in the same process that runs the
command:

| Variable | Meaning |
|---|---|
| `ENGRAM_CLOUD_SERVER` | The server URL. This is the name the CLI reads; `ENGRAM_CLOUD_URL` is a deployment-specific name the CLI does not read. |
| `ENGRAM_CLOUD_TOKEN` | The runtime token. |
| `ENGRAM_CLOUD_AUTOSYNC=1` | Enables autosync; requires `ENGRAM_CLOUD_TOKEN` and `ENGRAM_CLOUD_SERVER` to also be set. |

See `workstation-runtime.md` for where those variables must live, and
`push-boundary-and-onboarding.md` for the collaborator path.

## Server requirement: token pepper

Issuing managed tokens requires `ENGRAM_CLOUD_TOKEN_PEPPER` on the server,
distinct from `ENGRAM_JWT_SECRET`. If it is missing, bootstrap still creates the
principal but issues no token, leaving it stranded (the dashboard shows "This
user has no managed tokens to review"). Configure the pepper before
bootstrapping; adding it later does not invalidate anything as long as no
managed token has been issued yet.

Recovery for a stranded principal is
`engram cloud bootstrap recover-token [--name <name>] [--revoke-existing]`, run
inside the server container — it needs a direct Postgres connection and fails
from a remote client with `connect cloud store: ping postgres ... connection
refused`. Never re-bootstrap to fix this.

## Docker Compose gotcha

If the compose file declares an explicit per-service `environment:` block,
adding a variable only to the panel or host env does not reach the container.
Add it in both places: the service's env and the `VAR: ${VAR}` line inside
`services.<svc>.environment`.

## Migrate local memories

Preserve the local database. For each approved project, resolve the token in
the same process (see `scripts/engram-cloud-auth-resolve.sh`) and run:

```text
engram cloud enroll <project>
engram sync --cloud --project <project>
```

`engram projects list` inventories local projects first. Start with one
low-risk project, capture only exit status and aggregate counts, then expand.

Before enrolling, run pre-migration hygiene in this order — consolidate before
prune, so a project duplicated by casing or accents with 0 observations but with
prompts gets merged instead of losing those prompts to a prune:

```text
engram projects consolidate [--all] [--dry-run]
engram projects prune [--dry-run] [--paths-only]
```

Enrollment is a precondition, not a retry: `--status` and `--import` fail
closed with `cloud sync blocked_unenrolled: project "<name>" is not enrolled
for cloud sync` until the project is enrolled.

## Two-pass convergence

Sync is bidirectional; one import or export is not enough. Verify counts with
`engram sync --status --cloud --project <project>` (Local chunks / Remote
chunks / Pending import; the `--cloud` flag is required or the read stays
local-only) and alternate until two consecutive snapshots repeat with
`pending=0` and `local==remote`. Observed sequence:

| Pass | Status (local/remote/pending) | Action |
|---|---|---|
| 1 | 0 / 8 / 8 | import |
| 2 | 8 / 8 / 0 | export |
| 3 | 9 / 10 / 1 | import |
| 4 | 10 / 10 / 0 | export |
| 5 | 10 / 10 / 0 | converged |

`scripts/engram-sync-converge.sh` runs this loop, fails on 403 with the grant
hint, and reports a stuck fixed point instead of forcing it. Never report sync
success from an exit code alone: confirm `engram cloud status`, the
`sync --status` counts, and the dashboard.

## Scope the status reading

`engram sync --status` without `--project`, and `engram sync --status
--project <name>` without `--cloud`, both read the **local-only counter space**:
they exit `0` and can look healthy while the project is not. Verified readings,
same store:

| Reading | Command | Contacts cloud | Local chunks | Remote chunks | Pending import |
|---|---|---|---|---|---|
| Unscoped | `engram sync --status` | no | 212 | 0 | 0 |
| Project-scoped, local-only | `engram sync --status --project <exact-name>` | no | 212 | 0 | 0 |
| Scoped and cloud-aware | `engram sync --cloud --project <exact-name> --status` | yes | 11 | 13 | 3 |

Never conclude parity from a reading that does not contact the cloud. Pass
`--cloud` with the exact project name, and take two snapshots: the
`Local chunks` delta between them is the only signal that a sync moved data.
The snapshot is also a moving target — activity keeps producing chunks, so
`11 / 13 / 3` was observed minutes after the same project read `11 / 10 / 0`.
Re-read immediately before stating a parity claim; never quote a stale
snapshot.

Two further properties of the same reading:

- `--status` and `--import` only read remote state when the token is present in
  the same process. Without it the cloud read is loud, not silent: it exits `1`
  with `engram: cloud: fetch manifest: status 401: unauthorized: missing
  authorization header`. This is the per-process resolution rule seen from the
  read side.
- Both fail closed on a project that is not enrolled (see above), which is not
  a transport, grant, or data failure.

## What an import proves, and does not

`--import` is idempotent per chunk and does not move the project counters. An
observed import reported `Imported 9 new remote chunk(s)`, `Sessions 11`,
`Observations 60`, `Prompts 82`, `Skipped 1 (already imported)` while the
project counters were unchanged from the previous reading.

So record counts are not chunk counts. Dashboard counters
(`Sessions / Observations / Prompts`) can read identical on both sides —
observed `9 / 58 / 82` — while `Pending import` is still 8. The dashboard
cannot show a chunk gap. Confirm real work with the scoped `Local chunks`
delta between two `--status` snapshots; the companion
`engram-cloud-operations` reference `dashboard-reads-and-parity.md` covers the
dashboard side of this limit.

## Project identity

Engram derives a project from the working directory when the project is not
pinned. Three details matter:

- **The name is the directory basename, lowercased.** Nothing else about the
  path participates.
- **A nested repository can resolve to its superproject**, so a submodule
  directory may not produce the name you expect.
- **A git worktree takes its own directory name, not the repository's.** A
  worktree checked out at `../<repo>-worktrees/<task>` resolves to `<task>`,
  which is normally not an enrolled project — so a project-scoped sync from it
  fails closed with `cloud sync blocked_unenrolled`, and a hook that derives the
  name this way blocks every push made from a worktree. Observed 2026-11-02: a
  repository pinned as `empleados-digitales` synced `merge-vigia-caja-main` and
  refused the push.

`engram init <name>` writes `.engram/config.json` with
`{"project_name": "<name>"}` and pins the identity for that directory. This is
the durable fix when a directory's basename cannot match the intended project
name — a checkout named after a branch, a worktree named after a task, or a
rename that has not landed in the directory yet. Because the pin is a tracked
file, it travels into every worktree of the repository, which makes it the only
correct source for a hook. Commit the pin when it is a project contract, and use
`engram projects list` as the inventory when a directory's resolution is
unclear.

## Account-wide parity survey (CLI, read-only)

The dashboard audit in `dashboard-reads-and-parity.md` answers "what does the
cloud say about one project". This one answers "which local projects are behind"
without an admin token, which is the faster route when the question is coverage.

1. Enumerate local projects and keep the names verbatim:
   `engram projects list | sed -E 's/^ +//; s/ +[0-9]+ obs.*$//'`. Let the shell
   carry each name as a variable. **Never retype a name**: projects that differ
   only by Unicode normalization (precomposed `ó` versus `o` plus a combining
   accent) coexist as distinct projects, and a retyped name silently probes the
   wrong one.
2. Resolve the token once for the whole loop, not once per project: run the loop
   as the child of `scripts/engram-cloud-auth-resolve.sh --exec`.
3. Read `engram sync --cloud --project <name> --status` per name and classify:
   in parity (`pending` zero and chunk counts equal), pending import, local-ahead
   (counts differ with `pending` zero, so the pass exports), unenrolled
   (`blocked_unenrolled`), or invalid — a project literally named `/` is
   rejected with `project must be a name, not a path`.
4. Converge only the non-parity projects, then re-run the survey. Report the
   before/after classification counts: the delta is the evidence, and a single
   success is not.

**A project stuck at a fixed point is a server-side repair.** When the pass ends
with `fixed point without balance (local=N remote=N-1 pending=0)` the export
produces a chunk the remote never accepts. The converge helper stops instead of
forcing it, which is correct. `engram cloud repair materialize-mutations
--project <name> --dry-run` is the documented repair, but it talks directly to
the cloud store (`cloudstore: ping postgres`, `user=engram database=engram_cloud`,
port 5433), so it runs **only inside the server container** — from a workstation
it fails with `dial tcp [::1]:5433: connect: connection refused`. Report the
project and leave the chunk alone; never delete local data or force a re-export
to make the counts agree.

## Rename a project

Renaming touches local data, the project name, and cloud replication, and
replication is the part that fails quietly.

**The mutation ledger trap.** Cloud sync is driven by a local ledger of
mutations. The ledger is keyed by project, and after a rename the existing rows
remain acknowledged, so the next sync sees nothing to send and exports zero
mutations. The remote keeps the old name and goes stale. A rename that "worked"
locally can therefore look successful and replicate nothing.

**Rename the data first.** The name is a column, not a table. Update every table
that carries a `project` column — observations, sessions, and prompts among them
— inside the same transaction and let the full-text indexes maintain themselves
through their update triggers. Confirm afterwards that search still returns the
renamed project's rows.

**Then rebuild replication** with the supported re-mirror rather than a sync:

```text
engram cloud upgrade remirror --project <new-name>
```

Read the result as counts: chunks and mutations exported. Zero exported means
the ledger was not reset.

**Consolidation does not normalise separators.** Names differing only in
hyphens versus underscores versus spaces are not detected as similar. Rename by
hand. `rescue-ownership` will not help: it refuses items that already belong to a
project (`owned_by_other_project`), because it is designed for rescuing unowned
data, not for merging two owned ones.

## What cannot be done

These are product boundaries. State them as limits with the evidence you
gathered, rather than continuing to probe.

- **No cloud project deletion.** `unenroll` stops replication and preserves both
  sides; it is not a delete. No CLI command, dashboard control, or admin route
  removes a project. Historical remote data left over from a rename stays
  visible until someone with database access removes it server-side, which is a
  destructive, out-of-band operation requiring explicit human authorization.
- **No administrative shortcut for syncing.** Administrative credentials
  authenticate the admin surface; the sync routes reject them. Substituting one
  for a runtime token produces a confusing failure, not a working sync.
- **No self-service token.** Tokens are issued per person by the administrator
  and are readable exactly once at issuance.

## Diagnose failures

`invalid character '\x1f' looking for beginning of value` is gzip magic decoded
as JSON. Client 3.0.0 is current and shows no gzip skew against the deployed
server; a 2.0.0 client against an old 1.x JSON-only server is the historical
skew case. Check proxy `Content-Type` handling only after upgrading the server.

Two daemon states are commonly misread:

- **`phase: degraded` with `non_enrolled_pending_mutations`** counts mutations for
  projects that are not enrolled on this machine. It does not affect enrolled
  projects, which keep syncing. Read the reason code and the offending project
  IDs before treating it as a fault.
- **Quarantined mutations** (`sync_mutation_quarantined`) are mutations the engine
  could not repair. Quarantine explicitly stops them from blocking replication;
  they are a diagnostic finding, not an outage.

`engram doctor --check sync_mutation_required_fields` reports mutations missing
fields the engine requires. Autosync environment and daemon diagnosis live in
`workstation-runtime.md`.

## Replicate the skill

Keep one canonical `SKILL.md` and reference set. Copy the exact bytes through
the supported profile/deployment mechanism, then hash-check with
`scripts/engram-skill-manifest.sh`. The manifest ignores transient files
(`__pycache__/`, `*.pyc`, `*.skill`, `*.zip`, `.atl/`, `.DS_Store`) so a
background tooling write does not break the comparison. Record target, version,
hash, timestamp, and result; report an inaccessible target as pending.

**Generations drift.** The same skill directory can exist in dozens of profiles
with different content. Inventory by hash, classify copies into generations, and
update only within the generation a target belongs to. Report divergent
generations as such instead of unifying them silently in one pass.

## Maintaining this skill

Self-improvement is part of this skill. When a quirk survives far enough to cost
someone time: add the failing test first, then fix the helper, then state the new
behaviour here. Keep the offline tests credential- and network-free so they are
always safe to run, and never assert or print a secret value in a test — assert
on behaviour and on variable names instead.

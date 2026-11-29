---
name: engram-cloud-operations
description: "Trigger: Engram Cloud, cloud sync, cloud migration, engram dashboard, engram doctor. Operate, diagnose, grant, and repair Engram Cloud and local memory."
license: MIT
metadata:
  author: "mmlufer"
  version: "2.2.0"
---
## Activation Contract

Load for deployment validation, dashboard access, client config, enrollment, grants, sync convergence, `engram doctor`, and repair. There are no password accounts: dashboard access, client sync, grants, and deployment administration are separate operations, and a login does not prove sync works (`references/grants-and-endpoints.md`). Pair with `engram-cloud` for workstation runtime, onboarding, push-time sync, and migration.

## Hard Rules

- Local storage is authoritative; Cloud is optional replication. Preserve local data if a push fails.
- Keep dashboard access, client sync, grants, and deployment admin separate; a login does not prove sync works.
- No password accounts: creating a managed principal grants no access by itself, issuing a token gives a credential, and a grant decides which projects that principal can see. A valid token with no grant accesses nothing.
- Every project request passes two independent gates — `ENGRAM_CLOUD_ALLOWED_PROJECTS` and the per-principal grant — and both answer the same `policy_forbidden` message, so distinguish them explicitly instead of debugging the wrong one.
- Administrative power and data access are separate: a managed admin reads no project memory without a grant of its own.
- Never print or store a token, and never put a bearer on argv: use `curl -K -` on stdin or the child environment. Filter API responses by an ALLOWLIST of fields, never a denylist; the plaintext token field is named `raw_token`, not `token`.
- `bws run` aborts on duplicate key names; resolve one secret by id; never merge or delete secrets. `bws secret create <KEY> <VALUE> <PROJECT_ID>` takes the value as a positional argument, so build it inside one process and never in a command line or repository file.
- Quote exact project names; verify the returned identity.
- `/health` 200 is not a version check; compare client/server versions before debugging payloads.
- Never report sync success from an exit code: verify `cloud status`, `sync --status` counts, and the dashboard, and converge in two alternating passes.
- A sync `403` is a missing per-principal grant; `ENGRAM_CLOUD_ALLOWED_PROJECTS` is opaque and non-blocking.
- Principals are immutable: there is no update endpoint for `username`, `display_name`, or `email` and no delete — only `disable`. Agree the identity convention before creating the first principal on a shared deployment, and never seed one with throwaway test names.
- Never populate `email` for a principal with a third party's personal address taken from `git log` or a GitHub profile; visibility there is not authorization to propagate it to a shared server.
- A `/dashboard/*` 303 is not proof a route exists: auth middleware runs before routing, so every path including a nonexistent one redirects to `/dashboard/login`. Discriminate route existence with `/admin/*` status codes (401/404/405).
- `ENGRAM_CLOUD_ADMIN` is a static dashboard token: it logs into the dashboard as a read-only operator and is rejected by `/admin/*`; only a managed admin principal's token operates `/admin/*`.
- Never delete a session; end it (`mem_session_end`). A `could not confirm Engram session registration` write failure is client sub-agent classification (#116), not a daemon or token fault.
- Empty `doctor repair --dry-run` actions means no deterministic repair: stop and report; never invent content or force remirror/bootstrap.
- Dashboard observation lists are capped at 50 rows and do not paginate (`?offset=50` returns the first page). Never read a gap from the UI list: use the project counters for totals and the `sync_id` existence probe for one record (`references/dashboard-reads-and-parity.md`).
- The dashboard Contributor column attributes the client/identity that pushed the chunk, not the author of the memory. Never infer authorship from it; use `session_id` plus content, and confirm your own session identity before attributing a "new" session to a third party.
- Cloud project keys are normalized (spaces become hyphens): local `crm multi canal` is cloud `crm-multi-canal`. Normalize names before diffing local against cloud, or the diff reports false missing projects.

## Decision Gates

| Situation                                                                                             | Action                                                                                                                                                                                                    |
| ----------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Protected dashboard redirects to `/dashboard/login`                                                 | Expected auth gate; open the login page and authenticate in the browser, keeping admin bootstrap credentials separate from the runtime token.                                                             |
| Login works but project list is empty                                                                 | Check `engram cloud status`, enroll one project, then inspect the project route. An empty view is an enrollment/scope issue, not data loss. See `references/cloud-sync-compatibility.md`.             |
| A `/dashboard/*` route returns 303                                                                  | Not proof the route exists — every `/dashboard/*` path 303s to `/dashboard/login`, including nonexistent ones. Use `/admin/*` status codes to test existence or method validity.                   |
| Login POST answers `403`                                                                            | A library User-Agent was used (observed with the Python `urllib` default); retry with a browser User-Agent, token in the form field `token`.                                                          |
| `401 missing authorization header`                                                                  | Resolve the token in the same process; retry once.                                                                                                                                                        |
| Sync `403`                                                                                          | Grant the principal, then re-run convergence (`references/grants-and-endpoints.md`).                                                                                                                    |
| Grant looks correct but the project is still `403`                                                  | Check `ENGRAM_CLOUD_ALLOWED_PROJECTS`: both gates return the same message.                                                                                                                              |
| Admin cannot read a project it administers                                                            | Expected. Admin rights do not imply data access; add a grant for that principal.                                                                                                                          |
| `ENGRAM_CLOUD_ADMIN` logs into the dashboard but `/admin/*` calls return 403 `policy_forbidden` | Expected: it is a static dashboard token, not a managed admin principal; use a managed admin principal's token for `/admin/*`.                                                                          |
| A user needs a private project of their own                                                           | Create it as a normal project with a single grant; there is no self-service.                                                                                                                              |
| A principal's name or email needs correcting                                                          | Not possible in place — there is no update endpoint. Create a new principal with the correct identity, migrate its grants, and `disable` the old one, ideally before any token for it has been issued. |
| A principal was created by mistake                                                                    | `disable` it; it cannot be deleted and stays listed with its history. Recreate correctly under an agreed identity convention.                                                                           |
| Bootstrap creates the principal but no token appears ("no managed tokens to review")                  | The server is missing `ENGRAM_CLOUD_TOKEN_PEPPER`; configure it, then run `engram cloud bootstrap recover-token` inside the server container (never re-bootstrap).                                    |
| Sync reports gzip magic (`\x1f`) while the client is newer than the server                          | Sync envelope version skew; upgrade the server to a compatible release, then recheck proxy headers only if it persists.                                                                                   |
| Health is healthy but the dashboard fails                                                             | Test the login route and redirect chain separately from health.                                                                                                                                           |
| Dashboard list shows fewer rows than the counters announce                                            | Expected 50-row cap with no pagination; probe a specific id instead of scrolling (`references/dashboard-reads-and-parity.md`).                                                                          |
| A contributor label looks like an author, or cloud project names do not match local ones              | Contributor = pushing identity, not author; and cloud keys are hyphen-normalized. Verify before attributing or reporting a missing project.                                                               |
| Dry-run has no actions, or a check still fails after one repair                                       | Stop and report; no second application.                                                                                                                                                                   |

## Execution Steps

1. Probe endpoints without credentials; record status, redirect, content type, and body. Distinguish an expected authentication redirect from an outage.
2. Classify access: authenticate the dashboard in the browser and keep admin bootstrap separate from the runtime token.
3. Inspect Projects/Browser/Contributors; the list routes are HTMX shells capped at 50 rows, and the Contributor column identifies the pushing client, not the author. Empty views are an enrollment issue, not data loss.
4. Validate compatibility and versions with `references/cloud-sync-compatibility.md`.
5. Resolve the token in-process (companion `scripts/engram-cloud-auth-resolve.sh --exec`).
6. Verify the grant (`scripts/engram-cloud-grant-verify.sh`), enroll one non-critical project, converge it (companion `scripts/engram-sync-converge.sh`).
7. Gate on `scripts/engram-doctor-gate.sh --project <name>`; repair per `references/engram-doctor-repair.md` (dry-run, apply once, re-check).
8. Confirm counts and dashboard, then expand project-by-project, preserving the local database if a push fails.

```bash
engram --version
engram cloud status
engram cloud enroll <project>
engram sync --cloud --project <project>
```

Use the installed CLI's `--help` if subcommand names differ; do not invent flags.

## Output Contract

Return: deployment endpoints probed and their status/redirect, client and server version evidence, projects enrolled/synced with counts and exit status, the `engram doctor` summary before/after each repair with exact check codes, grants with counts, dashboard confirmation, files/locations updated, unresolved blockers, and the next safe action. Distinguish verified facts from historical evidence, and never report a blocked or empty dry-run as a fix.

## References

- `scripts/` — `engram-cloud-grant-verify.sh` (idempotent grant POST/GET) and `engram-doctor-gate.sh` (block on failed checks, stop on an empty dry-run).
- `references/grants-and-endpoints.md` — access model, the two gates, principals and their immutability, admin power versus data access, personal projects and the allowlist tradeoff, endpoint facts, dashboard admin surface.
- `references/cloud-sync-compatibility.md` — admin API contracts, first-admin bootstrap, route existence, compatibility decision table, bounded validation recipe, security boundary.
- `references/engram-doctor-repair.md` — checks, repair, stop conditions, session deletion versus ending, client-side write classification.
- `references/dashboard-reads-and-parity.md` — dashboard route inventory, 50-row cap and existence probe, contributor semantics, name normalization, read-only parity audit.
- Companion `engram-cloud`: `scripts/engram-cloud-auth-resolve.sh`, `scripts/engram-sync-converge.sh`, `scripts/engram-skill-manifest.sh`, and the workstation/push/session references.

# Engram Cloud sync compatibility

## Decision table

| Observation | Likely class | Next action |
|---|---|---|
| Dashboard route redirects to `/dashboard/login` | Expected authentication gate | Open the login route and authenticate in the browser with the runtime token |
| Dashboard login works but project list is empty | Enrollment or sync scope issue | Check `engram cloud status`, enroll one project, then inspect the project route |
| `401 missing authorization header` | Token absent from the command process | Resolve the token in the same shell/process and retry once |
| Sync fails with `403` | Missing per-principal grant | Grant the project to the sync principal; do not edit `ENGRAM_CLOUD_ALLOWED_PROJECTS`. See `grants-and-endpoints.md` |
| Sync reports gzip magic (`\x1f`) while client is older than server | Sync envelope version skew | Upgrade the server; verify proxy `Content-Type` only if it persists |
| `upgrade_blocked_legacy_mutation_manual` with missing observation `title` | Legacy mutation journal has fields rejected by the current envelope | Run doctor, apply the deterministic repair once, then re-check; stop if still blocked |
| TLS handshake timeout | Transient network failure | Retry that project once; preserve local data and report a second failure |
| `invalid project name` for `/` or a path | Path-like identity is not a valid cloud project name | Do not rename or merge implicitly; obtain an explicit mapping |
| Health is healthy but dashboard fails | Authentication, route, or session issue | Test the login route and redirect chain separately from health |
| `sync --status` pending>0 or counts differ | Not converged | Run the two-pass convergence loop; never trust an exit code |
| Bootstrap creates the principal but no token appears | Missing `ENGRAM_CLOUD_TOKEN_PEPPER` on the server | Configure the pepper, then run `engram cloud bootstrap recover-token` inside the server container; do not re-bootstrap |
| `ENGRAM_CLOUD_ADMIN` logs into the dashboard, but `/admin/*` returns 403 `policy_forbidden` | Expected: it is a static dashboard token, not a managed admin principal | Use a managed admin principal's token for `/admin/*` calls |
| A `/dashboard/*` route returns 303 | Not evidence the route exists — auth middleware runs before routing, so every path (including nonexistent ones) 303s to `/dashboard/login` | Use `/admin/*` status codes (401/404/405) to test route existence or method validity instead |

## Access model

There are no password accounts. Access is composed of three distinct
operations: creating a managed principal grants no access by itself; issuing a
token gives a credential; a per-project grant defines what that principal can
see. A valid token with no grant accesses nothing.

Two admin credentials exist and are not interchangeable: the static
`ENGRAM_CLOUD_ADMIN` environment token can log into the dashboard but is only a
read-only operator there and is rejected by the `/admin/*` API; only a managed
admin principal's token can operate `/admin/*`.

## First-admin bootstrap

`GET`/`POST /dashboard/bootstrap` is a form (fields: `username`, `email`,
`display_name`) titled "Create first managed admin". It is one-time only: a
second `POST` returns 409 `{"error":"first managed admin already exists"}`.
Equivalent CLI:

```text
engram cloud bootstrap admin --username <name> [--email <email>] [--grant-project <project>]... [--issue-token [name]]
```

Issuing a managed token requires `ENGRAM_CLOUD_TOKEN_PEPPER` on the server
(distinct from `ENGRAM_JWT_SECRET`). Without it, bootstrap creates the principal
but issues no token (a "stranded" principal — the UI shows "This user has no
managed tokens to review"). Configure the pepper before bootstrapping; adding it
later is safe as long as no managed token has been issued yet.

`engram cloud bootstrap recover-token [--name <name>] [--revoke-existing]`
recovers a stranded principal's token, but it needs a direct Postgres connection
and cannot run from a remote client — it fails with `connect cloud store: ping
postgres ... connection refused`. Run it inside the server's container.

## Admin API contracts (verified)

All require the managed admin's token in `Authorization: Bearer`.
`ENGRAM_CLOUD_ADMIN` cannot call any of these (403 `{"error":"forbidden:
managed admin principal is required","error_class":"policy","error_code":"policy_forbidden"}`).

| Endpoint | Body | Result |
|---|---|---|
| `POST /admin/users` | `{"username","display_name","email","role"}` | 201 with `principal_id`. `email` is optional — verified: a creation without `email` returns 201 with `"email":""` |
| `POST /admin/users/<principalID>` (update) | — | **Does not exist**: 404 page not found |
| `PATCH /admin/users/<principalID>` (update) | — | **Does not exist**: 404 page not found |
| `POST /admin/users/<principalID>/tokens` | `{"name"}` | 201; the plaintext value is in field `raw_token` (format `egc_live_<8hex>_<43 chars>`) — the field `token` is a different, 176-char hashed record, and `raw_token` is the only time the plaintext can be read |
| `POST /admin/users/<principalID>/grants` | `{"project"}` | 201 |
| `GET /admin/users/<principalID>/grants` | — | list |
| `POST /admin/users/<principalID>/grants/<project>/revoke` | — | 200 |
| `POST /admin/users/<principalID>/enable` or `/disable` | — | 200 with `enabled` |
| `GET /admin/users/<principalID>/tokens` | — | list, including `revoked_at` and `revocation_reason` |
| `POST /admin/tokens/<tokenID>/revoke` | `{"reason"}` | 200 |
| `GET /admin/users` | — | 200 list of principals |
| delete a principal | — | **Does not exist** — no delete endpoint at all; the only lifecycle action is `disable` |

Access control, verified: a `member`-role token authenticates but `/admin/*`
answers 403. A revoked token gets an immediate 401 `unauthorized: token is
revoked`. `disable` does not delete the principal — it becomes `enabled:false`
while keeping its token and revocation history.

## Principals are immutable (verified)

There is no way to change `username`, `display_name`, or `email` on a principal
that already exists, and no way to remove it:

- `POST /admin/users/<principalID>` — 404 page not found.
- `PATCH /admin/users/<principalID>` — 404 page not found.
- No delete endpoint exists at any path; `disable` is the only available
  lifecycle action, and it is not deletion — the principal remains listed, with
  its full history, indefinitely.
- The only operations that accept an existing `principalID` are `/enable`,
  `/disable`, `/tokens`, `/grants`, and `/grants/<project>/revoke`.

Operational consequence: agree the identity convention (username format, whether
`display_name` holds a real name or a handle, whether `email` is required and
which address) **before** onboarding the first person on a shared deployment.
Any correction after creation requires creating a new principal and disabling
the old one — the old one keeps its slot in the listing forever. Never seed a
shared deployment with improvised test identities.

`email` is optional on `POST /admin/users` — verified with a creation that
omitted it, which returned 201 and `"email":""`. Do not populate it with a
personal address pulled from an external source (a GitHub profile, `git log`)
just because it is technically visible there; that visibility is not
authorization to propagate it into a shared server. Use a published corporate
address or leave the field empty and ask the person.

The cheapest moment to recreate a mis-created principal is **before its first
token is issued** — at that point no credential in circulation depends on it yet,
so there is nothing to migrate or revoke besides the principal record itself.

## Route existence and verified endpoints

Under `/dashboard/*`, every route returns 303 to `/dashboard/login` whether or
not it exists (confirmed with a negative control,
`/dashboard/ruta-que-no-existe-xyz`, which also returns 303) — never use that
303 as proof a route exists. The `/admin/*` API discriminates instead: 401 if the
route exists but auth is missing, 404 if it does not exist, 405 if it exists but
the method does not apply.

Dashboard routes verified to exist: `/dashboard/admin/users` and `/list`,
`POST /dashboard/admin/users`, `GET /dashboard/admin/users/{principalID}`,
`POST /dashboard/admin/users/{principalID}/tokens`, `/grants`,
`/grants/{project}/revoke`, `/enable`, `/disable`,
`POST /dashboard/admin/tokens/{tokenID}/revoke`. Also `/dashboard/browser`,
`/dashboard/projects`, `/dashboard/contributors`, `/dashboard/admin/health`, and
`/dashboard/admin/audit-log`.

Version/health endpoints, verified: `/version`, `/api/version`, and `/api/health`
all return 404 — the server does not expose its version via API. `/health`
returns 200 `{"service":"engram-cloud","status":"ok"}`. Read the actual
version from the image tag in the deployment panel.

Sync routes, verified: `/sync/pull` is an authenticated sync route.
`/sync/status` does not exist (404).

## Bounded validation recipe

1. Request the protected dashboard without credentials; capture only status, `Location`, and content type.
2. Request the login route directly and confirm it contains a token form.
3. Identify the exact deployed image tag and service port from the control plane.
4. Compare client (`engram --version`, observed 3.0.0) and server versions.
5. Resolve the runtime token in-process (`scripts/engram-cloud-auth-resolve.sh`).
6. Enroll one project, converge it (`scripts/engram-sync-converge.sh`), then confirm dashboard visibility.
7. Do not migrate or delete local data to address a protocol mismatch; local storage remains the recovery source.
8. For bulk migration, preserve exact project names and record per-project success/failure; never treat a partial batch as complete.

## Security boundary

The runtime token authenticates client sync and may authenticate the dashboard,
depending on the deployment. An admin token is for administrative
bootstrap/operations and must not be substituted casually for a runtime token.
Store both in Bitwarden or the approved secret manager, never in repository
files, shell history, screenshots, or chat.

## Legacy-mutation repair sequence

```bash
engram cloud upgrade doctor --project <exact-project>
engram cloud upgrade repair --project <exact-project> --apply
engram cloud upgrade doctor --project <exact-project>
engram sync --cloud --project <exact-project>
```

If the doctor still reports missing required fields, stop and report. Do not
invent titles, run remirror/bootstrap blindly, or silently rename the project.

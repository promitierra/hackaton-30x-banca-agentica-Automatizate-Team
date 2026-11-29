# Grants, principals, and endpoints

## Grants have no CLI subcommand

`engram cloud` exposes `status, enroll, unenroll, config, serve, upgrade,
repair, bootstrap, attest-prompt-source` — not `grants`. Manage grants over the
admin HTTP API:

```text
GET  /admin/users/{id}/grants                 # list grants for a principal
POST /admin/users/{id}/grants  {"project":X}  # 201, idempotent
```

The POST is idempotent: a repeat call returns 201 with the **same**
`created_at`. Verify by repeating the POST and comparing `created_at`, then
confirm with GET. `scripts/engram-cloud-grant-verify.sh` performs this
read/create/verify/idempotency sequence and never puts the bearer token on
argv.

Known principals (observed):

| id | principal | role |
|---|---|---|
| 1 | mmlufer | admin |
| 9 | example-project-b | member |

## 403 root cause

A sync `403` is a **missing per-principal grant**, not an allow-list problem.
`ENGRAM_CLOUD_ALLOWED_PROJECTS` is opaque and empirically non-blocking; do not
edit it to fix a 403. Grant the project to the sync principal and retry.

## Access model and the two gates

There are **no password accounts**. Access is composed of three distinct,
independent operations:

1. Creating a managed principal grants no access by itself.
2. Issuing a token in a principal's name gives a credential.
3. A grant defines which projects that principal can see.

A valid token with no grant accesses nothing.

Every project request passes **two independent gates**, and both must allow it:

| Gate | Scope | Configured by |
|---|---|---|
| `ENGRAM_CLOUD_ALLOWED_PROJECTS` | Server-wide: comma-separated names, or `*` for all | Deployment environment; requires redeploy |
| Project grant | Per principal, per project | `POST /admin/users/<principalID>/grants` with `{"project"}` |

Both denials return the **same message** — `forbidden: project "<name>" is not
allowed` (`policy_forbidden`) — so the error does not say which gate refused.
When a grant looks correct and the project is still refused, check the server
allowlist before debugging the grant. This is the state the rule above was
observed in; both readings are preserved deliberately and the conflict is an
open item for human review, not a licence to ignore either gate.

**Administrative power and data access are separate.** A managed admin can create
principals, issue tokens and assign grants, but reads no project memory without a
grant of its own. Verified: an admin principal with an empty grant list receives
`403` on `/sync/pull` for every project, exactly like a member.

## Grant lifecycle

To give a person access to a project: issue their token once, then add one grant
per project they need — **there is no wildcard grant** and a newly created
project is not covered by earlier grants. To take it away: revoke that project's
grant and leave the principal and its other grants intact. Revoking a grant is
the narrow, reversible operation; disabling the principal is the broad one.

## Personal projects and the allowlist tradeoff

A principal's own project is not a special case: it is a project with exactly
one grant. There is **no self-service** — a principal cannot open a project
namespace for itself, because access is decided by grants and only an admin
assigns them.

The practical consequence for a shared deployment: decide the server allowlist
with personal projects in mind. An explicit allowlist has to enumerate every
personal project as well, so each new one needs a redeploy. Leaving the allowlist
at `*` keeps personal projects self-service **at the server level** while grants
still decide who reads what — but it also means any authenticated principal can
introduce arbitrary project names. Choose deliberately: `*` optimizes for
autonomy, an explicit list optimizes for control over what the server will ever
store.

## Principals are immutable

There is no update endpoint for `username`, `display_name`, or `email`, and no
delete — only `disable`. Agree the identity convention (username format, whether
`display_name` is a real name or a handle, whether `email` is required and which
address) **before** creating the first principal on a shared deployment. Fixing
it later means creating a new principal and disabling the old one, and the old
one stays visible with its history forever. Never use throwaway test names on a
shared deployment.

Never populate `email` for a principal with a third party's personal address
pulled from an external source (a GitHub profile, `git log`) just because it is
technically visible there. Appearing in `git log` is not authorization to
propagate it to a shared server. Use a published corporate address, or leave
`email` empty (it is optional) and ask the person directly.

Route and endpoint detail for these operations, including the 404s that prove the
absence of update and delete, is in `cloud-sync-compatibility.md`.

## Handling credentials and API responses

- When handling API responses that contain credentials, filter what gets printed
  or logged by an ALLOWLIST of fields, never a denylist. The plaintext token
  field is named `raw_token`, not `token`; a denylist targeting "token" would not
  catch `raw_token` and could leak it.
- The plaintext value is readable exactly once at issuance. The dashboard shows
  only a token prefix, never the value.
- Saving a newly issued token to the secret manager has a practical limitation:
  `bws secret create <KEY> <VALUE> <PROJECT_ID>` does **not** accept stdin or a
  file — the value is a positional argument — so it has to be built inside a
  single process (read the response and call the secret manager without going
  through a terminal), and even then it is briefly visible in the process table.
  Never write it into a command line or a repository file.
- If a principal's token is already stored, **do not issue another**: it would be
  a second live credential with no benefit. Rotation is deliberate — create,
  store, verify, and revoke the previous one — not something to do casually.

## Dashboard admin surface

The managed-user page is `/dashboard/admin/users/<id>/grants`, and it requires
the deployment's **admin** token; a runtime token is rejected with `403`. Grant
the same project to each person who needs it.

The admin surfaces distinguish two credentials that are easy to confuse: a
**managed admin token** authorizes `/dashboard/admin*` API calls, while a
dashboard session variable only drives the browser session. Use the managed admin
token for API reads and writes. The browser-side shapes, the `Last Used` trap, the
positional user id, and the runtime-token liveness check are in
`dashboard-reads-and-parity.md`.

## Endpoint facts

Base URL: `https://engram.example.org`

| Path | Observed | Meaning |
|---|---|---|
| `/health` | 200 | process is up |
| `/version` | 404 | version not publicly exposed |
| `/dashboard/version` | 303 | auth gate redirect |
| `/dashboard/*` | bearer rejected | browser cookie session required |
| Dokploy control plane | 403 | unverified from this host |

`/health` proves the process responds, not that client/server versions match.

## Token injection

`cloud.json` can hold an empty token when the token is injected per-process;
that is expected. Injected child-process tokens are validated with an explicit
project sync, not by reading `cloud.json` or the daemon's cached auth state.

A `401` under `Sync diagnostic` while `Auth status` reads ready is the
long-running daemon's cached state, not a client failure: validate with an
explicit `engram sync --cloud --project <name>` instead.

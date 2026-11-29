# Dashboard reads, caps, and parity

Read-only companion for auditing what the Engram Cloud dashboard actually
shows. The dashboard is an evidence surface, not a measurement of chunk parity:
the authoritative parity reading is the scoped
`engram sync --cloud --project <exact-name> --status` snapshot owned by the
companion `engram-cloud` skill (see
`../../engram-cloud/references/engram-cloud-operations.md`).

Every observation below was made against one deployment
(`https://engram.example.org`) and the project `example-project-c`.

## Route inventory (observed)

| Route | Observed |
|---|---|
| `/dashboard/projects/list?page=1&pageSize=100` | project list; `pageSize` accepts `10`, `25`, `50`, `100` |
| `/dashboard/contributors/list` | contributor table |
| `/dashboard/contributors/<principal>` | recent-session table for one contributor |
| `/dashboard/projects/<name>/observations` | observation list |
| `/dashboard/projects/<name>/sessions` | session list |
| `/dashboard/projects/<name>/prompts` | prompt list |

The project and observation pages render a shell and load their rows from
these routes. Do not assume the shell HTML contains the data.

## The 50-row cap, and how to close it

The observation list is capped at 50 rows and does **not** paginate:
`?offset=50` returns the same first page. A project with 57 observations shows
50 of them. Never conclude that a record is missing because it is not on the
UI page.

Totals come from the project counters in the project header
(`Sessions / Observations / Prompts`, e.g. `9 / 58 / 82`), not from the list.

To check one specific record beyond that window, probe its id directly. The
local observation `sync_id` equals the cloud observation id in the dashboard
route, so

```text
GET /dashboard/observations/<project>/<session>/obs-<hex>
```

returns `200` with matching content for a present record and `404` for an
absent one. With the control id `obs-0000000000000000` the route returned
`404`; the control is what makes a `200` on a real id informative.

## Authentication detail

A login POST sent with a library User-Agent fails with `403` (observed with the
Python `urllib` default); the same POST with a browser User-Agent returns `200`
plus the `engram_dashboard_token` cookie. The token goes in the form field
`token`. This is the concrete cause behind the endpoint fact that `/dashboard/*`
requires a cookie session rather than a bearer token (see
`grants-and-endpoints.md`).

## The Contributor column is a pushing client, not an author

The Contributor column attributes the client/identity that pushed the chunk,
**not** the author of the memory. Counter-examples observed on this
deployment:

- Imports run from this Mac moved the `LEGACY_SYNC` row (`797` -> `800` chunks,
  `Last Chunk` moved to `21:14`) while `jorgeivanrua` stayed at `4` chunks.
- `Oficina` and `pc` are Windows machines.
- `juan-guillermo-ferrer1` has `1` chunk, in a different project.

Consequence: never infer authorship from the contributor column. Use
`session_id` plus content, and confirm your own session identity before
attributing a "new" session to a third party.

Observed contributor table for this deployment (from
`/dashboard/contributors/list`). Present this as observation, not mechanism:

| Contributor label | Chunks | Projects |
|---|---|---|
| `LEGACY_SYNC` | 800 | 15 |
| `mmlufer` | 72 | 47 |
| `pc` | 6 | 2 |
| `jorgeivanrua` | 4 | 1 |
| `engram-cloud-remirror` | 2 | 1 |
| `juan-guillermo-ferrer1` | 1 | 1 |
| `Oficina` | 1 | 1 |
| one hex-labelled label | not recorded | not recorded |

These labels are observed **on the dashboard only**. Their mapping to the
granted principals listed in `grants-and-endpoints.md` is **not established**:
do not merge the two tables or treat a dashboard label as a grant principal.

## Project-key normalization

Cloud project keys are normalized — spaces become hyphens. Local
`crm multi canal` appears as cloud `crm-multi-canal`. The local project
`proyecto acueducto & alcantarillado ... san juan del barro - documentos` has no
cloud twin, while a similarly named `san martin` project does.

Normalize names before diffing local against cloud, or the diff reports false
missing projects.

## Admin surface (verified 2026-09-29, admin token)

These shapes come from a second verification pass against the deployed panel with
the admin token. Translations of the original Spanish notes are content-preserving.

| Purpose | Route | Shape |
|---|---|---|
| Managed users | `/dashboard/admin/users/list` | HTML fragment (table) |
| User detail | `/dashboard/admin/users/<id>` | HTML with tokens and grants |
| Per-project sync control | `/dashboard/admin/projects` | server-rendered HTML |
| Browser | `/dashboard/browser` | HTML |
| Health | `/dashboard/admin/health` | HTML |
| Audit log | `/dashboard/admin/audit-log` | HTML |

The container pages (`/dashboard/projects`, `/dashboard/contributors`,
`/dashboard/admin/users`) render only a shell that says `Loading...`; the data
arrives through the fragment's `hx-get`. **Request the fragment, not the page.**

Data shapes:

- **Users** → table `Username | Display Name | Role | Status | Created`. `role` is
  `admin` or `member`; `status` is `Enabled` or `Disabled`.
- **User detail** → **grants have no table of their own**: they are read from the
  revoke forms (`/dashboard/admin/users/<id>/grants/<project>/revoke`). If the
  form exists, the grant exists.
- **Tokens** → table `Prefix | Name | Created | Last Used | Status`. The panel
  shows only the **prefix**, never the value.
- **Projects** → cards with `<h3>` and `stat-value` / `stat-label` spans for
  Sessions, Observations and Prompts.

### Traps

1. **`Last Used` is not reliable.** It reads `Never` even for principals that did
   sync chunks (verified: `mmlufer` with 15 chunks showed `Never`). Use the
   contributor table, not this column, to tell who really synced.
2. **The user id is not the row position.** The table is sorted alphabetically and
   the id appears in each row's link (`/dashboard/admin/users/<id>`). Verified:
   `example-project-b` is row 7 and has id 9. Attributing grants by position shows
   **another person's** grants — the bug in the first version of the dashboard
   reader. Take the id from the link, never from the order.
3. **Grants are per person and per project, explicit.** There is no "all
   projects" grant; a new principal syncs nothing until each project is granted,
   and a newly created project is not covered by earlier grants either.
4. **Identities outside the managed model.** The contributor list can include
   `LEGACY_SYNC` (chunks from the era before per-person tokens) and
   `engram-cloud-remirror` (the re-mirroring tool). They are not people.
5. **The admin token opens `/dashboard/admin*`; a person's runtime token is
   rejected there with `403`.** Do not confuse the two.

### Verifying that a stored runtime token still works

A **member runtime token** also opens a browser session in the panel (the login
screen says "use your cloud runtime token"). That gives an end-to-end liveness
check without writing anything:

1. `POST /dashboard/login` with that token.
2. `GET /dashboard/` → the shell shows the identity name before `Logout`.
3. A member's navigation is `Dashboard / Browser / Projects / Contributors`; the
   **absence of `Admin`** confirms it is not an admin token, and `/dashboard/admin*`
   answers `403`.

This is how a stored secret is confirmed to still be alive, since the value
cannot be re-read from the panel.

### Granting a grant (mutation; requires explicit authorization)

```text
POST /dashboard/admin/users/<id>/grants      form: project=<project name>
```

The field is literally named `project`. After granting, **re-read** the user
detail and confirm that project's `revoke` form now appears in the grant list.
Never declare success from the HTTP status code: the verification is the
subsequent read.

## Read-only parity audit

1. Take the local project inventory with `engram projects list`.
2. Normalize local names to cloud keys (spaces to hyphens) and compare against
   `/dashboard/projects/list?page=1&pageSize=100`.
3. Read the project counters (`Sessions / Observations / Prompts`) from the
   project header. Do not read totals from the capped observation list.
4. For a record that matters and is not on the first page, probe
   `/dashboard/observations/<project>/<session>/obs-<hex>` with the local
   `sync_id`, using `obs-0000000000000000` as the absent control.
5. Do not infer authorship or a chunk gap from the dashboard. Record counts can
   match on both sides while chunks are still pending import.
6. Close the audit with the scoped two-snapshot chunk reading:
   `engram sync --cloud --project <exact-name> --status` before and after the
   sync pass. Only the `Local chunks` delta between the two snapshots proves
   data moved.

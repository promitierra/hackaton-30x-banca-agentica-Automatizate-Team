# Push boundary and collaborator onboarding

## Couple sync to the push boundary

Memory that lives on one workstation is not shared memory, and the point at
which work becomes shared is the push. Treat the two as a single action rather
than two habits.

**Push on significant progress, not on a calendar.** A collaborator should push
when the state changes what someone else will do next: a solution's structure
moves, a decision is made that others would otherwise re-litigate, a credential
is rotated, an interface other work depends on changes. Small private
work-in-progress does not need a push; a decision that changes a teammate's next
move does.

**Sync before push, in that order.** The remote is the shared record. A pushed
commit whose reasoning exists only on one laptop is a half-handoff — the code
arrives and the context does not.

**A push-time sync must never block the push.** Replication can be down, the
token can be absent from the hook's process tree, the server can be unreachable.
None of those justify trapping someone's work behind a network call. Run the
sync, report the outcome, and let the push proceed.

### The hook trap

**A git hook is a separate process tree.** It inherits the environment of
whatever invoked `git`, which is not the same thing as your interactive shell.
Typed in a terminal, `git push` does export variables down to `pre-push`;
launched by a GUI client or an agent runner, git inherits nothing and the hook
runs with an empty environment. Both shapes are normal, so a hook that assumes
an exported token will exit successfully, print nothing, and replicate nothing
in one of the two cases — the same failure as an ordinary terminal, now hidden
where nobody looks.

Three rules make a push hook safe enough for a team to keep:

- **Never let the hook control the push.** The hook's exit status decides
  whether the push happens at all, so a sync failure must be swallowed and
  reported, never propagated. `|| true` is not sloppiness here; it is the design.
- **Scope it to this project.** A hook that syncs every project on every push
  gets slow, then gets disabled by the team, which is strictly worse than no
  hook.
- **Keep it fast.** A push that stalls on a network call invites `--no-verify`,
  and once `--no-verify` becomes a habit the guardrails are gone.

### Remembered ritual versus installed hook

**The remembered ritual** — the contributor runs the sync, then pushes. It needs
nothing installed and depends entirely on discipline. It is the right default for
a small team, and the reason it fails is always the same: on the push where it
matters most, someone is in a hurry.

**The hook** — a `pre-push` hook runs the sync. It is stronger, and it carries
the trap above. Version it, so it reaches everyone:

```text
# .githooks/pre-push (sketch) — resolve the token into this process first
#!/bin/sh
engram sync --cloud --project <project> || true
```

```text
git config core.hooksPath .githooks
```

An unversioned `.git/hooks/pre-push` helps exactly one person and vanishes on the
next clone, so never treat it as the team solution. `core.hooksPath` is
per-clone configuration that git does not carry with the repository, so record
the adoption step in the repository's `AGENTS.md` and have a new contributor
install it.

## Repository team-sync helper

For a repository with a pinned project, use that repository's team-sync helper
rather than a hand-rolled hook. Its contract, regardless of implementation:

- It reads the pinned project (`.engram/config.json`) and refuses an unpinned
  project.
- It resolves the project from the repository — the pin, or the `origin` remote —
  and **never from `basename $(git rev-parse --show-toplevel)` alone**. Inside a
  git worktree that basename is the worktree's folder name, so the hook syncs a
  project that was never enrolled, receives `cloud sync blocked_unenrolled`, and
  blocks the push. Observed 2026-11-02: a repository pinned as
  `empleados-digitales` synced `merge-vigia-caja-main` and refused every push
  made from that worktree.
- It invokes the secret-manager helper for one child process only, and never
  retrieves or prints a value itself.
- It requires a **non-secret, per-user key selector** that each person configures
  locally, or passes explicitly. Never commit a selector, and never let the
  approved map become a team default: the map identifies only the current
  operator's entry.
- **Selector resolution order is explicit, then environment, then this clone.**
  The clone file lives at `<git-common-dir>/gentle-ai/engram-token-key` —
  outside the worktree, so it is never committed and every worktree of the clone
  shares it.
- Writing the selector refuses any value that is not a secret-manager key name,
  so a credential cannot land there by accident.
- The server key is fixed by the approved map.
- A manual sync has a bounded default timeout (300 seconds); a hook mode always
  caps the child lower (30 seconds) even when a longer timeout is requested.
  When the cap is reached the hook reports it and the push proceeds, so a slow
  secret read costs a missed sync rather than a blocked push.
- Installing the hook only sets this clone's `core.hooksPath` to `.githooks`; it
  does not persist a credential.
- The hook tries the platform interpreters in order (`python3`, `python`, then
  Windows `py -3`), reports any failure to stderr, and always exits zero so a
  network or credential failure cannot block a push.

The clone file is what makes the push hook work when a GUI client or an agent
runner invokes `git` with no shell environment to inherit — the terminal case
would have carried an exported selector, the GUI case carries nothing.

## Collaborator onboarding

The path for a team member connecting their own machine to a deployment that
already exists. It needs no administrative rights and touches nothing shared
except that person's own project sync.

**If they have no token, that is the first thing to resolve, and it is not
self-service.** Access is a personal token issued by the deployment's
administrator in that person's name. Tell them to request their own token from
the Engram Cloud administrator, through whatever secure channel the team uses.
Then stop until they have it — every later step fails without it.

Never work around a missing token: do not reuse another person's token, do not
substitute an administrative token, do not attempt `bootstrap` or `/admin/*`
calls, and do not ask them to paste the token into the conversation. Tokens are
resolved from the team's secret manager into the process environment.

| Step | Command | What it must show |
|---|---|---|
| 1. Install the client | Per OS — see below | `engram --version` matching the server's image tag |
| 2. Point at the server | `engram cloud config --server <url>` | — |
| 3. Load the token | `ENGRAM_CLOUD_TOKEN` and `ENGRAM_CLOUD_SERVER` exported in the same process | — |
| 4. Verify | `engram cloud status` | `configured (target=cloud)`, not `token not configured` |
| 5. Enroll and sync | `engram cloud enroll <project>` then `engram sync --cloud --project <project>` | — |
| 6. Confirm | Open the dashboard and look at the project | The project listed with its observations |

Access is granted **per person and per project**, by the administrator, on the
managed-user page of the dashboard. A grant is what turns a
`403 forbidden: project "<name>" is not allowed` into a working sync. An admin
credential opens the admin surface; it does not substitute for the person's own
runtime token.

**The team's shared write scope is explicit per repository.** A grant for one
project does not imply another, and a newly created project is not covered by
earlier grants — it must be granted after creation. Confirm every shared project
is writable before treating an onboarding as complete; a missing grant on either
is an administrator action, never a client fault.

### Install paths, and the two platform traps

Engram ships as a single Go binary with no runtime dependencies, native on
macOS, Linux and Windows (x86_64 and ARM64). Never assume the whole team is on
one platform:

| Platform | Method |
|---|---|
| macOS, Linux | `brew install gentleman-programming/tap/engram` |
| Windows, with Go installed | `go install github.com/Gentleman-Programming/engram/v2/cmd/engram@latest` |
| Any platform, no toolchain | Prebuilt archive from the project's GitHub Releases, extracted onto `PATH` |

- **The `/v2` suffix is mandatory for major version 2 and above.** Go's semantic
  import versioning means `go install .../cmd/engram@latest` without it resolves
  the v1 line, which silently produces a client that does not match a v2 server.
  Check `engram --version` after installing, never assume.
- **Prebuilt Windows binaries are unsigned and trigger antivirus heuristics.**
  This is a distribution-trust issue, not a compromise. The correct answer is to
  build locally with `go install`; never tell anyone to disable their antivirus.

### Onboarding failure modes

Two failure modes account for most onboarding problems:

- **The token is not in the process that runs the command.** A child process
  cannot export into its parent, and an injector that hydrates its own
  subprocesses does not reach an ordinary terminal. When `engram cloud status`
  reports `token not configured` while the secret provably exists, check where
  the process was launched before suspecting the secret.
- **The client URL variable is `ENGRAM_CLOUD_SERVER`.** A deployment may name its
  own URL secret differently; the client reads only this name.
  `ENGRAM_CLOUD_URL` is a deployment-specific name the client does not read.

A zero exit code from `sync` is not evidence that anything arrived. Confirm in
the dashboard.

Diagnose in this order, because each symptom has one common cause:

| Symptom | Cause | Fix |
|---|---|---|
| `token not configured` | The token is absent from the process running the command | Resolve it in that same process |
| `401 missing authorization header` | Same cause, observed server-side | Same fix |
| `401 unauthorized: token is revoked` | The token was revoked | Request a new one; it cannot be reinstated |
| `403 forbidden: project "<name>" is not allowed` | No grant for that project, or the server allowlist excludes it | Ask the administrator; do not debug the client |
| Sync exits 0 but the dashboard is empty | Nothing was verified | Confirm in the dashboard; an exit code proves nothing |
| Enrollment and grants correct, but new memories never appear | The autosync daemon lacks the three variables | Check the daemon's own environment and restart it |
| Sync exports zero mutations after a rename | The local mutation ledger is still acknowledged | `engram cloud upgrade remirror --project <name>` |
| `could not confirm Engram session registration` on `mem_save` (doctor green, reads fine) | No session was ever registered for this runtime | Register one session with a stable transparent ID, or save via the CLI path in `session-identity-and-cli-saves.md`; do not retry the save unchanged |
| The push hook is installed but nothing ever syncs | The hook's process tree has no token | Resolve the token inside the hook, or export the non-secret selector in the user's shell profile |
| Pushes started stalling or someone uses `--no-verify` | The hook blocks, or is slow | Swallow sync failures, scope it to one project, keep it fast |

For an administrator issuing that token: issue one token per person, name it
after them, and record it in the secret manager under a per-person key. The
plaintext value is readable exactly once. The contracts are in the companion
skills' `references/cloud-sync-compatibility.md` (admin API) and
`references/grants-and-endpoints.md` (grants, principals) under
`../engram-cloud-operations/references/`.

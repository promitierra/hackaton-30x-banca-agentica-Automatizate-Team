# Workstation runtime and durable autosync

The client is only useful if the token reaches the process that runs it. On a
workstation where secrets are injected by a runner, that happens in two places
and they are independent.

## Interactive commands

The token must exist in the shell that invokes `engram`. An injector that
hydrates its own subprocesses does not reach an ordinary terminal, and
`hermes secrets bitwarden sync --apply` prints a name table rather than changing
the caller's environment. Resolve the token from the secret manager into the
process before the command — see `bws-secret-resolution.md`.

Two independent failure modes look identical to the person hitting them, and
only one is about the secret:

- **The secret exists but is not in this process.** A child process cannot
  export into its parent, so the token must be resolved *into* the process that
  runs `engram`.
- **The bootstrap credential is itself a secret.** Reading the secret manager
  needs its own credential, which lives in the protected profile store (mode
  `600`) rather than in the same secret manager. Resolve it only for the
  duration of the resolution step.

Confirm with `configured (target=cloud)`. Report only the presence of a
credential and the commands' exit status — never the value, and never a name
that maps to a value in a shared log.

## Autosync

Background replication runs in whatever process holds
`ENGRAM_CLOUD_AUTOSYNC=1` together with `ENGRAM_CLOUD_TOKEN` and
`ENGRAM_CLOUD_SERVER`. If the long-running daemon lacks them, replication never
happens even though enrollment and grants are correct, and every project
silently ages. Verify the daemon's own environment, not your shell's.

Three consequences to state rather than let someone discover:

- **Autosync is account-wide, not project-scoped.** It replicates every
  enrolled project. Confirm, before enabling it, that each enrolled project is
  intended for the shared server.
- **A degraded daemon is not necessarily a broken project.** Pending mutations
  for *unenrolled* projects (`non_enrolled_pending_mutations`) set a degraded
  phase and a non-blocking reason code; enrolled projects keep syncing. Read the
  reason code and the offending project IDs before treating it as a fault.
- **Quarantined mutations do not block.** A mutation the engine cannot repair
  (`sync_mutation_quarantined`) is quarantined and explicitly stops blocking
  replication; it is a diagnostic finding, not an outage.
  `engram doctor --check sync_mutation_required_fields` reports mutations
  missing fields the engine requires.

## Durable autosync

Autosync is not a mode you enable once; it is a property of the process that
keeps running. Two startup facts decide the design:

- **The argument is positional.** The signature is `engram serve [port]`; a
  launch definition that passes `--port 7437` fails to start. Verify the daemon
  is actually up rather than assuming a written definition took effect.
- **Launch definitions are a poor place for secrets.** Putting the token into
  the plist or env file writes a credential to disk in cleartext.

The supported shape is a startup wrapper that resolves the token and then starts
the daemon:

- The wrapper lives in the user's `PATH` and is mode `700`.
- It resolves the bootstrap credential from the protected profile store, resolves
  the token, exports `ENGRAM_CLOUD_SERVER`, `ENGRAM_CLOUD_TOKEN` and
  `ENGRAM_CLOUD_AUTOSYNC=1`, then `exec`s `engram serve <port>`.
- **It must use absolute paths**, because a launch agent starts with a minimal
  `PATH` and will not find a user-local binary.
- **If the secret manager is unreachable, it must fall back to local-only and
  still start.** A daemon that refuses to boot without the network takes local
  memory down with it.

macOS lifecycle:

```text
launchctl bootout gui/$UID/<label>      # stop, if loaded
launchctl bootstrap gui/$UID <plist>    # load the current definition
launchctl list | grep <label>
curl -s http://localhost:<port>/health
```

Prefer `bootout`/`bootstrap` over the legacy `load`/`unload` pair, which does
not always re-read an edited definition. After changing the wrapper or the
plist, restart and re-check `/health`. On macOS, upgrading the client through
Homebrew replaces the binary and kills a running `engram serve`, so autosync
stops silently until it is relaunched.

**Verify end-to-end, not by configuration.** Write one memory through the daemon
and confirm it appears on the server (dashboard count, or a fresh
`engram search --cloud`). A healthy `/health` with a correct-looking environment
still proves nothing about the token being valid.

## Shell-versus-daemon diagnosis

A bare shell reporting `token not configured` is not a fault, and never conclude
otherwise from it. Interactive commands read the credential from *their own*
process, but replication runs in the daemon, which resolves the credential
independently. When the daemon holds the three autosync variables, memories
still reach the cloud.

Decide this from the daemon environment, never from a shell reading: run the
repository helper's `diagnose` action, which compares the two from variable
names only and names the state.

| `diagnose` state | Meaning |
|---|---|
| `daemon_autosync_only` | Replication is already running; the shell reading is expected |
| `daemon_partial` | A real fault: the daemon is missing part of the credential set |
| `no_credential_anywhere` | A real fault: neither process holds a credential |

`diagnose` reads only variable *names* and never a value, so its output is safe
to paste into a ticket or a chat. Trust it over a bare `engram cloud status`
reading: that one describes a single process, not the replication path, which is
why it can report `token not configured` while replication is working.

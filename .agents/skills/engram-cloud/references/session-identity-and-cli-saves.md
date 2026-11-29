# MCP session identity and CLI saves

MCP write tools attribute every observation to a session, so session identity is
the provenance anchor for everything saved through MCP. The owner of that
identity is the runtime: the OpenCode plugin binds `mem_save`, `mem_save_prompt`,
`mem_session_summary` and `mem_capture_passive` to its confirmed top-level
session, maps subagents to their authoritative parent, and creates sessions on
demand (`ensureSession()`, upstream behaviour — `docs/PLUGINS.md` in
`Gentleman-Programming/engram`).

## The gate, not the store

`mem_doctor` green plus a write rejected with `could not confirm Engram session
registration` means the store is healthy and the writer being refused is the
agent-context plugin gate, not Engram. Retrying the same save without fixing
identity never recovers. This is the same classification as the client-side write
failure documented in the companion `engram-cloud-operations` reference
`engram-doctor-repair.md`.

Upstream facts (verified 2026-09-30 against `DOCS.md`, `AGENT-SETUP.md`,
`PLUGINS.md` and the Mintlify MCP Tools reference):

- `mem_session_start` is an ordinary `agent`-profile tool
  (`id`, `project`, `directory`) for tracking session lifecycle. No upstream rule
  forbids an agent from registering a session.
- An absolute "never register" rule is local hardening, not an upstream
  requirement. It is correct only while the runtime actually owns a session.

Observed failure (2026-09-30): `could not confirm Engram session registration`
on `mem_save` from a session the runtime never registered (bare MCP without the
plugin's `ensureSession`). Reads work, writes fail.

## Calibrated rule, in order

1. **Prefer the runtime's authoritative session.** When one exists, use it and
   never invent another — forking identity mid-session fragments observations
   across phantom sessions and breaks `mem_session_summary` continuity.
2. **If no session is registered and the runtime offers none**, take exactly one
   of these two supported exits: register a session with a stable, transparent ID
   derived from project and host (record the ID in the conversation; never a
   random string), or save through the session-independent CLI path below, which
   authenticates by token instead of session identity.
3. **Never hold two identities in one conversation.** One runtime conversation,
   one session.

## The CLI save path

The CLI path needs no MCP session at all. Resolve the token into one child
process through the secret-manager helper and save:

```text
<secret-manager helper> run \
  ENGRAM_CLOUD_TOKEN=<BWS_KEY_NAME> ENGRAM_CLOUD_SERVER=ENGRAM_CLOUD_SERVER -- \
  engram save "<title>" "<content>" \
    --type <type> --project <project> --topic <topic-key>
```

`<BWS_KEY_NAME>` is the key *name* (for example `ENGRAM_CLOUD_TOKEN_MMLUFER`),
never the value. For long content, write to a temp file outside the repository
and pass `"$(cat ...)"`, then delete the temp file. `Memory saved: #NNNN` is the
only proof the write landed.

## Phased-agent procedure

1. Run the helper's `diagnose` action to confirm replication is still healthy
   (`daemon_autosync_only` expected; a real fault would read `daemon_partial` or
   `no_credential_anywhere`).
2. Persist via the CLI path above.
3. Phased agents (SDD or otherwise): attempt the backend save exactly once; if
   the store rejects it, do NOT loop — return the full content inline, report
   `partial` with the persist failure as the risk, and let the orchestrator
   repair persistence via the CLI.

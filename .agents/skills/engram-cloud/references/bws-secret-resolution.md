# BWS secret resolution for Engram Cloud

## Why not `bws run`

`bws run --project-id <ID> -- ...` injects every secret in the project as an
environment variable. If the project contains duplicate key names (observed:
two `JWT_SECRET` entries), the variable set is ambiguous and `bws run` aborts
before the child command starts. The failure is unrelated to Engram.

Resolve a single secret by id instead:

```bash
bws secret list <BWS_PROJECT_ID> -o json            # find the id for the key
bws secret get <SECRET_ID> -o json | jq -r .value   # read exactly one value
```

`scripts/engram-cloud-auth-resolve.sh` wraps both steps, never prints the
value by default, and can inject it into a child process:

```bash
scripts/engram-cloud-auth-resolve.sh --peek --key ENGRAM_CLOUD_TOKEN
scripts/engram-cloud-auth-resolve.sh --exec --key ENGRAM_CLOUD_TOKEN -- engram cloud status
scripts/engram-cloud-auth-resolve.sh --curl-auth-config --key ENGRAM_CLOUD_ADMIN_TOKEN | curl -K - ...
```

## Project and keys

- BWS project: **DEV MMLufer**, id `e5934637-20a5-4c5f-810d-b490005a2c5e`.
- Access token: `BWS_ACCESS_TOKEN`, read from the environment or
  `~/.hermes/.env` (Hermes) when the environment does not already hold it.
- Known key names: `ENGRAM_CLOUD_SERVER`, `ENGRAM_CLOUD_TOKEN`,
  `ENGRAM_CLOUD_TOKEN_MMLUFER`, `ENGRAM_CLOUD_ADMIN_TOKEN`.

A child process cannot export variables into its parent shell. Resolve the
token inside the same process that runs the dependent command, or use
`--exec`.

## Token handling rules

- The bearer value MUST reach `curl` through stdin (`curl -K -`), never through
  `-H "Authorization: Bearer ..."`. In bash, `printf` is a builtin, so a value
  interpolated only by `printf` never reaches any process argv.
- Prefer the child-process environment for the Engram CLI (`--exec`).
- Never echo, log, paste, or commit a token. `--peek` reports length only;
  `--value` and `--curl-auth-config` are deliberate output modes.
- An empty `cloud.json` token is expected when the token is injected
  per-process; it is not proof that injection failed. Validate with an explicit
  project sync instead.
- The token must be resolved into the process that runs the dependent command;
  confirm with `configured (target=cloud)`. The bootstrap credential that reads
  the secret manager is itself a secret and lives in the protected profile store
  (mode `600`), so resolve it only for the duration of the resolution step and
  never echo it.

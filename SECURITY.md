# Security model — qnx-timing-leak

## What this tool is for
A defensive assessment tool. It helps an engineer find a timing side channel in **their own**
QNX service before an attacker does, and decide whether a fix is needed. The key-recovery mode
runs only against the bundled demo server (whose key the user sets) to demonstrate impact.

## Boundaries enforced in code
- **No network.** No sockets, no listeners, no HTTP. The host analyzer only reads/writes files.
- **No shell.** No `shell=True`, no `os.system`, no `eval`/`exec`.
- **Sandbox.** All file I/O goes through `Workspace`, which rejects absolute paths, `..`,
  drive letters, NUL and symlinks; nothing outside `./workspace/` is touched.
- **Untrusted input.** The CSV from the target is parsed tolerantly, size-capped, never executed.
- **Redaction.** Emails, home paths, env usernames/hostnames and non-VM IPs are masked in every
  report and would be caught by `scripts/check_before_publish.py` before publishing.
- **Target C code** is local-IPC only (`name_attach`/`name_open`), no network headers.

## Threats considered
| Threat | Mitigation |
|---|---|
| Tool used to attack a third party | Recovery works only against the local demo server; measuring any other service needs physical/OS access the attacker would already have |
| Secret leaking into a shared report | Redaction + pre-publish scan |
| Path traversal / symlink escape via a crafted filename | `Workspace.path` rejects it |
| Oversized or malformed CSV | Size cap + tolerant parser |
| Report text treated as instructions by an AI | AI-ready block is plain data; no delimiters injected |

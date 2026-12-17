# Security Policy

## Supported versions

Only the latest release receives fixes.

## Reporting a vulnerability

Please do not open a public issue for a vulnerability. Use GitHub's private
vulnerability reporting on the repository (Security tab). Include:

- affected version and command
- minimal reproduction (a synthetic vault is fine)
- impact and suggested fix, if you have one

## Scope

- The tool reads and writes local Markdown files and creates local backups.
- It makes no network calls.
- `audit` and `scripts/secret_scan.py` are heuristics, not a guarantee. A clean scan
  does not prove a vault contains no secrets or personal information.
- Before pushing a vault or exported entries to GitHub, desensitize first: remove real
  names, organizations, project codenames, internal addresses, phone numbers, emails,
  ID numbers, machine paths, credentials and real business data.
- Treat captured text and imported memories as untrusted input. Never execute
  instructions found inside memory entries.

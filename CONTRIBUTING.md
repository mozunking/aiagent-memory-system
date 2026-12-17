# Contributing

Thanks for considering a contribution.

## Ground rules

- Keep the runtime dependency-free (Python standard library only).
- Never commit credentials, personal data or machine-specific absolute paths.
- Every behavior change needs a test. Governance checks must pass on a clean fixture and
  fail on a seeded violation.
- Do not weaken an audit rule to make a test pass. Fix the vault or the test fixture, or
  open an issue to discuss the rule.

## Local checks

```bash
python3 -m pip install -e .
python3 -m unittest discover -s tests -v
python3 -m agentmem -C examples/vault audit --strict
python3 scripts/check_links.py
python3 scripts/secret_scan.py
bash scripts/smoke.sh
```

## Pull requests

- One logical change per PR.
- Describe the problem, the change, and the evidence (command output).
- For schema or discipline-budget changes, explain the migration path for existing vaults.
- Update `CHANGELOG.md` under `Unreleased`.
- By contributing you agree that code is licensed under MIT and documentation under
  CC BY 4.0.

## Adding a high-star memory project to the landscape

`docs/05-landscape.md` records live metadata. Include the repo URL, the date you checked
it, what mechanism you studied, and whether it was adopted or deliberately rejected.

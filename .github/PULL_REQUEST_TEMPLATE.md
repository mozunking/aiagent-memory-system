## Problem

<!-- What failed or what is missing? One paragraph. -->

## Change

<!-- What changed, and why this shape? -->

## Evidence

<!-- Paste output of the local checks. -->

- [ ] `python3 -m unittest discover -s tests -v`
- [ ] `agentmem -C examples/vault audit --strict`
- [ ] `python3 scripts/secret_scan.py`
- [ ] `python3 scripts/check_links.py`
- [ ] `bash scripts/smoke.sh`
- [ ] Added a test that fails before the fix and passes after (or explained why not)
- [ ] No credentials, personal data or machine-specific paths
- [ ] Updated `CHANGELOG.md` under `Unreleased`

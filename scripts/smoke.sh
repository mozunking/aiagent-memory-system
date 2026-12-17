#!/usr/bin/env bash
# Prove the audit gate can pass on a clean vault AND fail on a seeded violation.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
export PYTHONPATH="$ROOT"
AM="python3 -m agentmem"
PASS=0

ok() { echo "ok   $*"; PASS=$((PASS + 1)); }
fail() { echo "FAIL $*" >&2; exit 1; }

V="$TMP/vault"
$AM init "$V" --assistant-name "Atlas" --user-name "Demo" >/dev/null
$AM -C "$V" add experience --title "Release note" --body "Run the smoke test before tagging." \
  --tags "release,ci" --source "session" >/dev/null
$AM -C "$V" add knowledge --title "Tag rule" --body "Tags must point at a green commit." \
  --tags "release" --source "handbook" --approve >/dev/null
$AM -C "$V" search "release smoke" >/dev/null
$AM -C "$V" audit --strict >/dev/null
ok "clean vault passes audit --strict"

# Seeded violation: blow the line budget; the audit must exit 1 with BUDGET_LINES.
python3 - "$V/discipline/AGENTS.md" <<'PY'
import sys
path = sys.argv[1]
with open(path, "a", encoding="utf-8") as fh:
    fh.write("\n" * 200)
PY
set +e
OUT="$($AM -C "$V" audit --strict 2>&1)"
RC=$?
set -e
if [ "$RC" -eq 0 ]; then fail "overflowed rule file still passed"; fi
echo "$OUT" | grep -q "BUDGET_LINES" || fail "missing BUDGET_LINES code"
ok "seeded budget overflow fails with exit $RC"

# Seeded violation: governed write without approval must be refused.
set +e
$AM -C "$V" add knowledge --title "No approval" --body "x" --source s >/dev/null 2>&1
RC=$?
set -e
if [ "$RC" -eq 0 ]; then fail "knowledge write without --approve passed"; fi
ok "governed write without approval refused (exit $RC)"

echo "smoke: $PASS assertions passed"

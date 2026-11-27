#!/usr/bin/env bash
# Regression test for scripts/sync-global.sh against a throwaway CLAUDE_DIR.
set -uo pipefail
cd "$(dirname "$0")/.."
fail=0
ok()  { echo "ok:   $*"; }
bad() { echo "FAIL: $*"; fail=1; }

DIR="skills/korean-docs"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
export CLAUDE_DIR="$tmp"

# A. push installs the directory and check reports in sync
scripts/sync-global.sh push >/dev/null
[ -f "$tmp/$DIR/SKILL.md" ] && ok "A push installs dir" || bad "A push did not install $DIR"
scripts/sync-global.sh check >/dev/null && ok "A check in sync" || bad "A check reports drift after push"

# B. check detects a modified file
echo "edit" >> "$tmp/$DIR/SKILL.md"
scripts/sync-global.sh check >/dev/null && bad "B modified file not detected" || ok "B modified file detected"

# C. push backs up the differing dir outside skills/ and outside Claude Code's backups/
BAK="$tmp/sync-global-backups/skills"
scripts/sync-global.sh push >/dev/null
ls -d "$BAK"/korean-docs-* >/dev/null 2>&1 && ok "C backup under sync-global-backups/" || bad "C no backup under sync-global-backups/skills/"
leaked=$(ls "$tmp/skills" | grep -vx -e korean-docs -e result-capture)
[ -z "$leaked" ] && ok "C nothing leaked into skills/" || bad "C extra entries in skills/: $(echo $leaked)"
[ -e "$tmp/backups" ] && bad "C backup written to Claude Code backups/" || ok "C backups/ untouched"

# D. push removes files that no longer exist in the repo
touch "$tmp/$DIR/stale.md"
scripts/sync-global.sh push >/dev/null
[ -e "$tmp/$DIR/stale.md" ] && bad "D stale file survived push" || ok "D stale file removed"

# E. check detects a file added only on the ~/.claude side
touch "$tmp/$DIR/extra.md"
scripts/sync-global.sh check >/dev/null && bad "E extra file not detected" || ok "E extra file detected"
rm "$tmp/$DIR/extra.md"

# F. no backup when content is identical
before=$(ls -d "$BAK"/korean-docs-* | wc -l)
scripts/sync-global.sh push >/dev/null
after=$(ls -d "$BAK"/korean-docs-* | wc -l)
[ "$before" = "$after" ] && ok "F identical push makes no backup" || bad "F identical push made a backup"

# F2. differing pushes within the same second keep separate, flat backups
rm -rf "$BAK"
echo one >> "$tmp/$DIR/SKILL.md"; scripts/sync-global.sh push >/dev/null
echo two >> "$tmp/$DIR/SKILL.md"; scripts/sync-global.sh push >/dev/null
echo three >> "$tmp/$DIR/SKILL.md"; scripts/sync-global.sh push >/dev/null
n=$(ls -d "$BAK"/korean-docs-* | wc -l | tr -d ' ')
[ "$n" = 3 ] && ok "F2 three pushes keep three backups" || bad "F2 expected 3 backups, got $n"
grep -rlq three "$BAK" && ok "F2 latest edit preserved" || bad "F2 latest edit lost"
find "$BAK" -mindepth 2 -type d -name korean-docs | grep -q . && bad "F2 nested backup copy" || ok "F2 no nested copies"

# G. check reports a missing directory
rm -rf "$tmp/$DIR"
scripts/sync-global.sh check >/dev/null && bad "G missing dir not detected" || ok "G missing dir detected"

# H. pull refuses to overwrite uncommitted repo work in a tracked dir
scripts/sync-global.sh push >/dev/null
probe="global/$DIR/.pull-guard-probe.md"
echo probe > "$probe"
scripts/sync-global.sh pull >/dev/null 2>&1 && bad "H pull ran over uncommitted work" || ok "H pull refused"
[ -f "$probe" ] && ok "H uncommitted file survived" || bad "H uncommitted file deleted by pull"
rm -f "$probe"

# I. pull mirrors cleanly when no synced repo dir has local changes
if [ -z "$(git status --porcelain -- global/skills)" ]; then
  scripts/sync-global.sh pull >/dev/null && ok "I clean pull succeeds" || bad "I clean pull failed"
  [ -z "$(git status --porcelain -- global/skills)" ] && ok "I clean pull leaves repo unchanged" || bad "I clean pull changed repo"
else
  echo "skip: I (global/skills has local changes)"
fi

# J. a machine-local file beside the synced dirs survives push
touch "$tmp/result-capture.local.md"
scripts/sync-global.sh push >/dev/null
[ -f "$tmp/result-capture.local.md" ] && ok "J local env list survives push" || bad "J push removed result-capture.local.md"

# K. push installs result-capture
[ -f "$tmp/skills/result-capture/SKILL.md" ] && ok "K push installs result-capture" || bad "K push did not install skills/result-capture"

[ "$fail" = 0 ] && echo "SYNC TESTS PASSED" || echo "SYNC TESTS FAILED"
exit $fail

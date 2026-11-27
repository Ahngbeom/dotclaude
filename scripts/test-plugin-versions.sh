#!/usr/bin/env bash
# Regression test for scripts/check-plugin-versions.sh against a throwaway repo.
set -uo pipefail
cd "$(dirname "$0")/.."
CHECK="$PWD/scripts/check-plugin-versions.sh"
fail=0
ok()  { echo "ok:   $*"; }
bad() { echo "FAIL: $*"; fail=1; }

tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
git init -q -b main
git config user.name t; git config user.email t@example.com
mkdir -p plugins/p/.claude-plugin plugins/p/agents
echo '{"name":"p","version":"1.0.0"}' > plugins/p/.claude-plugin/plugin.json
echo a > plugins/p/agents/a.md
git add -A; git commit -q -m base
git branch base

run() { PLUGIN_VERSION_BASE="$1" bash "$CHECK" >/dev/null 2>&1; }

# A. no plugin change passes
run base && ok "A unchanged plugin passes" || bad "A unchanged plugin failed"

# B. changed plugin without a version bump fails (uncommitted change counts)
echo b >> plugins/p/agents/a.md
run base && bad "B change without bump passed" || ok "B change without bump fails"

# C. changed plugin with a version bump passes
echo '{"name":"p","version":"1.0.1"}' > plugins/p/.claude-plugin/plugin.json
run base && ok "C bumped version passes" || bad "C bumped version failed"

# D. a plugin that does not exist on the base passes
git checkout -q -- plugins/p
mkdir -p plugins/q/.claude-plugin
echo '{"name":"q","version":"0.1.0"}' > plugins/q/.claude-plugin/plugin.json
run base && ok "D new plugin passes" || bad "D new plugin failed"

# E. an unresolvable base skips instead of failing
run no-such-ref && ok "E missing base skips" || bad "E missing base failed"

[ "$fail" = 0 ] && echo "PLUGIN VERSION TESTS PASSED" || echo "PLUGIN VERSION TESTS FAILED"
exit $fail

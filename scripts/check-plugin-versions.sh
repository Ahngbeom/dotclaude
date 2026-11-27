#!/usr/bin/env bash
# Fail when a plugin's files changed since the base but its plugin.json version did not.
# Usage: PLUGIN_VERSION_BASE=<ref> scripts/check-plugin-versions.sh   (default: origin/main)
set -uo pipefail
base="${PLUGIN_VERSION_BASE:-origin/main}"
if ! mb=$(git merge-base "$base" HEAD 2>/dev/null); then
  echo "skip: plugin version check (base $base not available)"
  exit 0
fi

rc=0
for pj in plugins/*/.claude-plugin/plugin.json; do
  [ -f "$pj" ] || continue
  dir=${pj%/.claude-plugin/plugin.json}
  old=$(git show "$mb:$pj" 2>/dev/null | jq -r '.version // empty') || old=""
  [ -n "$old" ] || continue
  git diff --quiet "$mb" -- "$dir" && [ -z "$(git ls-files --others --exclude-standard -- "$dir")" ] && continue
  new=$(jq -r '.version // empty' "$pj")
  if [ "$new" = "$old" ]; then
    echo "FAIL: $dir changed since $base but version is still $old; bump .claude-plugin/plugin.json"
    rc=1
  fi
done
exit $rc

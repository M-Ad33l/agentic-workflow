#!/usr/bin/env bash
# Link this workflow into ~/.claude and merge its hooks into settings.json. Safe to re-run.
# It never replaces a real file or folder of yours: it says what it skipped.
#
#   ./install.sh              hooks, skills, agents, settings
#   ./install.sh --rules      also link my rules: ~/.claude/CLAUDE.md and ~/.claude/rules/agent-brain.md
#
# Read hooks/ first: hooks run with your permissions.
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="$HOME/.claude"

for tool in git python3; do
  command -v "$tool" >/dev/null 2>&1 || { echo "Missing '$tool'." >&2; exit 1; }
done
command -v backlog >/dev/null 2>&1 || echo "note: the board needs the Backlog.md CLI (npm package 'backlog.md')."

link() {
  local src=$1 dst=$2
  if [ -L "$dst" ] && [ "$(readlink "$dst")" = "$src" ]; then echo "ok    $dst"
  elif [ -L "$dst" ] || [ -e "$dst" ]; then echo "SKIP  $dst already exists and is not from this repo"; return 1
  else ln -s "$src" "$dst"; echo "link  $dst"; fi
}

mkdir -p "$DEST/skills" "$DEST/agents"
link "$REPO" "$DEST/workflow" || { echo "The hooks need $DEST/workflow to point here. Nothing else was changed." >&2; exit 1; }
for s in "$REPO"/skills/*/; do s="${s%/}"; link "$s" "$DEST/skills/$(basename "$s")" || true; done
for a in "$REPO"/agents/*.md; do link "$a" "$DEST/agents/$(basename "$a")" || true; done
if [ "${1:-}" = "--rules" ]; then
  mkdir -p "$DEST/rules"
  link "$REPO/global/CLAUDE.md" "$DEST/CLAUDE.md" || true
  link "$REPO/global/rules/agent-brain.md" "$DEST/rules/agent-brain.md" || true
fi
python3 "$REPO/bin/merge-settings" "$REPO/global/settings.base.json" "$DEST/settings.json"
echo "Done. Start a new Claude Code session, then try /bootstrap-project in a repo."

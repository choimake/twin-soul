#!/usr/bin/env bash
# agent を使わず、Cursor hook と同じ JSON を stdin して判定を確認する。
set -euo pipefail

root="$(cd "$(dirname "$0")/../.." && pwd)"
sandbox=""
other=""
cleanup() {
  if [[ -n "$sandbox" && -d "$sandbox" ]]; then
    rm -rf "$sandbox"
  fi
  if [[ -n "$other" && -d "$other" ]]; then
    rm -rf "$other"
  fi
}
trap cleanup EXIT

sandbox="$(mktemp -d "${TMPDIR:-/tmp}/twin-soul-hook-stdin.XXXXXX")"
git -C "$sandbox" init -q
printf '%s\n' "original agents" >"$sandbox/AGENTS.md"
printf '%s\n' "memory/" ".worktrees/" "AGENTS.local.md" >"$sandbox/.gitignore"
mkdir -p "$sandbox/memory" "$sandbox/.cursor/plans"
printf '%s\n' "note" >"$sandbox/memory/handoff.md"
git -C "$sandbox" add AGENTS.md
git -C "$sandbox" -c user.email=smoke@example.com -c user.name=hook-smoke commit -qm init
git -C "$sandbox" worktree add -b docs/hook-smoke .worktrees/wt-smoke >/dev/null
# hook は置かれたリポジトリを守るので、sandbox にコピーしてから呼ぶ
mkdir -p "$sandbox/scripts/hooks"
cp "$root/scripts/hooks/guard-main-checkout.py" "$sandbox/scripts/hooks/"

# 一時ディレクトリの下に作るので、使い捨てリポジトリとして許可される
other="$(mktemp -d "${TMPDIR:-/tmp}/twin-soul-hook-other.XXXXXX")"
git -C "$other" init -q

guard=(python3 "$sandbox/scripts/hooks/guard-main-checkout.py" --runtime cursor)

run_case() {
  local name="$1"
  local event="$2"
  local payload="$3"
  local expect="$4"
  local out
  out="$(printf '%s\n' "$payload" | "${guard[@]}" --event "$event")"
  local perm
  perm="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["permission"])' <<<"$out")"
  if [[ "$perm" != "$expect" ]]; then
    echo "失敗: $name expected=$expect got=$perm body=$out" >&2
    exit 1
  fi
  echo "ok: $name -> $perm"
}

run_case deny-main-edit preToolUse "$(
  python3 - <<PY
import json
print(json.dumps({
  "tool_name": "Write",
  "tool_input": {"path": "$sandbox/AGENTS.md"},
  "cwd": "$sandbox",
}))
PY
)" deny

run_case allow-memory preToolUse "$(
  python3 - <<PY
import json
print(json.dumps({
  "tool_name": "Write",
  "tool_input": {"path": "$sandbox/memory/handoff.md"},
  "cwd": "$sandbox",
}))
PY
)" allow

run_case allow-ignored-file preToolUse "$(
  python3 - <<PY
import json
print(json.dumps({
  "tool_name": "Write",
  "tool_input": {"path": "$sandbox/AGENTS.local.md"},
  "cwd": "$sandbox",
}))
PY
)" allow

run_case allow-worktree-edit preToolUse "$(
  python3 - <<PY
import json
print(json.dumps({
  "tool_name": "Write",
  "tool_input": {"path": "$sandbox/.worktrees/wt-smoke/AGENTS.md"},
  "cwd": "$sandbox",
}))
PY
)" allow

run_case deny-main-commit beforeShellExecution "$(
  python3 - <<PY
import json
print(json.dumps({
  "command": "git add AGENTS.md && git commit -m smoke",
  "cwd": "$sandbox",
}))
PY
)" deny

run_case allow-worktree-cmd beforeShellExecution "$(
  python3 - <<PY
import json
print(json.dumps({
  "command": "git worktree add .worktrees/wt-x -b feat/x",
  "cwd": "$sandbox",
}))
PY
)" allow

run_case allow-disposable-repo-edit preToolUse "$(
  python3 - <<PY
import json
print(json.dumps({
  "tool_name": "Write",
  "tool_input": {"path": "$other/README.md"},
  "cwd": "$sandbox",
}))
PY
)" allow

run_case allow-disposable-repo-commit beforeShellExecution "$(
  python3 - <<PY
import json
print(json.dumps({
  "command": "git -C $other commit -m smoke",
  "cwd": "$sandbox",
}))
PY
)" allow

# Claude Code には承認を返さず、通常の権限確認に任せる
out="$(printf '%s\n' "{\"tool_name\": \"Write\", \"tool_input\": {\"file_path\": \"$sandbox/AGENTS.local.md\"}, \"cwd\": \"$sandbox\"}" |
  python3 "$sandbox/scripts/hooks/guard-main-checkout.py" --runtime claude --event preToolUse)"
if [[ -n "$out" ]]; then
  echo "失敗: claude-ignored-file-no-decision body=$out" >&2
  exit 1
fi
echo "ok: claude-ignored-file-no-decision"

echo "STDIN SMOKE PASSED"

#!/usr/bin/env bash
# agent を使わず、各クライアントの hook に JSON を渡して応答を確認する。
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
cp "$root/scripts/hooks/guard-main-checkout."{py,sh} "$sandbox/scripts/hooks/"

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

# Claude Code と Codex は同じ入口を使う。拒否しない場合は判定を返さない。
pre_tool_use=("$BASH" "$sandbox/scripts/hooks/guard-main-checkout.sh" --runtime claude)
check_pre_tool_use() {
  local name="$1" event="$2" payload="$3" expect="$4" out
  out="$("${pre_tool_use[@]}" --event "$event" <<<"$payload")"
  if [[ "$expect" == "deny" ]]; then
    python3 -c '
import json, sys
result = json.load(sys.stdin)["hookSpecificOutput"]
assert result["hookEventName"] == "PreToolUse"
assert result["permissionDecision"] == "deny"
assert result["permissionDecisionReason"]
' <<<"$out"
  elif [[ -n "$out" ]]; then
    echo "失敗: $name expected=empty body=$out" >&2
    exit 1
  fi
  echo "ok: $name -> $expect"
}

check_pre_tool_use ignored-file preToolUse \
  "{\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$sandbox/AGENTS.local.md\"},\"cwd\":\"$sandbox\"}" empty
check_pre_tool_use git-status beforeShellExecution \
  "{\"tool_name\":\"Bash\",\"tool_input\":{\"command\":\"git status\"},\"cwd\":\"$sandbox\"}" empty
check_pre_tool_use main-git-add beforeShellExecution \
  "{\"tool_name\":\"Bash\",\"tool_input\":{\"command\":\"git add AGENTS.md\"},\"cwd\":\"$sandbox\"}" deny
patch='*** Begin Patch\n*** Update File: AGENTS.md\n@@\n-old\n+new\n*** End Patch'
check_pre_tool_use worktree-patch preToolUse \
  "{\"tool_name\":\"apply_patch\",\"tool_input\":{\"command\":\"$patch\"},\"cwd\":\"$sandbox/.worktrees/wt-smoke\"}" empty
check_pre_tool_use main-patch preToolUse \
  "{\"tool_name\":\"apply_patch\",\"tool_input\":{\"command\":\"$patch\"},\"cwd\":\"$sandbox\"}" deny
check_pre_tool_use invalid-json preToolUse '{' empty
PATH=/nonexistent check_pre_tool_use no-python preToolUse '{}' empty

echo "STDIN SMOKE PASSED"

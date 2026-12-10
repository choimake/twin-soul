#!/usr/bin/env bash
# skills/ を APM で .claude/skills/ と .agents/skills/ に展開する。
#
# このリポジトリの apm.yml には依存の宣言が無いので、ここで `apm install` を打っても
# 何も展開されない。自分自身を依存に書くと、APM がコピーを入れ子にし続けて失敗する。
# そのため、一時ディレクトリに置いた写しを依存に持つ apm.yml を作り、展開先だけを
# このリポジトリに向ける。
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tmp="$(mktemp -d)"
# lockfile は一時ディレクトリのパスを指すので残さない。
trap 'rm -rf "$tmp" "$root/apm.lock.yaml"' EXIT

mkdir "$tmp/twin-soul" "$tmp/consumer"
cp -R "$root/apm.yml" "$root/skills" "$root/rules" "$tmp/twin-soul/"
cat > "$tmp/consumer/apm.yml" <<EOF
name: sync-skills
version: 1.0.0
dependencies:
  apm:
    - $tmp/twin-soul
EOF

# 消した skill のコピーが残らないように、展開先を空にしてから入れる。
rm -rf "$root/.claude/skills" "$root/.agents/skills"
cd "$tmp/consumer"
apm install --target cursor,claude --root "$root" --no-policy

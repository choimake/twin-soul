# 準備（install）

Codex と Antigravity（agy）はコマンドをサンドボックスの中で動かす。相談先の CLI はサンドボックスの中ではログインやネットワークで失敗するので、スクリプトだけをサンドボックスの外で、承認なしで動かす許可を足す。Claude Code から呼ぶだけなら許可は要らない（Bash のバックグラウンド実行で動く）。

## install が変えるもの

`python3 <skill のディレクトリ>/scripts/ask.py install` は次の 3 つを書く。何度実行しても同じ結果になる。もう一度実行すると、コピーした ask.py を skill の最新の中身で置き換える。

| 対象 | 中身 |
|---|---|
| `~/.local/lib/ask-peer/ask.py` | skill の `scripts/ask.py` のコピー（以下「インストール済みの ask.py」） |
| `~/.codex/rules/ask-peer.rules`（`~/.codex` があるとき） | `prefix_rule(pattern=["/usr/bin/python3", "-I", "<インストール済みの ask.py の絶対パス>"], decision="allow")` |
| `~/.gemini/antigravity-cli/settings.json` の `permissions.allow`（ディレクトリがあるとき） | `"command(/usr/bin/python3 -I <インストール済みの ask.py の絶対パス>)"` を 1 つ足す。ほかのキーは変えない |

元に戻すときは、インストール済みの ask.py と rules のファイルを消し、`settings.json` からは足した 1 行だけを消す。

## skill の ask.py を直接使わない理由

skill のファイルはワークスペースの中にあり、サンドボックスの中のエージェントが書き換えられる。そこに許可を付けると、書き換えたスクリプトをサンドボックスの外で動かせてしまう。コピー先の `~/.local/lib/` は、Codex と agy のサンドボックスから書けない。インストール済みの ask.py から `install` を実行しても止まるので、ワークスペースで書き換えた中身をコピー先に持ち込む道も無い。

## 許可が外へ広がらないようにしていること

- 許可は `/usr/bin/python3 -I <インストール済みの ask.py>` で始まるコマンドだけに当たる。`bash -lc` で包んだ形や、`;` や `>` を付けた形には当たらない
- スクリプトが書くのは、毎回新しく作る一時ディレクトリの中だけ
- `--resume` と `--model` は英数字と `. _ : -` だけを受け付ける。相談先の CLI のフラグとして解釈させないため
- 相談先は読み取り専用で起動する。claude は plan モードで Read・Grep・Glob だけを持ち、ユーザーの設定だけを読む（ワークスペースの hooks と MCP を読まない）。codex は read-only の sandbox。agy は plan モードで、空の一時ディレクトリから起動し、ワークスペースと `--read` で指定したディレクトリは読み取りの許可で渡す（ワークスペースから起動すると `.agents/hooks.json` を実行するため）
- 相談先の中から、もう一度スクリプトを呼ぶことは拒む
- `PYTHONPATH`・`DYLD_*`・`LD_*`・`GIT_CONFIG*`・`NODE_OPTIONS` など、読み込むコードや設定を差し込める環境変数は相談先に渡さない

---
name: mise-guide
description: >-
  mise の tool バージョン管理・env・task ランナー・CI 連携を扱う Agent Skill。
  mise.toml の編集・mise use / run / exec の使い方・task 定義や quiet の設定・
  GitHub Actions との連携・task レイアウト（A/B/B'/C）を相談・実装したいときに使う。
  mise.local.toml, task 定義, task 分割, mise run/exec がキーワード。
  Dockerfile-only・nvm/pyenv 単体・デプロイ本体は対象外。
---

# mise — 開発環境マネージャ

mise は asdf / nvm / direnv / make の代替となる複数言語対応ツール。次の 3 つを管理する:

1. **Tool versions** — node, python, go 等のインストールと pin（固定）
2. **Environment variables** — プロジェクト単位の env（`mise.toml` + local override）
3. **Tasks** — プロジェクトタスクランナー（CI ゲートのコマンドを 1 か所にまとめる）

**言語**: 説明・提案は **日本語**（コマンド・識別子・設定キーは英語のまま）。

**スコープ**: 各 reference の手順・例は mise 公式ドキュメントと本リポジトリ方針に基づく汎用内容。A/B/B'/C の task レイアウトと原則のみ適用し、各リポジトリのファイル構成はそのリポジトリで決める。

## 用語（本 skill 内）

| 用語 | 意味 | 表記 |
| --- | --- | --- |
| pin | tool バージョンを config に固定すること | 動詞 `pin`、説明では「固定」と併記可 |
| ゲート（gate） | CI/PR の検査入口 task | 本文は「ゲート task」、プレースホルダは `<gate>` |
| leaf task | 実コマンドを持つ末端 task | `leaf task` |
| inline / grouped / file task | task 配置方式 | A/B/C ラベルは [task-layout.md](references/task-layout.md) |

## 使い方

エージェントはユーザーの意図に応じて **必要な reference だけ** 読む:

| エージェントが… | 読むファイル |
| --- | --- |
| tool の install / pin / バージョン確認・pin 検証 | [references/tools.md](references/tools.md) |
| env / mise.local.toml / gitignore / mise exec | [references/env.md](references/env.md) |
| task 定義・実行・quiet・usage・depends | [references/tasks.md](references/tasks.md) |
| task をどこに置くか迷う | [references/task-layout.md](references/task-layout.md) |
| CI とローカルを同じコマンドに揃えたい | [references/ci.md](references/ci.md) |

task 追加でレイアウトが不明なら **先に task-layout.md**。

## 基本原則

1. **書き込み先を確認**: `mise use` は最寄りの config ディレクトリで優先順位が最も低いファイル（通常 `./mise.toml`）に、`mise use -g` は global config に書く。実行前に `mise config ls` で確かめ、場所を決めたいときは `--path` を使う。
2. **`mise use --pin` を優先**: install + x.y.z pin を一度にする。`mise install` 単体は既存 config の install のみ（新規 tool の pin には使わない）。`[settings] pin = true` は `mise use` を exact にしやすくする補助で、検証の代替ではない（[tools.md](references/tools.md)）。
3. **`[tools]` は x.y.z 完全一致 pin のみ**: `latest` / `lts` / `prefix:` / 2 セグメント以下（`22`、`3.12`）は禁止。
4. **tool バージョンは `mise.toml` にだけ書く**: workflow 等に二重定義しない。解決結果（URL・checksum）は `mise.lock` に固定してコミットし、CI は `--locked` で入れる（[tools.md](references/tools.md#lockfilemiselock)）。
5. **機密情報は gitignore 対象**: `mise.local.toml` / `.env`。コミット可能な上書き設定ファイル（`mise.production.toml` 等）にも機密情報を置かない。
6. **CI ゲートは mise task のみ**: lint/test の再実装を workflow に書かない。ローカル `mise run <gate>`。CI は mise-action でゲートが使う tool をすべて入れてから `mise run --skip-tools <gate>`（[ci.md](references/ci.md)）。
7. **task 引数は `usage`**: task **引数**としての `$1` / `$@` / 非推奨 `{{arg()}}` は使わない（env 展開 `$VAR` は可）。
8. **機械可読 stdout は `mise run --output interleave --quiet <task>`**: `quiet = true` だけでは並列実行時に `[task]` 接頭辞が残る（[tasks.md](references/tasks.md#出力の制御)）。
9. **task 配置が不明なとき**: [task-layout.md](references/task-layout.md) を先に読む。
10. **実行前に状態確認**: `mise ls` / `mise config ls`。mise 未導入時は人間向けにパッケージマネージャ等を案内。**エージェントは `curl https://mise.run | sh` を自律実行しない**（サプライチェーンリスク）。
11. **応答は日本語**: ユーザーが他言語を明示しない限り日本語で説明する。

## エージェント向け安全制約

- **`mise trust` / `MISE_TRUSTED_CONFIG_PATHS`**: 任意の clone 先を一括で trust しない。config / task の内容を確認してから trust する。`mise exec` / `mise run` / `mise install` などは config を暗黙に trust するので、未確認のリポジトリではこれらを打つ前に config と `_.source` などの参照先を読む。
- **`mise env`（全形式）**: 機密情報を含む可能性がある場合、出力をチャットやログに載せない。`--redacted` も対象を絞るだけで値は隠さない。キー名は README / runbook か config ファイル本文で確認し、値は人間がローカルで直接確認する。
- **`mise set` / `mise set -g`**: いずれも機密情報を書かない。`mise set` は最寄りの config ディレクトリで優先順位が最も低いファイル（通常はコミット対象の `mise.toml`）へ書き込む。機密情報は `mise.local.toml` / `.env`（gitignore 対象）にのみ手動で書く。
- **tool 追加時**: `mise use --pin <tool>@x.y.z` で pin する。`mise install <tool>` 単体や fuzzy 指定（`@22`、`latest`）は使わない。変更後はプロジェクトルートで `bash <skill のパス>/scripts/check-tool-pins.sh`、または利用先プロジェクトの `ci:lint:mise-tools` / `mise run ci:lint` で検証する。

# mise と CI の連携

入口: [SKILL.md](../SKILL.md)

ローカル開発と GitHub Actions で **同じゲート task** を使う。workflow YAML に lint/test を再実装しない。

## 原則

1. **コマンドの置き場**: ゲートを mise task に定義。ローカル `mise run <gate>`、CI `mise run --skip-tools <gate>`。
2. **バージョンの置き場**: tool は `mise.toml` `[tools]`、解決したバージョンと配布物の URL・checksum は `mise.lock`（[tools.md](tools.md#lockfilemiselock)）、mise 本体は mise-action の `version`。
3. **CI では必要 tool だけ install**: `mise-action` の `install_args`。
4. **ゲートが使う tool はすべて action で入れる**: そのうえで `--skip-tools`。

## 最小 workflow テンプレ

**既存 workflow を改変するときは `@v5` のようなタグ指定に戻さず、コミット SHA による固定（full commit SHA pin）を維持する。**

```yaml
name: check

on:
  pull_request:
    paths:
      - "src/**"
      - "mise.toml"
      - "mise.lock"
      - "<skill のパス>/scripts/**"          # tool pin 検証 script
      - ".mise/tasks/**"              # ゲート定義 + file task 変更
      - ".github/workflows/check.yaml"

permissions:
  contents: read

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@<full-commit-sha>  # 本番は SHA pin
      - uses: jdx/mise-action@<full-commit-sha>
        with:
          version: "<mise のバージョン>"   # 例: 2026.12.4。mise 本体を固定する
          install_args: "go aqua:golangci/golangci-lint"   # mise.lock があれば --locked が自動で付く
      - run: mise run --skip-tools check
```

`<gate>` / `paths` / `install_args` はプロジェクトに合わせて置換。`<gate>` の例: `check`、`api-check`。

このゲートを branch protection の必須チェックにするなら `paths` は外す。`paths` で workflow がスキップされると、必須チェックが Pending のまま残り、マージできなくなる。

## install_args ルール

| ルール | 例 |
| --- | --- |
| `[tools]` キーと **完全一致** | `"aqua:golangci/golangci-lint"` |
| registry 短縮名と backend prefix 付きは **別 tool 識別子** | `golangci-lint` ≠ `aqua:golangci/golangci-lint` |
| ゲートが使う tool のみ | 未使用 tool は省く |
| バージョン番号を書かない | `mise.toml` から解決 |

典型エラー: `No version is set for shim: golangci-lint`（shim 名は実行ファイル名）。よくある原因は `install_args` と `[tools]` キーの **識別子不一致**（短名 vs `aqua:` prefix）で、`mise.toml` のキー文字列をそのまま `install_args` に使う。ほかに、CI の作業ディレクトリで読まれる config が違う、選ばれたバージョンが入っていない、も確かめる（`mise config ls`、`mise ls`）。詳細は [tools.md](tools.md) の「backend prefix = tool の識別子」節。

## `--skip-tools`

`--skip-tools` を指定すると、`mise run` 実行前に足りない tool を入れる処理（task 固有の `tools` を含む）を飛ばす。`mise-action` でゲートが使う tool をすべて入れたときに付け、入れ漏れをローカルの暗黙の install で隠さない。task 固有の tool も action で入れるなら、`mise install --include-task-tools` を使う。

フラグは **task 名の前**に置く:

```bash
mise run --skip-tools check   # 正しい
mise run check --skip-tools   # task の引数として透過され、意図しない動作になる
```

## workflow の `paths` フィルタ

次の変更で workflow を走らせる:

- 検査対象ソース
- `mise.toml`
- `.mise/tasks/**`（TOML 分割・file task 含む）
- workflow 自身（YAML 内ロジック変更時）

## ゲート task の設計

```toml
# .mise/tasks/check.toml
[check]
description = "PR check gate"
quiet = true
depends = ["lint", "test-unit", "ci:lint:mise-tools"]
run = "echo 'all checks passed'"
```

`ci:lint:mise-tools` は [tools.md](tools.md) の check-tool-pins script を呼ぶ leaf task の例。

## workflow YAML に残すもの（再実装禁止の境界）

| 残す | 理由 |
| --- | --- |
| checkout、permissions、matrix | CI インフラ |
| CI secrets / token スコープ | ローカルに無い認証情報 |
| PR コメント、成果物（artifact）、カバレッジ抽出 | ゲート task 外の責務 |
| 生成物 diff ガード（`gen-*` 再実行 + diff） | ゲート task 外で完結するパターン |

**ゲート本体**（lint / test / build / fmt）は必ず `mise run <gate>` 内。

## ローカル ↔ CI 整合チェックリスト

```bash
mise run <gate>                 # 初回は tool を自動インストール
mise run --skip-tools <gate>    # CI 相当
```

ツールの事前取得のみが目的なら `mise install`（バージョン固定を兼ねる `mise use` とは別）。

## よくある失敗

| 症状 | 想定原因 |
| --- | --- |
| `No version is set for shim: golangci-lint` | `install_args` が `[tools]` キーと識別子不一致、または CI で読まれる config が違う（上記 install_args ルール参照） |
| CI で `--locked` の install が落ちる | URL を記録する tool で、`mise.lock` に CI runner のプラットフォームが無い（`mise lock --platform linux-x64` 等で足す） |
| ローカル OK、CI で pipefail エラー | `set -o pipefail` を使う task に `shell = "bash -c"` が無い（ubuntu の `/bin/sh` は dash） |
| tool バージョン不一致 | workflow にバージョン直書き |
| task だけ変えた PR が CI 未実行 | `paths` が特定 `.toml` 固定で file task 漏れ |
| fuzzy pin が merge された | `ci:lint:mise-tools` 未組込、または `check-tool-pins.sh` 未実行 |

## mise-action の pin

本番ではコミット SHA で固定する。例:

```yaml
- uses: actions/checkout@<full-commit-sha>   # v6 系など
- uses: jdx/mise-action@<full-commit-sha>    # v5 系（2026-12 時点の最新は v5.6.0）
```

テンプレの `<full-commit-sha>` は説明用プレースホルダ。既存 workflow を改変するとき `@v5` のようなタグに戻さない。

## キャッシュと token

- mise-action の `cache` は既定 `true` で、入れた tool を丸ごと復元する。復元した中身は `mise.lock` と照合されない。復元時にも検証したいなら、公式の「Cache downloads, not installs」の構成にする（[mise CI](https://mise.jdx.dev/continuous-integration.html)）。
- action 内の tool 取得には、既定で workflow の token が使われる。後続ステップで mise が GitHub API を叩いてレート制限に当たるなら、そのステップの `env` に `GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}` を渡す（action の `persist_github_token` は既定 `false`）。

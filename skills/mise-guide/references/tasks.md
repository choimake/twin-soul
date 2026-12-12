# Task ランナー

入口: [SKILL.md](../SKILL.md)

mise には make / npm scripts の代替となる task ランナーが組み込まれている。

**配置が不明なら** 先に [task-layout.md](task-layout.md)（A/B/B'/C）を読む。

## task キー記法（最重要）

| 置き場所 | 正しい記法 | 誤り |
| --- | --- | --- |
| ルート `mise.toml`（inline） | `[tasks.build]` | `[build]` |
| `.mise/tasks/*.toml`（includes 先） | `[api-check]` | `[tasks.api-check]` |

includes 先 TOML は `[tasks.]` プレフィックス **禁止**。mise 公式: included ファイルは `[tasks]` セクション相当のフラット形式。

## task の定義

### ルート mise.toml に inline

```toml
# ルート mise.toml（inline）— [tasks.] プレフィックス必須
[tasks.build]
run = "npm run build"
description = "Build the project"

[tasks.dev]
run = "npm run dev"
depends = ["build"]
description = "Start dev server"
```

### includes で TOML を分割

```toml
# ルート mise.toml
[task_config]
includes = [".mise/tasks/*.toml"]
```

```toml
# .mise/tasks/check.toml（includes 先）— [tasks.] なし
[lint-all]
description = "Run all linters"
quiet = true
run = "npm run lint"
```

### task オプション（ルート mise.toml / inline の例）

```toml
# ルート mise.toml（inline）— includes 先は [tasks.] プレフィックス禁止（上表参照）
[tasks.deploy]
run = "deploy.sh"
description = "Deploy to production"
depends = ["build", "test"]       # 先に実行（build と test は並列。順序が要るなら test 側に depends）。env は渡らない（下記 footgun）
env = { NODE_ENV = "production" } # この task の run のみ。子 depends には継承されない
dir = "{{cwd}}"
sources = ["src/**/*", "package.json", "package-lock.json"]  # 出力が sources より新しければ実行を省く（--force で強制）
outputs = ["dist/**/*"]
quiet = false
```

### depends と env の落とし穴

```toml
# .mise/tasks/footgun.toml（includes 先）— 親の env は子に継承されない
[parent]
env = { PROJECT_ID = "x" }
depends = ["child"]
run = "echo ok"

[child]
run = 'echo "$PROJECT_ID"'   # 空 — parent の env は継承されない
```

子 task が env を必要とする場合は `mise.local.toml`、共有 `[env]`、または structured `depends` の `env` キーで明示する。

```toml
# structured depends で env を明示する例
[parent]
depends = [{ task = "child", env = { PROJECT_ID = "x" } }]
run = "echo ok"
```

### file task（実行可能スクリプト形式）

```bash
#!/usr/bin/env bash
#MISE description="Build the project"
#MISE depends=["lint"]
#MISE quiet=true

set -euo pipefail
npm run build
```

Linux / macOS では `chmod +x` 必須（Windows は拡張子かシバンで判定）。既定の `.mise/tasks/` なら自動で検出される。`task_config.includes` を設定している場合は、そのスクリプト（ディレクトリ・パス・glob のどれか）を includes に入れないと検出されない（[task-layout.md](task-layout.md)）。

## task の実行

```bash
mise run build
mise run build ::: test        # 複数 task は ::: で区切る（mise run build test だと test が build の引数になる）
mise tasks ls
mise tasks info build
```

## task 引数（`usage` フィールド）

task **引数**としての `$1` / `$@` / 非推奨 `{{arg()}}` は使わない。env 展開 `$VAR` / `${VAR:?}` は可。

```toml
# includes 先の例
[deploy]
description = "Deploy to environment"
usage = '''
arg "<env>" help="Target environment" {
  choices "dev" "staging" "prod"
}
'''
run = '''
set -eu
./scripts/deploy.sh "${usage_env?}"
'''
```

file task では `#USAGE` 行で書く:

```bash
#!/usr/bin/env bash
#MISE description="Deploy to environment"
#USAGE arg "<env>" help="Target environment" {
#USAGE   choices "dev" "staging" "prod"
#USAGE }
set -euo pipefail
./scripts/deploy.sh "${usage_env?}"
```

`$1` / `$@` を使わないのは mise の制約ではなく、検証・ヘルプ・補完付きの引数にそろえるための本 skill の方針。

## 出力の制御

`quiet = true` は mise のコマンド表示（`[task] $ ...` 行）を消す。**`run` 内の `echo` はそのまま出る。** ただし depends を並列に走らせる既定の `prefix` 出力では、各行の `[task]` 接頭辞は残る。

| 場面 | 指定 |
| --- | --- |
| stdout をパースする（JSON など） | `mise run --output interleave --quiet <task>`。stdout に書く task は 1 つにする（interleave は複数 task の出力が混ざる） |
| CI ゲート | task に `quiet = true`。成功は 1 行、失敗した task だけ出力全体を見たいなら `--output summary` |
| dev / 対話 task | 任意 |

`--output silent` は task 自身の出力も消す（エラーだけ残る）。CI デバッグでは使わない。

## 集約 / ゲート task

```toml
# .mise/tasks/check.toml
[lint-fast]
description = "Fast lint"
quiet = true
run = "ruff check ."

[test-unit]
description = "Unit tests"
quiet = true
run = "pytest -m 'not integration'"

[check]
description = "CI gate"
quiet = true
depends = ["lint-fast", "test-unit"]
run = "echo 'all checks passed'"
```

`depends` の中身は並列に走る。並び順は実行順ではない。順序が要るなら、後に走る task 側に `depends` を書く。本体のあとに必ず走らせる後片付けは `depends_post`、同じ実行に入っている task の完了を待つだけなら `wait_for`。

leaf task（末端 task）にコマンド本体を置き、ゲート task は薄く保つ。ローカル `mise run check`、CI `mise run --skip-tools check`（[ci.md](ci.md)）。

## CI 向け shell 設定（CI ゲート task に限定）

GitHub Actions `ubuntu-latest` の `/bin/sh` は `dash` で `pipefail` が無い。**CI ゲート task**（`.mise/tasks/check.toml` 系）でのみ:

```toml
# .mise/tasks/check.toml（includes 先）
[api-check]
description = "Static analysis + tests"
quiet = true
shell = "bash -c"
run = """
set -euo pipefail
cd api
diff=$(gofmt -l .)
if [ -n "$diff" ]; then echo "$diff"; exit 1; fi
go test ./...
"""
```

ローカル専用 task（deploy / e2e 等）で macOS 既定 `sh` のまま動作するなら `shell` は省略してよい。bash 固有の記法が要るなら、`#!/usr/bin/env bash` 付きの file task にする（`chmod +x` と includes の条件は上記「file task（実行可能スクリプト形式）」）。

## `$MISE_PROJECT_ROOT`

`dir` で cwd を移す task では、task を定義したプロジェクトのルート（git のルートではない。monorepo ではサブプロジェクト）を `$MISE_PROJECT_ROOT` で参照する:

```toml
[gen-docs]
description = "Generate docs from tests"
quiet = true
dir = "packages/lib"
run = 'python3 -m pytest . --collect-only --out="$MISE_PROJECT_ROOT/docs/generated.md"'
```

## 必須 env ガード

```toml
run = """
: "${PROJECT_ID:?PROJECT_ID が未設定 — mise.local.toml [env] に設定してください}"
gcloud config set project "$PROJECT_ID"
"""
```

## env 依存コマンドは task 化する

env 依存、または AI が環境制約で実行できないコマンドは、**その場のワンライナー案内で済ませない**。再利用可能な **mise task** として定義し、ユーザーは `mise run <task>` で実行する。

### 判断基準

| 状況 | 対応 |
| --- | --- |
| 必須 env（`PROJECT_ID` 等）が無いと失敗する | task 化 + `:?` ガード |
| AI sandbox / fence で実行不可（docker compose、ADC 等） | task 化 + 手順は task description |
| 一度きりの調査 | 例外としてワンライナー可（恒久化しない） |

### file task テンプレ（推奨）

```bash
#!/usr/bin/env bash
#MISE description="Run migration against configured database"
#MISE quiet=true

set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
: "${DATABASE_URL:?DATABASE_URL が未設定 — mise.local.toml [env] に設定してください}"
./scripts/migrate.sh
```

- `set -euo pipefail`
- リポジトリ root へ `cd "$(git rev-parse --show-toplevel)"`
- 必須 env は `${VAR:?メッセージ}`

## 権限・副作用が異なる操作を混ぜない

**1 task = 1 責務**。実行権限や副作用が異なる操作を同じ task に入れない。

| 分離例 | 理由 |
| --- | --- |
| `bootstrap` と `migration` | bootstrap は初回のみ、migration は繰り返し。失敗時の復旧が異なる |
| 読み取り検証と破壊的 apply | 参照系と更新系の境界 |
| ローカル専用と CI ゲート | 必要 env・権限が異なる |

混在が必要に見えたら、薄いゲート task が leaf task を `depends` でまとめる（順序が要る leaf 同士は leaf 側に `depends` を書く）。

## ベストプラクティス

1. **`depends`** で順序を表現する。
2. **`sources` / `outputs`** で、出力が最新の build 系を省く（lockfile や設定ファイルも `sources` に入れる）。
3. **長いスクリプトは file task**（includes を設定しているならディレクトリを入れる）。
4. **全 task に `description`** を付ける。
5. **引数は `usage`**（task 引数の `$1` / `$@` 禁止）。
6. **CI ゲートに `quiet = true`**。機械可読出力は `--output interleave --quiet`。
7. **`shell = "bash -c"`** は CI ゲート task に限定。
8. **対話 task は `interactive = true`**（task が走る間ずっと端末を占有する。`raw = true` はコマンドごと）。どちらも出力の秘匿値マスクが効かない。

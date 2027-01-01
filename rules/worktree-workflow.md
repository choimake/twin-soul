# Worktree ワークフロー

## 目的

変更作業を main checkout から隔離し、調査・plan と実装を混ぜない。

## 背景

main ブランチ上で直接作業すると、調査中の変更と実装中の変更が混ざり、クリーンな状態を保てない。worktree を使えば main を司令塔（調査・plan 作成）として保ちつつ、変更作業を隔離できる。

ドキュメントだけの推奨では読まれず破られる。twin-soul では hook で、許可か拒否かではっきり分かれる禁止を止める。

## 基本ルール

twin-soul では必須。

- コード・インフラ・ドキュメントを問わず、変更作業は `.worktrees/` の git worktree で進める
- **1 worktree = 1 ブランチ = 1 PR**
- **main checkout では編集しない**

main でよいもの:

- 調査と読み取り
- plan 作成（`.cursor/plans/`）
- `memory/` への作業記録
- そのほか、gitignore 済みで git が管理しないファイルの編集（個人用の指示を書く `AGENTS.local.md` と `CLAUDE.local.md` など）。ただし skill の展開先（`.agents/skills/`、`.claude/skills/`）は直接編集せず、`skills/` を直して同期する
- `git worktree add|list|prune|remove`

## ディレクトリ配置

リポジトリ内の `.worktrees/` に置く（`.gitignore` で除外する）。

```
.worktrees/
  wt-feat-add-auth/
  wt-docs-update-readme/
```

Cursor 標準の `/worktree`（`~/.cursor/worktrees`）は標準の手順にしない。配置先が違い、Cursor の自動 cleanup 対象にもなり得る。隔離だけなら使ってよいが、このリポジトリで決めた置き場は `.worktrees/` である。

## ブランチ命名

```
<scope>/<short-name>
```

| scope      | 用途             |
| ---------- | ---------------- |
| `feat`     | 新機能           |
| `fix`      | バグ修正         |
| `docs`     | ドキュメント     |
| `bump`     | バージョン更新   |
| `refactor` | リファクタリング |

`short-name` はケバブケース、3-5 語。

## 手順

### 作成

```bash
git worktree add .worktrees/wt-<name> -b <scope>/<short-name>
```

### PR 作成準備

```bash
cd .worktrees/wt-<name>
git add <files>
git commit -m "<scope>: 説明"
mise run ci:lint:gitleaks
```

検査に成功した場合だけ push する。

```bash
git push -u origin <scope>/<short-name>
```

commit と、作業ブランチへの push は確認なしでよい。CI 失敗時の修正コミットも同じ。commit の後、push の前に `mise run ci:lint:gitleaks` を必ず通す。公開した内容は取り消しきれないため。通らなければ push せず、ユーザーに報告する。

push したら、Agent が確認なしで `gh pr create` を実行する。作成後は `gh pr view` で実在を確かめてから報告する。ユーザーが push や PR 作成を止めているときや、下書きだけを求めているときは行わない。判断理由は `decisions/0015-allow-agent-push-pr-create-and-merge-without-confirmation.md` を参照する。

### PR 作成後の CI 確認（必須）

CI は main への push と main 向け PR で走り、feature ブランチへの push だけでは走らない。PR を作成したら、CI が通ることを確認する。

1. `gh run list --branch <scope>/<short-name> --limit 1` で run ID を調べ、`gh run watch <run-id> --exit-status` で CI 完了を待つ。`gh run watch` と `gh run view` は、run ID を省くと対話端末以外ではエラーになる
2. CI が失敗した場合:
   - `gh run view <run-id> --log-failed` でログを確認し原因を特定
   - 修正コミットを push
   - 新しい run の ID で再度 `gh run watch <run-id> --exit-status` を実行して確認
   - **最大 3 回**まで修正ループを繰り返す
3. 3 回修正しても解決しない場合はユーザーに報告して判断を仰ぐ
4. すべて合格したら「マージ」へ進む

### マージ

自分が作った PR の CI がすべて通ったら、Agent が確認なしで squash merge する。

```bash
gh pr merge <PR 番号> --squash --match-head-commit <CI が通った commit の SHA>
gh pr view <PR 番号> --json state,mergeCommit
```

- `--admin` は使わない。マージできないときは理由をユーザーに報告する
- ユーザーがマージを止めているときや、レビューを待つよう言われているときは行わない
- `state` が `MERGED` だと確かめてから報告する。リモートブランチは GitHub の設定で自動で消える

判断理由は `decisions/0015-allow-agent-push-pr-create-and-merge-without-confirmation.md` を参照する。

### マージ後の片付け

```bash
cd <root-path>
git pull origin main
git remote prune origin
```

Codex はここまで。worktree とローカルブランチの削除は行わず、残した名前を伝える。

手元のターミナルで片付けるときは、対象の PR がマージ済みで、`headRefOid` が手元のブランチの先端と一致するか確かめる。未コミットの変更や残したい未追跡・無視ファイルがあれば残す。

```bash
git worktree remove .worktrees/wt-<name>
```

削除に成功し、先端が変わっていない場合だけ `git branch -D <scope>/<short-name>` で消す。squash マージ後は `-d` だと断られることがある。

### 定期クリーンアップ

手元のターミナルで行う。

```bash
git worktree prune
git worktree list
```

## 並列作業の制約

- **並列上限**: 2 を推奨。3 は関心事が完全分離している場合のみ
- **高リスクファイルの同時編集を避ける**: CI 設定、ルートの設定ファイル、共通ドキュメント等
- **マージ後**: 他の worktree で `git rebase origin/main` を実行して追従

## Hook

twin-soul では必須。判定するのは [../scripts/hooks/guard-main-checkout.py](../scripts/hooks/guard-main-checkout.py)。

入口:

- Cursor: [../.cursor/hooks.json](../.cursor/hooks.json) の `preToolUse` と `beforeShellExecution`
- Claude Code: [../.claude/settings.json](../.claude/settings.json) の `PreToolUse`
- Codex: [../.codex/hooks.json](../.codex/hooks.json) の `PreToolUse`（`apply_patch` と `Bash`）。使う前に信頼の登録が要る（次の節）

### Codex での信頼の登録

Codex は、プロジェクトの信頼とは別に、hook も 1 つずつ信頼するまで動かさない。未信頼の hook は飛ばされ、編集も commit も通る。`codex exec` では警告も出ない（codex-cli 0.179.0 で確認）。

- 初回と、`.codex/hooks.json` の hook の定義が変わったあとは、main checkout で `codex` を起動し、`/hooks` で内容を確かめて信頼する
- 登録先は各自の `~/.codex/config.toml` なので、マシンごとに要る。worktree では main checkout 側の `.codex/hooks.json` が使われるので、worktree ごとの登録は要らない

仕様は公式ドキュメントの [Hooks](https://developers.openai.com/codex/hooks) を参照する。

### 判定の内容

拒否するもの:

- main checkout 上の、gitignore していないファイルへの Write / StrReplace / Delete（Claude 側は Edit / Write / MultiEdit）
- main 上の `git add` / `commit` / `push` / `rebase` / `merge`
- worktree セッションから親 checkout への漏れ書き
- twin-soul 以外で、一時ディレクトリの外にあるリポジトリへの編集と git 書き込み

許可するもの:

- gitignore 済みで、git が追跡していないファイルの編集（`git check-ignore` で判定する。`memory/`、`.cursor/plans/`、`AGENTS.local.md` など）。まだ `git add` していないだけの新しいファイルは拒否する。`.git/` の中も拒否する。
- 読み取り専用 git と `git worktree add|list|prune|remove`
- worktree 内での編集と git 書き込み
- 一時ディレクトリ（`/tmp`、`$TMPDIR`）の下にある使い捨てリポジトリでの編集と git 書き込み（`git -C <使い捨てリポジトリ>` を含む）。skill の動作確認に使う検証用リポジトリはここに作る

入力を読めないときや `python3` が無いときは、警告を出して処理を続ける。

Claude Code と Codex の `PreToolUse` には、拒否するときだけ `deny` と理由を返す。それ以外は標準出力を空にして終了コード 0 で終え、各製品の通常の権限確認に任せる。Cursor には `permission` で `allow` か `deny` を返す。

他の rule を hook に足すのは、例外がなく、許可か拒否かではっきり分かれ、ツール入力だけで判定でき、ドキュメントにしたあと繰り返して破られたときだけ。判断が要る本文は索引と `rules/` に残す。

ローカル Cursor CLI（`agent -p`）は IDE より hook が狭い。`beforeShellExecution` は確認済みの前提。`preToolUse` が飛ばない場合、Write 拒否は IDE 側で効く。判定ロジック自体は `python3 scripts/hooks/guard-main-checkout.py --self-test` で確認する。

## 残リスク

- `cat > file` や `tee` など、shell 経由のファイル書き込みは file hook を迂回する
- shell の判定は、コマンド中の最初の `git` と、`cd` する前の作業ディレクトリだけで行う。`cd <別の場所> && git commit` や、git を 2 つつないだコマンドは正しく判定できない
- Cursor 標準 worktree の自動 cleanup は manager 外の worktree も対象になり得る。`.worktrees/` を `~/.cursor/worktrees` と混ぜない

## ローカル確認

```bash
python3 scripts/hooks/guard-main-checkout.py --self-test
bash scripts/hooks/smoke-hook-stdin.sh
bash scripts/hooks/smoke-codex-cli.sh
bash scripts/hooks/smoke-cursor-cli.sh
```

`smoke-hook-stdin.sh` は各製品の入力例を hook に渡し、Cursor の許可・拒否と、Claude Code・Codex の無出力・拒否を確認する。認証は不要。

`smoke-codex-cli.sh` は `mktemp` した使い捨て repo で `codex exec` を回す。`codex login` が要る。CI には入れない。hook の信頼の確認を飛ばして判定だけを見るので、通っても、普段の checkout で hook が信頼済みとは限らない。

`smoke-cursor-cli.sh` は同じく使い捨て repo で `agent -p` を回す。`agent login` または `CURSOR_API_KEY` が要る。CI には入れない。

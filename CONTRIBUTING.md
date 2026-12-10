# 貢献ガイド

`twin-soul` は、AI エージェント用 `skill` と運用ルールを管理するリポジトリです。変更は小さく、レビューしやすく、`AGENTS.md` と `specs/document-boundaries.md` に書かれたドキュメント境界に沿って進めてください。

## 編集する場所

- `skill` は `skills/<skill-name>/` を編集する
- `.agents/skills/`、`.claude/skills/`、`.cursor/skills/` は APM 展開物として扱い、直接編集・コミットしない
- リポジトリ横断の方針は `AGENTS.md` またはトップレベルの `rules/` に置く
- `.cursor/rules/` や `.claude/rules/` は再導入しない。方針はトップレベルの `rules/` だけに置く
- 変更作業は `.worktrees/` の git worktree で進める。main checkout では編集しない（詳細は [`rules/worktree-workflow.md`](rules/worktree-workflow.md)）
- `.cursor/hooks.json`、`.claude/settings.json`、`.codex/hooks.json` が main 上の編集を止める。判定は `scripts/hooks/` にある
- 詳細仕様は `specs/`、判断履歴は `decisions/` に置く

## セットアップ

```bash
mise install
```

## 検証

プルリクエストを開く前に、ローカルで次を実行します。

```bash
mise run ci:lint
mise run ci:apm
```

手元のエージェントに今の `skills/` を使わせたいときは、展開済み `skill` のコピーを同期します。`apm install` だけでは展開されません。

```bash
mise run skills:sync
```

期待結果:

- [`mise.toml`](mise.toml) の `ci:lint` にある検査がすべて成功する
- APM の `skill` 同期（`mise run skills:sync` と同じ処理）と監査が成功する
- このリポジトリでは組織共通の APM 監査ポリシーを使わないため、`--no-policy` を指定する
- 生成された `skill` ディレクトリは `skills/` から再生成でき、Git 管理外のまま残る

## プルリクエストの期待値

- PR 本文は [`.github/pull_request_template.md`](.github/pull_request_template.md) に従う（詳細は [`rules/github-pr-workflow.md`](rules/github-pr-workflow.md)）
- なぜ変更が必要かを説明する
- 関連する仕様、判断記録、Issue があればリンクする
- 実行した検証コマンドを含める
- `skill` を利用する下流プロジェクトへの影響があるかを書く
- 機密情報、ローカル認証情報、`.env` ファイル、非公開プロジェクトのデータをコミットしない

## セキュリティ

脆弱性は `SECURITY.md` に従って報告してください。攻撃手順の詳細や機密情報を公開 Issue に書かないでください。

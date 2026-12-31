# twin-soul

`twin-soul` は、`choimake` が複数プロジェクトで使い回す AI エージェント用 skill の置き場所です。
外部のナレッジに加えて、過去の経験から生まれた少し独特な判断や手順も含めているため、`twin-soul`（双子の魂）と名付けました。

## なぜ使うか

- プロジェクトごとに同じ判断や手順を作り直さなくてよくなる
- AI 補助の作業手順を、個人の記憶ではなくリポジトリに残せる
- 利用先リポジトリのプロジェクト固有 skill を壊さずに、共通の skill だけを追加・更新できる

配布するのは `skills/` だけです。`rules/`、`specs/`、`decisions/` はこのリポジトリの運用に使うもので、導入しても利用先には入りません。

## はじめ方

[Microsoft APM（Agent Package Manager）](https://microsoft.github.io/apm/) の CLI で、利用先リポジトリに導入します。`twin-soul` を clone する必要はありません。

前提として、Git と APM CLI が必要です。この手順は APM CLI `1.0.2` で検証しています（2026-12 時点）。ほかの入れ方は [APM の公式手順](https://microsoft.github.io/apm/getting-started/installation/) を参照してください。

```bash
pipx install apm-cli==1.0.2
```

利用先リポジトリのルートで、使いたい skill を指定します。次は `universal-code-reviewer` を Cursor と Claude Code に入れる例です。

```bash
apm install choimake/twin-soul/skills/universal-code-reviewer#main --target cursor,claude
```

期待する結果:

- `.agents/skills/universal-code-reviewer/`（Cursor 向け）と `.claude/skills/universal-code-reviewer/`（Claude Code 向け）ができる
- `apm.yml` に依存が、`apm.lock.yaml` に導入した commit が記録される

`apm.yml` と `apm.lock.yaml` はコミットし、展開された skill はコミットしません。全 skill の一括導入、バージョンの固定、更新は [specs/installing-shared-skills.md](specs/installing-shared-skills.md) を参照してください。

## 利用できるスキル

初回の準備が要るものもあるので、使う前に各 skill の詳細を確認してください。

- **ask-peer**: 作業中に別のモデル（claude / codex / agy）へ相談し、結論をまとめる（[詳細](skills/ask-peer/SKILL.md)）
- **cloudflare-security-baseline**: Cloudflare 構築時の最低限のセキュリティ・コスト対策を確認する（[詳細](skills/cloudflare-security-baseline/SKILL.md)）
- **consensus-investigation**: 同じ調査を複数のサブエージェントに任せ、指摘に確度を付ける（[詳細](skills/consensus-investigation/SKILL.md)）
- **decision-records**: Decision Record（DR / ADR）を追加・更新する（[詳細](skills/decision-records/SKILL.md)）
- **eli5**: 前提知識ゼロでもわかるように説明する（[詳細](skills/eli5/SKILL.md)）
- **gap-analysis**: PRD と検証結果を突き合わせ、実現可否と根拠を表にする（[詳細](skills/gap-analysis/SKILL.md)）
- **gcp-security-baseline**: Google Cloud 構築時の最低限のセキュリティ・コスト対策を確認する（[詳細](skills/gcp-security-baseline/SKILL.md)）
- **gitignore**: `.gitignore` を作成・見直しする（[詳細](skills/gitignore/SKILL.md)）
- **legal-risk-check**: 機能の法的リスクを調べ、根拠と必要な対応を示す（[詳細](skills/legal-risk-check/SKILL.md)）
- **migrations-script**: 一度きりの移行スクリプト、データ修正、読むだけの本番集計を計画・作成・レビューする（[詳細](skills/migrations-script/SKILL.md)）
- **mise-guide**: mise のツール管理、環境変数、task、CI 連携を設定する（[詳細](skills/mise-guide/SKILL.md)）
- **pbi**: プロダクトバックログアイテム（PBI）を起案・レビューする（[詳細](skills/pbi/SKILL.md)）
- **readme**: README を作成・改稿・レビューする（[詳細](skills/readme/SKILL.md)）
- **requirements-definition**: 小規模プロダクトの要求定義を整理・レビューする（[詳細](skills/requirements-definition/SKILL.md)）
- **skill-creator**: Agent Skill を作成・改稿・分割する（[詳細](skills/skill-creator/SKILL.md)）
- **so-what**: 「課題、どう変わるか、どう嬉しいか」の 3 点で短く説明する（[詳細](skills/so-what/SKILL.md)）
- **tech-intro**: 知らない技術の入門教材を、図とクイズ付きの HTML で作る（[詳細](skills/tech-intro/SKILL.md)）
- **testcode**: テストコードを作成・改善・評価する（[詳細](skills/testcode/SKILL.md)）
- **tldr**: 長い情報を前提と要点に分けて短く伝える（[詳細](skills/tldr/SKILL.md)）
- **tradeoff**: 選んだ解決策のトレードオフを、選ばなかった案や選び直す条件とあわせて短く説明する（[詳細](skills/tradeoff/SKILL.md)）
- **universal-code-reviewer**: 汎用の観点でコードや PR をレビューする（[詳細](skills/universal-code-reviewer/SKILL.md)）
- **use-case-description**: ユーザーストーリーなどからユースケース記述を作る（[詳細](skills/use-case-description/SKILL.md)）
- **verification-loop**: 実装とレビューを別のサブエージェントに分け、合格まで修正を回す（[詳細](skills/verification-loop/SKILL.md)）
- **why**: 「なんで？」に、根拠を確かめて出典付きで答える（[詳細](skills/why/SKILL.md)）
- **worktree-cleaner**: マージ済みか close 済みの git worktree を片付ける（[詳細](skills/worktree-cleaner/SKILL.md)）

## 開発とサポート

文書、Issue、PR は原則として日本語で書きます。

- 開発の準備、検証、PR: [CONTRIBUTING.md](CONTRIBUTING.md)
- エージェント向けの方針と各ディレクトリの役割: [AGENTS.md](AGENTS.md)
- 脆弱性や機密情報漏えいの報告: [SECURITY.md](SECURITY.md)
- 行動規範: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- 利用条件: [LICENSE](LICENSE)

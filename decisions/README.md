# 判断記録

このディレクトリは、`twin-soul` の重要な判断理由と方針変更の履歴を判断記録（DR）として残す。

## 置くもの

- 複数の選択肢から選んだ理由
- 後から「なぜこうしたのか」と聞かれそうな判断
- 後戻りコストが高い方針変更
- `rules/` や `specs/` の意味を変える判断

## 置かないもの

- 現在の運用仕様そのもの（`specs/` に置く）
- 作業時に守るチェックリスト（`rules/` に置く）
- 日々の作業メモや未確定の仮説

## 更新ルール

- 採用済み DR の意味を直接書き換えない
- 方針が変わる場合は新しい DR を追加し、古い DR のステータスを `置き換え済み (日付)` にして、その下に `置き換え先: <新DR>` を足す。新しい DR の関連する DR には `置き換え元: <旧DR>` を書く
- 一部だけ変える場合は、古い DR の状態は変えずに `一部変更: <新DR>（変えた部分、日付）` を足し、新しい DR の関連する DR に `一部変更する DR: <旧DR>（変えた部分）` を書く
- 誤字修正、表現調整、リンク追加、補足追記など、意味が変わらない軽微修正だけ直接編集してよい

## 代表文書

- [0001-document-boundaries.md](0001-document-boundaries.md) - 文書境界の初期判断
- [0004-use-apm-for-shared-skill-distribution.md](0004-use-apm-for-shared-skill-distribution.md) - `skill` 配布基盤を APM に移した判断（現行の root Skill collection 導入は 0008 を参照）
- [0005-rules-and-specs-boundaries.md](0005-rules-and-specs-boundaries.md) - `rules/` と `specs/` の境界確定
- [0007-withdraw-local-gh-agent-write.md](0007-withdraw-local-gh-agent-write.md) - ローカルトークンでエージェントに GitHub 書き込み操作を任せる運用を撤回する判断（PR 作成とマージは 0015 で変更）
- [0008-use-root-skill-collection-for-apm-install.md](0008-use-root-skill-collection-for-apm-install.md) - APM の root Skill collection で全 skill を導入する判断
- [0009-use-memory-for-local-working-notes.md](0009-use-memory-for-local-working-notes.md) - エージェント作業のローカル記録を `memory/` に置く判断
- [0010-use-worktrees-and-hooks-for-isolated-changes.md](0010-use-worktrees-and-hooks-for-isolated-changes.md) - 変更作業を `.worktrees/` に隔離し hook で強制する判断
- [0012-require-decision-records-config-file.md](0012-require-decision-records-config-file.md) - `decision-records` skill は利用先のルートの `.decision-records.md` が無ければ動かない判断
- [0013-use-root-config-file-for-multi-model-debate.md](0013-use-root-config-file-for-multi-model-debate.md) - `multi-model-debate` skill の席とラウンド数の上限を利用先のルートの gitignore した `.multi-model-debate.md` に書く判断
- [0014-use-yaml-config-and-bundled-runner-for-multi-model-debate.md](0014-use-yaml-config-and-bundled-runner-for-multi-model-debate.md) - `multi-model-debate` の設定を YAML にし、議論役の呼び出しを同梱スクリプトで時間の上限付きにする判断
- [0015-allow-agent-push-pr-create-and-merge-without-confirmation.md](0015-allow-agent-push-pr-create-and-merge-without-confirmation.md) - 作業ブランチへの push、PR 作成、CI が通った PR のマージをエージェントが確認なしで行う判断
- [0016-allow-editing-gitignored-files-on-main-checkout.md](0016-allow-editing-gitignored-files-on-main-checkout.md) - gitignore 済みのファイルは main checkout で編集してよいとする判断
- [0017-reuse-verification-loop-agents.md](0017-reuse-verification-loop-agents.md) - 検証ループで役割ごとに担当を継続する判断
- [0018-count-independent-investigations.md](0018-count-independent-investigations.md) - 合議調査で根拠の補足と独立票の追加を分ける判断

DR を作るか迷う場合は [../rules/when-to-create-decision-records.md](../rules/when-to-create-decision-records.md) を参照する。

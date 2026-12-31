---
name: gitignore
description: >-
  `.gitignore` の新規作成、既存 `.gitignore` の見直し、GitHub 公式 `github/gitignore` からのテンプレート取得（`gitignore.io` 相当）、リポジトリからの template 自動推定、OS・言語・IDE ごとの ignore 項目整理を扱う。`github/gitignore` や `gitignore.io` のテンプレートで必要なものを集めたいときや、`mise` のように template がない tool の手書き ignore を足したいときに使う。project ルートの `.gitignore` 作成・見直しに限定し、`.gitattributes` や git hook 設定は対象外。
compatibility: Requires git and network access to github.com to fetch templates; falls back to the local cache when offline
---

# Gitignore

対象リポジトリのルートで、追跡するソースを隠さず、機密や生成物を誤って含めないようにする。既存の手書きルールと生成部分を区別する。

- レビューでは指定範囲を優先する。個別の行についてなら、何に一致し、何が残るかを答える。全体の見直しなら既存ファイルと必要な手掛かりから、不足や過剰な除外を調べる。
- 下書きでは [テンプレートの選び方](references/template-selection.md) に沿って、依頼者の指定、リポジトリの手掛かり、[自動推定](references/auto-detection.md) の順に候補を絞る。選定理由を伝え、取得には [補助スクリプト](references/helper-script.md) を使う。取得できない場合は候補と代替策を伝える。必要なら [手書きルール](references/custom-rules.md) を加える。
- [レビュー観点](references/rules/) で確かめ、問題があれば重要な順に伝える。下書きに重大な問題があれば同じ応答内で直して再確認する（最大 2 回）。レビューだけなら結論と根拠を簡潔に返す。下書きではそのまま使える本文案を返し、指摘がなければレビュー報告を省く。[レビュー例](assets/review-output-template.md) は必要なときだけ使う。
- 書き込みは依頼と保存先の指定があり、レビューで重大な指摘が残っていない場合だけ行う。[既存ファイルの更新方法](references/existing-gitignore.md) に従い、手書きルールが残ったか確認する。

指定がなければ既存ファイルはレビュー、新規は下書きにする。返し方の詳細は [出力モード](references/output-modes.md) を参照する。

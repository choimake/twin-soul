# 作業ブランチへの push、PR 作成、CI が通った PR のマージは、エージェントが確認なしで行う

## ステータス

採用済み (2026-12-20)

## 背景

`decisions/0011-allow-agent-pr-create-on-explicit-request.md` では、作業者が PR 作成を明示したときだけ、タイトルと本文の承認を取ったうえでエージェントが `gh pr create` を実行することにした。push も rule で毎回確認を取っていた。

実際には、変更を頼んだ作業者が、push と PR 作成のたびに OK と返すだけの往復が増えていた。作業者から、毎回の確認は要らない、CI が通ったらマージもしてよいという指摘があった。

PR は閉じれば取り消せ、main に入った変更も revert の PR で戻せる。一方、このリポジトリは公開しているので、一度 push した内容は、あとで消しても見られている可能性がある。

## 検討した選択肢

- 今のまま、push と PR 作成の前に毎回確認する
  - 良い点: 外に出る前に、人間が内容を見られる
  - 悪い点: 変更を頼むたびに往復が増える
  - 採用しなかった理由: 作業者は OK と返すだけになっていて、往復に見合わない
- push と PR 作成だけを確認なしにし、マージは人間が行う
  - 良い点: main に入る前に、人間が内容を見て止められる
  - 悪い点: CI が通った PR が、作業者の操作を待って止まる
  - 採用しなかった理由: 作業者が、CI が通ればマージしてよいと判断した
- push、PR 作成、CI が通った PR のマージを確認なしにし、push の前に機密情報の検査を通す
  - 良い点: 頼んだ変更が、main に入るところまで進む
  - 悪い点: 人間が見る前に、内容が公開され、main に入る

## 判断

作業ブランチへの push と `gh pr create`、CI が通った PR の squash merge は、エージェントが確認なしで行う。どれも後から戻せる操作で、往復を減らすほうを取るため。

- commit の後、push の前に、機密情報の検査（gitleaks）を必ず通す。公開した内容は取り消しきれないため。通らなければ push しない
- マージするのは、作業者に頼まれた変更のためにエージェントが作った PR だけにする。最新の commit で CI がすべて通っていることを確かめ、その commit を `--match-head-commit` で指定する。`--admin` は使わない
- 作業者が push、PR 作成、マージを止めているときや、下書きだけを求めているときは行わない
- 作成後とマージ後は、`gh pr view` などで PR の実在と状態を確かめてから報告する
- `gh` の認証は作業者の環境にあるものを使う。トークンの置き方はこのリポジトリで案内しない

次は変えない。

- main への直接の push はしない。force push は作業者の承認を取る
- Issue 作成・クローズ、リリース、ワークフロー、機密情報、ルールセット変更などの GitHub 書き込みは、人間が実行するか、分離された仕組みで扱う
- `.env.example` や README に GitHub 書き込み用トークンの設定例を置かない

## 影響

メリット:

- 変更を頼んでから main に入るまでの往復が減る

デメリット:

- gitleaks が見つけられない情報（非公開プロジェクトの名前など）は、人間が気づく前に公開されうる。PR テンプレートの公開リポジトリチェックリストで補う
- 書き込み権限付きのトークンがエージェントから読める弱さは残る。確認が無くなるぶん、誤操作やプロンプトインジェクションに人間が気づくのは main に入った後になりうる
- CI で見つからない間違いは、そのまま main に入る。見つけたら revert の PR で戻す

影響:

- `rules/worktree-workflow.md`、`rules/github-pr-workflow.md`、`rules/github-issue-workflow.md`、`rules/bash-safety.md` をこの判断に合わせる

## 関連する DR

- 置き換え元: [0011-allow-agent-pr-create-on-explicit-request.md](0011-allow-agent-pr-create-on-explicit-request.md)
- 一部変更する DR: [0007-withdraw-local-gh-agent-write.md](0007-withdraw-local-gh-agent-write.md)（PR 作成とマージの扱いのみ）
- 関連: [0010-use-worktrees-and-hooks-for-isolated-changes.md](0010-use-worktrees-and-hooks-for-isolated-changes.md)

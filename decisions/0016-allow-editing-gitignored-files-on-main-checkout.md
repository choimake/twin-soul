# gitignore 済みのファイルは、main checkout で編集してよい

## ステータス

採用済み (2026-12-23)

## 背景

`decisions/0010-use-worktrees-and-hooks-for-isolated-changes.md` では、main checkout で編集してよい場所を `memory/`、`.cursor/plans/`、`.worktrees/` 配下に限り、それ以外は hook で拒否することにした。

個人用のエージェント指示を `AGENTS.local.md` と `CLAUDE.local.md` に書こうとしたところ、エージェントが作れなかった。この 2 つは main checkout の直下に置くもので、commit もしない。worktree で編集して PR で入れる方法がないため、このままではエージェントに編集を任せられない。作業者から、バージョン管理外のファイルの編集は許可するという指示があった。

## 検討した選択肢

- 許可リストに `AGENTS.local.md` と `CLAUDE.local.md` を足す
  - 良い点: 許可する範囲が狭い
  - 悪い点: 個人用のファイルが増えるたびに、hook と文書を直すことになる
  - 採用しなかった理由: 作業者が、ファイル名ではなく、バージョン管理外かどうかで決めると判断した
- gitignore 済みのファイルをすべて許可する
  - 良い点: 基準が 1 つになり、許可リストの手入れが要らない
  - 悪い点: skill の展開先のように、直接編集してほしくない gitignore 済みのファイルも hook では止まらなくなる

## 判断

gitignore 済みで、git が追跡していないファイルは、main checkout で編集してよい。PR に載らず、worktree に分けても main に届ける方法がないため。

- hook は `git check-ignore` で判定し、許可する場所の一覧は持たない
- まだ `git add` していないだけの新しいファイルは、これから commit する変更なので拒否する
- `.git/` の中は拒否する
- Claude Code と Codex には、gitignore 済みのファイルの編集を hook から承認しない。`.env` や `mise.local.toml` も含まれるので、通常の権限確認に任せる

main で `git add` / `commit` / `push` をしないことと、追跡中のファイルを main で編集しないことは変えない。

## 影響

メリット:

- 個人用の指示や設定を、エージェントが main checkout で編集できる
- gitignore に足すだけで、hook の許可範囲も揃う

デメリット:

- `.agents/skills/` や `.claude/skills/` などの展開先の直接編集を、hook では止めなくなる。直接編集しない決まりは `rules/worktree-workflow.md` と PR テンプレートに残す

影響:

- `AGENTS.local.md` と `CLAUDE.local.md` を `.gitignore` に足す
- `AGENTS.md`、`rules/worktree-workflow.md`、`scripts/hooks/guard-main-checkout.py` をこの判断に合わせる

## 関連する DR

- 一部変更する DR: [0010-use-worktrees-and-hooks-for-isolated-changes.md](0010-use-worktrees-and-hooks-for-isolated-changes.md)（main checkout で編集してよいファイルの範囲のみ）
- 関連: [0009-use-memory-for-local-working-notes.md](0009-use-memory-for-local-working-notes.md)

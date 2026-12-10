---
name: worktree-cleaner
description: >-
  溜まった git worktree を PR の状態で仕分け、マージ済みか close 済みのものを、ローカルブランチごと消す。「worktree を片付けて」「いらない worktree を消して」「worktree が溜まってきた」のような依頼で使う。worktree の作成、リモートブランチの削除、worktree のないブランチの整理は対象外。
---

# worktree-cleaner

GitHub の PR の状態で、消す worktree を決める。消すものは下の表で決まるので、1 件ずつ確認を取らずに消す。一覧だけを頼まれたときは消さない。

## 仕分け

上から見て、最初に当てはまった行に従う。

| 状態 | 扱い |
|---|---|
| main の checkout、今いる worktree、lock された worktree | 残す |
| 未コミットの変更か未追跡ファイルがある | 残す |
| ブランチの PR に open か draft がある | 残す |
| HEAD が、マージ済みか close 済みの PR の `headRefOid` と同じ | 消す |
| それ以外（PR がない、PR にないコミットがある、ブランチがない、PR の状態を取れない） | 残す |

`headRefOid` まで見るのは、マージ後に足したコミットや、同じ名前を使い回したブランチを消さないため。squash マージでは `git branch --merged` に出ないので、マージ済みかどうかは PR で見る。

## 手順

1. `git worktree list --porcelain` で一覧を取る。
2. worktree ごとに、次の 2 つを見て仕分ける。
   - `git -C <path> status --porcelain`
   - `gh pr list --head <branch> --state all --json number,state,headRefOid`
3. 消すものを 1 つずつ消す。
   - `git worktree remove <path>`。`--force` は付けない。git が断ったら残し、理由を報告する。
   - worktree が消えたら `git branch -D <branch>`。squash マージや close の後は `-d` だと断られる。コミットは GitHub の PR に残っている。
4. `git worktree list` で、消えたことを確かめる。

## 報告

消したものは PR 番号と状態（マージ済み / close 済み）を、残したものは理由を、1 行ずつ書く。未コミットの変更や未追跡ファイルで残したものは、ファイル名か件数も書く。

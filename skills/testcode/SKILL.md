---
name: testcode
description: >-
  テストコードの新規作成、既存テストの追加・改善、生成済みテストの評価を扱う。ユニットテストを書きたい、既存テストや提案されたテストを見直したい、coverage や mutation testing、test smell の観点で弱い点を洗い出したいときに使う。
---

# Testcode

## 目的

Coverage は手段、品質は Mutation Testing・Assertion 強度・Test Smell で測る。Coverage 達成を目標と混同しない。

## 使う場面

- 新規ユニットテスト・テストケース作成時
- 既存テストの coverage・assertion・境界と例外の見直し時
- 生成済みテストの品質評価・採用判断時
- surviving mutant・弱い assertion・test smell 起点の追加ケース検討時

## 手順

1. 対象コード・対象テスト・言語・テストフレームワーク・保存先の有無を確認。曖昧なら `@path` や用途を確認。
2. `generate` / `evaluate` / `improve` を判定。未指定なら新規作成→`generate`、品質確認→`evaluate`、改善提案→`improve`。
3. 対象ファイルと判断に必要な最小限の関連コードだけ読む。公開 API・分岐・例外を押さえ、変更した仕様に関わる既存テストが何を確かめているかを先に見る。
4. 期待動作とケース一覧を整理してから本文に入る。正常系・境界値・異常系・外部依存・状態遷移を分ける。そのうえで、ケースごとに次を決める。
   - 既存テストが見逃す具体的な誤動作を1つ言えるケースだけ残す。言えないケースは足さない
   - 既存ケースへの入力や assertion の追加で足りるなら、それを使う。同じ振る舞いを確かめる場合に限る
   - 同じ誤動作を検出できる、いちばん小さい範囲で書く。関数を直接呼べるなら、子プロセス・CLI・DB・ネットワーク・ブラウザを通さない。通すのは、そのやりとり自体を検証するときだけ。既存テストが通していても倣わない
   - バグ修正では、修正を戻すと追加したテストが期待した assertion で落ち、修正後に通ることを実行して確かめる
5. モードごとに次を読んで進める。
   - `generate`: [references/test-generation.md](references/test-generation.md) を読み、ケース一覧をもとに保存できる形のテスト案を作る。モックばかり・実装の鏡・タイミング依存のテストは足さない。該当するならケースを捨て、テストを増やさない。ケース名を振る舞いの言葉で書くときは [references/tests-express-what.md](references/tests-express-what.md) を読む。
   - `evaluate`: [references/test-evaluation.md](references/test-evaluation.md) を読み、実行可否・assertion の質・境界と例外・外部依存・カバレッジだけを追っていないかを確認する。
   - `improve`: [references/test-evaluation.md](references/test-evaluation.md) の「`improve` の進め方」に沿って、弱い assertion・surviving mutant・test smell を起点に追加・修正案を返す。
6. `evaluate` / `improve` で次に当たるときは、該当する資料も読む。
   - test smell を探す・直す: [references/test-smells.md](references/test-smells.md)
   - エラー・ログ・例外メッセージを検証している: [references/message-assertions.md](references/message-assertions.md)
   - surviving mutant を扱う、または mutation testing を勧めるか決める: [references/mutation-testing.md](references/mutation-testing.md)
7. mutation testing や自動評価が未導入でも必要性と導入順を分けて返す。coverage だけで十分と断定しない。

出典を示すときは [references/sources.md](references/sources.md) を使う。

## 期待する出力

- テスト生成前のケース整理、または保存できる形のテストコード案
- 生成済みテストの品質評価と弱い点の理由
- coverage・mutation testing・test smell の使い分けを踏まえた改善提案
- 即対応すべき点と後で導入してよい評価手段の切り分け
- generate で悪いテストを足さなかった場合は、捨てたケースと代わりの検証

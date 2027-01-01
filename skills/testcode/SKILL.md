---
name: testcode
description: >-
  テストコードの新規作成、既存テストの追加・改善、生成済みテストの評価を扱う。ユニットテストを書きたい、既存テストや提案されたテストを見直したい、coverage や mutation testing、test smell の観点で弱い点を洗い出したいときに使う。
---

# Testcode

既存のテストが見逃す誤動作を具体的に挙げ、検出できる最小の範囲で確かめる。対象のコード、関連するテスト、公開 API の仕様を見て、分からない前提だけ確認する。coverage だけで品質を判断しない。

## テストを書く・直す

正常系、境界値、異常系、外部依存、状態遷移のうち関係するものから、期待動作とケースを整理する。同じ振る舞いなら既存ケースに入力や assertion を足す。CLI、DB、ネットワークなどを通すのはやりとり自体を確かめるときだけにする。

既存のフレームワークに合わせ、[振る舞いが伝わる名前](references/tests-express-what.md) で書く。モックの戻り値や内部手順しか確認しないテスト、タイミングに依存するテストは足さず、理由と代わりの検証方法を伝える。

実行時は [テストの効き目](references/test-generation.md) を確かめる。バグ修正では修正を戻すと狙った assertion で失敗し、修正後に通ることを見る。実行していない点は未検証と書く。

## テストを評価する・改善案を出す

[評価基準](references/test-evaluation.md) に沿って、弱い assertion や見逃す誤動作を示す。改善を求められたら、効果のある最小の修正を提案する。今直すことと、後から導入する評価手段は分ける。

必要なときだけ [test smell](references/test-smells.md)、[メッセージの検証](references/message-assertions.md)、[mutation testing](references/mutation-testing.md)、[出典](references/sources.md) を参照する。

# Use Case Description 判断知識

## 本 skill の対象範囲

本 skill が扱うのは **ユースケース記述（use case description）の Markdown** のみである。実装手順・変更ファイル一覧を主体とする計画書は対象外とする（どのツール・skill で書くかは本 skill は規定しない）。

## 書式の選択（fully dressed / 簡略版）

記述の詳細度は用途で選ぶ（Cockburn の brief / casual / fully dressed に対応）。

単純なシナリオなら主アクターとゴール、事前・事後条件、基本フローと実際の分岐に絞る。実装やテストに使う複雑なケース、詳細版を求められた場合は、失敗時の保証や用語の定義なども含めて詳しく書く。

## 各項目の書き方

- ユースケース名: 主アクターのゴールを動詞句で書く（例:「〜を設定する」「〜を閲覧する」）
- ゴールの粒度は利用者の目的に合わせる。独立した目的が混ざったら分ける
- アクター: 複数の役割がある場合に整理し、各ユースケースでは主アクター（ゴールを開始する者）と副アクターを区別する
- 事前条件: 開始前に**真と保証される**条件として書く。フロー中で事前条件を検査するステップは書かない（検査が必要ならそれは事前条件ではなく、フロー内の判定と例外フローにする）
- トリガー: 開始の契機。事前条件（状態）と区別する
- 事後条件（成功時）: 正常完了時に真である状態（成功時保証）
- 事後条件（失敗時）: 失敗・異常終了でも守られる状態（最低保証）。「何も保存されず、既存の状態が維持される」のように書く
- 基本フロー: アクターとシステムを主語にした番号付きステップ。最頻かつゴールに到達する経路だけを書き、分岐を混ぜない
- 代替フロー: 基本フローのステップ番号に `〈N〉a` / `〈N〉a-1` 形式で紐づける。**事後条件（成功時）に到達する**別経路に使い、復帰先（基本フロー N に戻る／成功として終了）を必ず書く
- 例外フロー: E 番号を振り、**事後条件（成功時）に到達せず終了する**（または復帰する）経路に使う。発生ステップは「原因が生じた瞬間」ではなく「**検出されるステップ**」を書き、応答と終了・復帰の仕方を明示する
- 用語集は意味が分かれる語や固有の処理名がある場合に使う。本文と定義を揃える

任意で足してよい項目（既定では省く）: スコープ（対象システムの範囲）、ゴールレベル、利害関係者と関心事、任意ステップで起こる例外の `*a` 表記、技術・データのバリエーション。複数チーム・複数システムにまたがるときに検討する。

## 暗黙の前提の扱い

入力ストーリーには書かれていないが、フローの成立に必要な仮定は「暗黙の前提」としてドキュメント冒頭に A 番号（A1〜）で列挙し、依存する箇所から（A1）で参照する。前提の妥当性はユーザーが判断できるよう、置いた解釈を隠さない。前提が増えすぎる（目安: 7 個超）なら、入力ストーリー側の不足としてユーザーに確認する。

## 優先度の基準

### 重大

- 代替フローと例外フローの区別が事後条件と矛盾している（ゴール未達の経路が代替に置かれている等）
- フローの番号付けが基本フローのステップに紐づいていない、または復帰先・終了が読み取れない
- 事前条件または事後条件（成功時）が無い、またはフロー中で事前条件を再検査している

### 提案

- ストーリーに無い前提に依存しているのに、暗黙の前提として明示されていない
- 定義が必要な語の説明がない、または本文と定義が食い違う
- 対応ストーリーへの紐づけが無い

### 任意

- 表形式・見出しレベルの揺れ

迷う場合は `提案` を既定にする。

## 出力モードごとの期待

### `write-file`

- 保存先が明示されていればそのパスへ保存する。未指定なら、本文生成前にユーザーへ保存先ディレクトリ（またはフルパス）を確認する。ファイル名のみ未指定の場合は内容から生成する（例: `usecase.md`、`lp-routing-usecase.md`）

## 応答時の明示事項

本 skill を実行するときは **他 skill を読みに行かない**。関連する別ドキュメントがある場合は、ユーザーが `@path` で渡す。

## 出典

書式と各項目の書き方は次の先行知見に根拠づける。

- [Writing Effective Use Cases — Alistair Cockburn (InformIT)](https://www.informit.com/store/writing-effective-use-cases-9780201702255): fully dressed テンプレートの一次出典。brief / casual / fully dressed の使い分け、ゴールレベル、拡張の番号規約
- [Use Case Goals, Scenarios and Flows — Business Analyst Times](https://www.batimes.com/articles/use-case-goals-scenarios-and-flows/): 拡張をステップ番号に紐づける番号規約の解説
- [Alternative flow vs exception flow — ModernAnalyst](https://www.modernanalyst.com/Careers/InterviewQuestions/tabid/128/ID/804/What-is-the-difference-between-a-use-case-alternative-flow-and-an-exception-flow.aspx): 代替＝成功事後条件に到達、例外＝未達で終了、の判定基準
- [Use Case Preconditions and Triggers — Tyner Blain](https://tynerblain.com/blog/2007/03/08/use-case-preconditions-and-triggers/): 事前条件は保証として書き再検査しない。トリガーとの区別
- [Getting Started With Use Case Modeling — Oracle](https://www.oracle.com/technetwork/developer-tools/jdev/gettingstartedwithusecasemodeling-133857.pdf): 成功時保証と最低保証の書き分け
- [User Story vs Use Case — Visual Paradigm](https://www.visual-paradigm.com/guide/agile-software-development/user-story-vs-use-case/): ストーリー（何を）からユースケース（どうやって）への詳細化の位置づけ

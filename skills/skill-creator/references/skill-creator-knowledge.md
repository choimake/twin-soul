# Skill Creator の補足

## ファイルを分けるとき

毎回使う短い手順と、成果物が満たす条件は `SKILL.md` に残す。他の skill や管理元の文書を読まなくても利用先で動くようにする。

- `references/` には、特定の場面でだけ必要な判断基準や長い資料を置く。`SKILL.md` から直接リンクし、いつ読むかを添える。
- `assets/` には、実際に成果物に使う素材や、書式が決まっているときのひな形を置く。
- `scripts/` は、繰り返し同じ処理を書いているときや、手順の間違いを防ぐ必要があるときに使う。依存、実行方法、期待する結果、失敗時の扱いを明記する。

## YAML frontmatter

名前と説明の制限は [Agent Skills 仕様](https://agentskills.io/specification#frontmatter-fields) に従う（2027-01-01 確認）。

- `name` は小文字英数字とハイフンで書く
- `name` は 64 文字以内にし、親ディレクトリ名と一致させる
- `name` はハイフンで開始・終了しない
- `name` には連続ハイフンを使わない
- `description` は 1024 文字以内にする
- `license` は必要な場合だけ短いライセンス名か同梱ライセンスファイル名を書く
- `compatibility` は特定環境、必要コマンド、network access などの制約がある場合だけ書く
- `metadata` は追加情報が必要な場合だけ key-value で書く
- `allowed-tools` は実験的 field として扱い、利用先 agent が対応している場合だけ検討する

### client-specific field の扱い

Agent Skills 標準にない field は、利用先 client の拡張として扱う。

- file scoping 用 field（例: `paths`、legacy の `globs`）は、その client が対応していると分かる場合だけ使う
- slash command 的に明示実行だけへ寄せる field（例: `disable-model-invocation`）は、その client が対応していると分かる場合だけ使う
- 合議調査（consensus-investigation）のように複数のサブエージェントを起動する重い skill は、勝手に発火させず明示呼び出しに寄せる
- skill の標準テンプレートへ client-specific field を常設しない。`disable-model-invocation` もテンプレに常設しない
- client-specific field を入れる場合は、`compatibility` や `metadata` で前提を補足するか、利用先 project の導入手順に寄せる

## 試す依頼を選ぶとき

普段の依頼に、判断が分かれる例を混ぜる。起動条件を見るときは skill 名を出さず、よく似ていても対象外の依頼で誤って起動しないかも確かめる。個別の言い回しに合わせず、依頼の目的や成果物から区別できるようにする。

文章やデザインは少数の作例を読み比べる。決まった形式への変換など、正解を機械的に判定できる作業では必要に応じて自動テストを加える。試行を記録するなら [テスト用のひな形](../assets/test-prompt-template.md) を使ってもよい。

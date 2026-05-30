# suemaru skills

Claude / Codex で使う小さな実用スキル集です。  
いま公開しているのは、macOS の日本語ユーザー辞書に入れる候補を、最近のAI作業ログから見つけるスキルです。

## Skills

| Skill | Install name | 説明 |
| --- | --- | --- |
| `skills/user-dict-suggest` | `user-dict-suggest` | Claude / Codex の最近のセッションから、ユーザー辞書に登録すると便利そうな固有名詞・略語・ツール名を抽出し、編集用HTMLとTSVを作ります。 |

## Install

`skills/` フォルダを読むCLIを使う場合:

```bash
npx skills add https://github.com/suemaru/skills --skill user-dict-suggest
```

手動で入れる場合:

```bash
mkdir -p ~/.codex/skills
cp -R skills/user-dict-suggest ~/.codex/skills/
```

環境によっては、エージェントやエディタを再起動すると認識されます。

## user-dict-suggest

日本語IMEで毎回変換するのが面倒な語を見つけるためのスキルです。

対象にする語:

- プロジェクト名
- ツール名
- サービス名
- 略語
- 表記ゆれを避けたい固有語

対象にしない語:

- 普通名詞
- 英語から英語への置換
- 一度しか使わないファイル名
- メールアドレス、URL、token、ローカルpath

生成されるもの:

- `candidates.tsv`: 候補表
- `review.html`: ブラウザで編集できる確認表
- `summary.json`: 読み取ったログ数などのメタ情報

登録自体は自動実行しません。候補を人間が確認してから、普段使っているユーザー辞書登録手順で追加します。

## Safety

- 生成された候補は必ず確認してください。
- `review.html` や `candidates.tsv` には、ローカルのセッション履歴由来の語が入る可能性があります。
- 生成物をそのまま公開しないでください。
- このスキルは macOS の `TextReplacements.db` を読み取り、既存登録の重複を避けます。通常動作ではDBへ書き込みません。

## English

This repository contains small Claude/Codex skills.  
`user-dict-suggest` analyzes recent local Claude/Codex session logs and suggests proper nouns, acronyms, and tool names that may be useful as macOS Japanese user dictionary entries. It generates an editable HTML review table and TSV. It does not write to the macOS Text Replacements database.

## License

MIT

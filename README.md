# suemaru skills

Claude / Codex で使う小さな実用スキル集です。  
いま公開しているのは、最近のAI作業ログから候補を見つけ、確認表で手直しし、macOS の日本語ユーザー辞書へ登録するところまで進めるスキルです。

## Skills

| Skill | Install name | 説明 |
| --- | --- | --- |
| `skills/user-dict-suggest` | `user-dict-suggest` | Claude / Codex の最近のセッションから辞書登録候補を抽出し、HTMLで確認・編集したあと、承認した単語を macOS の日本語ユーザー辞書に登録する流れまで扱います。 |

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

日本語IMEで毎回変換するのが面倒な語を、候補抽出から登録までまとめて処理するスキルです。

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

承認後は、既に登録済みの語を確認し、未登録の語をユーザー辞書へ追加するための登録コマンドを出します。エージェント側に macOS のユーザー辞書登録スキルがある場合は、そのまま登録まで進められます。

## Safety

- 生成された候補は必ず確認してください。
- `review.html` や `candidates.tsv` には、ローカルのセッション履歴由来の語が入る可能性があります。
- 生成物をそのまま公開しないでください。
- このスキルは macOS の `TextReplacements.db` を読み取り、既存登録の重複を避けます。通常動作ではDBへ書き込みません。

## English

This repository contains small Claude/Codex skills.  
`user-dict-suggest` analyzes recent local Claude/Codex session logs, prepares editable macOS Japanese user dictionary candidates, and drives the approved entries toward registration. It generates an HTML review table and TSV, checks existing Text Replacements entries, and prepares registration commands for missing rows.

## License

MIT

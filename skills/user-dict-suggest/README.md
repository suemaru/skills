# user-dict-suggest

最近の Claude / Codex セッションから、macOS の日本語ユーザー辞書に登録すると便利そうな語を抽出し、確認して、登録まで進めるスキルです。

固有名詞、略語、ツール名、サービス名などを候補にし、ブラウザで編集できる確認表を作ります。承認した行は既存登録と照合し、未登録の語をユーザー辞書に入れるための登録コマンドまで出します。

## 何ができるか

- 最近7日分の Claude / Codex セッションログを読む
- ユーザー辞書に登録する候補を `単語` と `読み方` のセットで出す
- `review.html` で候補を手直しする
- 承認した表をエージェントのチャットに貼り戻す
- 既に macOS の `TextReplacements.db` に入っている語を確認する
- 未登録の語を `/user-dict 単語 読み方` 形式で出し、登録まで進める

## 必要なもの

- macOS
- Python 3
- Claude または Codex のローカルセッションログ

標準では次を読みます。

```text
~/.claude/projects
~/.codex/sessions
```

## 使い方

候補を作ります。

```bash
cd skills/user-dict-suggest
scripts/suggest_user_dict_candidates.py
```

出力先は標準で `/tmp/user-dict-suggest-YYYYMMDD-HHMMSS/` です。

```text
candidates.tsv
review.html
summary.json
```

`review.html` を開いて、登録する行、単語、読み方を編集します。  
exportされた表をエージェントのチャットに貼り、その表を次のように確認します。

```bash
scripts/register_user_dict_tsv.py - <<'EOF'
register	word	reading	count	source
yes	Codex	こーでっくす	10	3 files
EOF
```

既に登録済みの語は `already registered` と表示されます。未登録の語は `pending UI registration` として、登録用の `/user-dict 単語 読み方` コマンドが出ます。

`/user-dict` のような macOS ユーザー辞書登録スキルを併用している場合、エージェントはこのコマンド一覧を使って登録まで実行します。

## 安全性

- 候補は必ず人間が確認してください。
- メールアドレス、URL、token、ローカルpath、個人名などは登録前に消してください。
- `review.html`、`candidates.tsv`、`summary.json` はローカル作業ログ由来の内容を含む可能性があります。
- このスキルは `~/Library/KeyboardServices/TextReplacements.db` を読み取り、既存登録を確認します。通常動作ではDBへ書き込みません。

## English

`user-dict-suggest` suggests macOS Japanese user dictionary entries from recent local Claude/Codex session logs, creates an editable review table, checks approved rows against the active Text Replacements database, and prepares missing entries for registration.

#!/usr/bin/env python3
import argparse
import csv
import html
import json
import os
import plistlib
import re
import sqlite3
import time
from collections import Counter
from pathlib import Path


SESSION_ROOTS = [
    Path.home() / ".codex" / "sessions",
    Path.home() / ".claude" / "projects",
]
USER_DICT_PLIST = Path.home() / "Library/Mobile Documents/com~apple~TextInput/PersonalDictionary.plist"
USER_DICT_DB = Path.home() / "Library/KeyboardServices/TextReplacements.db"
SKIP_WORDS = {
    "ユーザー", "ファイル", "プロジェクト", "セッション", "スクリプト", "ディレクトリ",
    "コマンド", "チェック", "テスト", "エラー", "コード", "ツール", "メッセージ",
    "フォルダ", "ローカル", "リポジトリ", "ブランチ", "コミット", "プッシュ",
    "ルール", "ゲーム", "ブックマーク", "キャラクター", "エージェント", "ログイン",
    "タスク", "プロンプト", "画像", "資料", "候補", "登録", "読み方",
    "スマホ", "コピー", "レビュー", "モデル", "アクション", "テキスト", "ページ",
    "ドキュメント", "デザイン", "ベース", "ノート", "サイト", "リンク", "ポータル",
    "キャラ", "ボタン", "ブラウザ", "ユーザー辞書", "ナレッジ",
    "response_item", "event_msg", "function_call_output", "function_call", "max_output_tokens",
    "yield_time_ms", "exec_command", "updated_at", "session_meta", "turn_context",
    "Chunk", "Wall", "Process", "Original", "Output", "URL", "Web", "Markdown",
}
EN_STOPWORDS = {
    "the", "and", "you", "for", "user", "with", "not", "when", "that", "are", "use",
    "from", "only", "files", "status", "text", "path", "can", "your", "all", "this",
    "will", "have", "has", "was", "were", "but", "into", "out", "then", "than",
    "should", "must", "need", "needs", "using", "used", "read", "write", "file",
    "code", "local", "update", "memory", "skill", "response", "content", "message",
    "tool", "function", "type", "name", "value", "error", "true", "false", "null",
    "line", "lines", "data", "result", "results", "work", "working", "task",
    "original", "output", "process", "chunk", "wall", "three", "chrome", "url",
    "markdown", "web", "vercel",
}
READING_OVERRIDES = {
    "Codex": "こーでっくす",
    "Claude": "くろーど",
    "ChatGPT": "ちゃっとじーぴーてぃー",
    "OpenAI": "おーぷんえーあい",
    "GitHub": "ぎっとはぶ",
    "Chrome": "くろーむ",
    "Notion": "のーしょん",
    "Slack": "すらっく",
    "Supabase": "すぱべーす",
    "Vercel": "ばーせる",
    "AGENTS": "えーじぇんつ",
    "MCP": "えむしーぴー",
    "API": "えーぴーあい",
    "UI": "ゆーあい",
    "URL": "ゆーあーるえる",
}
KATAKANA_READING = re.compile(r"^[ァ-ヴー]+$")
EMAIL_OR_URL = re.compile(r"(@|https?://|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+)")
PATHLIKE = re.compile(r"(^/(?:[A-Za-z0-9_.-]+/)+|~/|/\\.|\b[a-zA-Z0-9_-]+\\.[a-zA-Z0-9]{1,6}$)")


def parse_args():
    parser = argparse.ArgumentParser(description="Suggest macOS user dictionary candidates from recent session logs.")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--limit", type=int, default=80)
    parser.add_argument("--max-files", type=int, default=180)
    parser.add_argument("--max-bytes-per-file", type=int, default=750_000)
    parser.add_argument("--output-dir", default="")
    return parser.parse_args()


def read_existing_words_from_db():
    if not USER_DICT_DB.exists():
        return set()
    try:
        with sqlite3.connect(USER_DICT_DB) as connection:
            tables = {
                row[0]
                for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
            }
            if "ZTEXTREPLACEMENTENTRY" not in tables:
                return set()
            return {
                str(row[0])
                for row in connection.execute(
                    "SELECT ZPHRASE FROM ZTEXTREPLACEMENTENTRY WHERE ZWASDELETED = 0 AND ZPHRASE IS NOT NULL"
                )
            }
    except Exception:
        return set()


def read_existing_words_from_legacy_plist():
    if not USER_DICT_PLIST.exists():
        return set()
    try:
        with USER_DICT_PLIST.open("rb") as file:
            data = plistlib.load(file)
    except Exception:
        return set()
    existing = set()
    for entries in data.get("InputStrings", {}).values():
        for entry in entries:
            if isinstance(entry, dict) and entry.get("String"):
                existing.add(str(entry["String"]))
    return existing


def read_existing_words():
    return read_existing_words_from_db() | read_existing_words_from_legacy_plist()


def recent_jsonl_files(days):
    cutoff = time.time() - days * 86400
    paths = []
    for root in SESSION_ROOTS:
        if not root.exists():
            continue
        for path in root.rglob("*.jsonl"):
            try:
                stat = path.stat()
                if stat.st_mtime >= cutoff:
                    paths.append((stat.st_mtime, path))
            except OSError:
                continue
    for _mtime, path in sorted(paths, reverse=True):
        yield path


def collect_text(value, parts, budget):
    if budget[0] <= 0:
        return
    if isinstance(value, str):
        if len(value) > 1:
            text = value[:budget[0]]
            parts.append(text)
            budget[0] -= len(text)
        return
    if isinstance(value, list):
        for item in value:
            collect_text(item, parts, budget)
            if budget[0] <= 0:
                break
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if key in {"image", "bytes", "content_bytes"}:
                continue
            collect_text(item, parts, budget)
            if budget[0] <= 0:
                break


def read_session_text(path, max_bytes):
    parts = []
    budget = [max_bytes]
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as file:
            for line in file:
                if budget[0] <= 0:
                    break
                line = line.strip()
                if not line:
                    continue
                try:
                    collect_text(json.loads(line), parts, budget)
                except json.JSONDecodeError:
                    text = line[:budget[0]]
                    parts.append(text)
                    budget[0] -= len(text)
    except OSError:
        return ""
    return "\n".join(parts)


def katakana_to_hiragana(text):
    return "".join(chr(ord(ch) - 0x60) if "ァ" <= ch <= "ン" else ch for ch in text)


def draft_reading(word):
    if word in READING_OVERRIDES:
        return READING_OVERRIDES[word]
    if KATAKANA_READING.fullmatch(word):
        return katakana_to_hiragana(word)
    if re.search(r"[A-Za-z0-9_]", word) and re.search(r"[一-龯ぁ-んァ-ヴ]", word):
        return ""
    return ""


def extract_candidates(text):
    patterns = [
        r"[A-Za-z][A-Za-z0-9_/-]{2,}",
        r"[ァ-ヴー]{3,}",
        r"[一-龯][一-龯ぁ-んァ-ヴーA-Za-z0-9_]{1,12}",
        r"[A-Za-z0-9_]+[一-龯ぁ-んァ-ヴー][一-龯ぁ-んァ-ヴーA-Za-z0-9_]{1,12}",
    ]
    for pattern in patterns:
        for match in re.finditer(pattern, text):
            word = match.group(0).strip("。、，,.()[]{}<>「」『』`'\"")
            if should_skip(word):
                continue
            yield word


def should_skip(word):
    if len(word) < 2 or len(word) > 32:
        return True
    if word in SKIP_WORDS:
        return True
    if EMAIL_OR_URL.search(word):
        return True
    if PATHLIKE.search(word):
        return True
    if re.fullmatch(r"[0-9._-]+", word):
        return True
    if word.lower() in EN_STOPWORDS:
        return True
    if word in SKIP_WORDS:
        return True
    if re.fullmatch(r"T[0-9]{2,}", word):
        return True
    if re.fullmatch(r"[a-z]{2,}", word) and "_" not in word:
        return True
    if re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{1,}", word) and word not in READING_OVERRIDES:
        has_project_shape = "_" in word or "-" in word or re.search(r"[A-Z].*[A-Z]", word)
        if not has_project_shape:
            return True
    if re.fullmatch(r"[a-f0-9]{8,}", word.lower()):
        return True
    if "/" in word and "_" not in word:
        return True
    return False


def write_tsv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["register", "word", "reading", "count", "source"], dialect="excel-tab")
        writer.writeheader()
        writer.writerows(rows)


def write_html(path, rows):
    body_rows = []
    for row in rows:
        checked = "checked" if row["register"] == "yes" else ""
        body_rows.append(f"""
          <tr>
            <td><input type="checkbox" {checked}></td>
            <td contenteditable="true">{html.escape(row["word"])}</td>
            <td contenteditable="true">{html.escape(row["reading"])}</td>
            <td>{row["count"]}</td>
            <td>{html.escape(row["source"])}</td>
          </tr>""")
    page = f"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>User Dict Candidates</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, sans-serif; margin: 20px; background: #f6f7f8; color: #141414; }}
    table {{ border-collapse: collapse; width: 100%; background: white; }}
    th, td {{ border: 1px solid #d7dce0; padding: 8px; font-size: 14px; vertical-align: top; }}
    th {{ background: #edf0f2; position: sticky; top: 0; }}
    td[contenteditable="true"] {{ background: #fffef3; min-width: 7em; }}
    button {{ padding: 10px 14px; margin: 0 8px 12px 0; }}
    textarea {{ width: 100%; height: 220px; margin-top: 12px; font-family: ui-monospace, Menlo, monospace; }}
  </style>
</head>
<body>
  <h1>ユーザー辞書候補</h1>
  <button id="export">選択行をTSVにする</button>
  <button id="checkAll">全選択</button>
  <button id="uncheckAll">全解除</button>
  <table id="candidates">
    <thead><tr><th>登録</th><th>単語</th><th>読み方</th><th>回数</th><th>source</th></tr></thead>
    <tbody>{''.join(body_rows)}</tbody>
  </table>
  <textarea id="output" placeholder="ここに承認TSVが出ます"></textarea>
  <script>
    const table = document.querySelector('#candidates tbody');
    function esc(v) {{ return String(v).replaceAll('\\t', ' ').replaceAll('\\n', ' ').trim(); }}
    document.querySelector('#export').onclick = () => {{
      const rows = ['register\\tword\\treading\\tcount\\tsource'];
      table.querySelectorAll('tr').forEach((tr) => {{
        const cells = tr.querySelectorAll('td');
        if (!cells[0].querySelector('input').checked) return;
        rows.push(['yes', esc(cells[1].innerText), esc(cells[2].innerText), esc(cells[3].innerText), esc(cells[4].innerText)].join('\\t'));
      }});
      document.querySelector('#output').value = rows.join('\\n');
      document.querySelector('#output').select();
    }};
    document.querySelector('#checkAll').onclick = () => table.querySelectorAll('input').forEach((input) => input.checked = true);
    document.querySelector('#uncheckAll').onclick = () => table.querySelectorAll('input').forEach((input) => input.checked = false);
  </script>
</body>
</html>"""
    path.write_text(page, encoding="utf-8")


def main():
    args = parse_args()
    output_dir = Path(args.output_dir) if args.output_dir else Path("/tmp") / f"user-dict-suggest-{time.strftime('%Y%m%d-%H%M%S')}"
    output_dir.mkdir(parents=True, exist_ok=True)
    existing = read_existing_words()
    counter = Counter()
    source_counts = Counter()
    scanned = []
    for index, session_file in enumerate(recent_jsonl_files(args.days)):
        if index >= args.max_files:
            break
        text = read_session_text(session_file, args.max_bytes_per_file)
        if not text:
            continue
        scanned.append(str(session_file))
        seen_in_file = set()
        for word in extract_candidates(text):
            if word in existing:
                continue
            counter[word] += 1
            seen_in_file.add(word)
        for word in seen_in_file:
            source_counts[word] += 1

    rows = []
    for word, count in counter.most_common(args.limit * 3):
        reading = draft_reading(word)
        if not reading:
            continue
        if reading.lower() == word.lower():
            continue
        if count < 2:
            continue
        rows.append({
            "register": "yes",
            "word": word,
            "reading": reading,
            "count": str(count),
            "source": f"{source_counts[word]} files",
        })
        if len(rows) >= args.limit:
            break

    write_tsv(output_dir / "candidates.tsv", rows)
    write_html(output_dir / "review.html", rows)
    (output_dir / "summary.json").write_text(json.dumps({
        "days": args.days,
        "candidate_count": len(rows),
        "scanned_file_count": len(scanned),
        "scanned_files": scanned[:200],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"candidates: {output_dir / 'candidates.tsv'}")
    print(f"html: {output_dir / 'review.html'}")
    print(f"summary: {output_dir / 'summary.json'}")


if __name__ == "__main__":
    main()

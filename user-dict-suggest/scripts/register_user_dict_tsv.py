#!/usr/bin/env python3
import argparse
import csv
import re
import sqlite3
import sys
import tempfile
from pathlib import Path


USER_DICT_DB = Path.home() / "Library/KeyboardServices/TextReplacements.db"
SECRETISH = re.compile(r"(@|https?://|^/(?:[A-Za-z0-9_.-]+/)+|~/|sk-[A-Za-z0-9]|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+)")


def parse_args():
    parser = argparse.ArgumentParser(description="Check approved user dictionary TSV rows and prepare UI registration.")
    parser.add_argument("tsv", help="Approved TSV path, or '-' to read TSV from stdin.")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def resolve_tsv_path(value):
    if value != "-":
        return Path(value).expanduser()
    text = sys.stdin.read()
    if not text.strip():
        raise ValueError("stdin TSV is empty")
    tmp = tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", suffix=".tsv", delete=False)
    with tmp:
        tmp.write(text)
    return Path(tmp.name)


def db_has_entry(word, reading):
    if not USER_DICT_DB.exists():
        return False
    try:
        with sqlite3.connect(USER_DICT_DB) as connection:
            tables = {
                row[0]
                for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
            }
            if "ZTEXTREPLACEMENTENTRY" not in tables:
                return False
            existing = connection.execute(
                """
                SELECT 1
                FROM ZTEXTREPLACEMENTENTRY
                WHERE ZSHORTCUT = ? AND ZPHRASE = ? AND ZWASDELETED = 0
                LIMIT 1
                """,
                (reading, word),
            ).fetchone()
            return bool(existing)
    except Exception:
        return False


def main():
    args = parse_args()
    try:
        tsv_path = resolve_tsv_path(args.tsv)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 2
    if not tsv_path.exists():
        print(f"tsv not found: {tsv_path}", file=sys.stderr)
        return 2
    already = skipped = pending = 0
    pending_rows = []
    with tsv_path.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file, dialect="excel-tab")
        required = {"register", "word", "reading"}
        if not required.issubset(reader.fieldnames or []):
            print("required columns: register, word, reading", file=sys.stderr)
            return 2
        for row in reader:
            if str(row.get("register", "")).strip().lower() not in {"yes", "y", "1", "true", "登録"}:
                skipped += 1
                continue
            word = str(row.get("word", "")).strip()
            reading = str(row.get("reading", "")).strip()
            if not word or not reading or SECRETISH.search(word) or SECRETISH.search(reading):
                print(f"skip suspicious row: {word} / {reading}", file=sys.stderr)
                skipped += 1
                continue
            if args.dry_run:
                print(f"dry-run: {reading} -> {word}")
                pending += 1
                continue
            if db_has_entry(word, reading):
                print(f"already registered: {reading} -> {word}")
                already += 1
                continue
            print(f"pending UI registration: {reading} -> {word}")
            pending_rows.append((word, reading))
            pending += 1
    if pending_rows:
        print("pending_commands:")
        for word, reading in pending_rows:
            print(f"/user-dict {word} {reading}")
    print(f"summary: already={already} pending={pending} skipped={skipped}")
    return 3 if pending_rows and not args.dry_run else 0


if __name__ == "__main__":
    raise SystemExit(main())

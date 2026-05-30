# user-dict-suggest

Suggest macOS Japanese user dictionary entries from recent Claude/Codex session logs.

The skill finds frequently used proper nouns, acronyms, product names, and coined terms, then creates:

- `candidates.tsv`: editable table
- `review.html`: browser-editable review UI
- `summary.json`: scan metadata

It does not register words automatically. It only checks the active macOS Text Replacements database and prepares registration commands for entries that are not already present.

## Requirements

- macOS
- Python 3
- Claude and/or Codex session logs in the default local locations:
  - `~/.claude/projects`
  - `~/.codex/sessions`

## Usage

Generate candidates:

```bash
cd user-dict-suggest
scripts/suggest_user_dict_candidates.py
```

Open the generated `review.html`, edit the rows, export the selected rows, and paste the exported table back into your agent chat.

Check approved rows from pasted TSV:

```bash
scripts/register_user_dict_tsv.py - <<'EOF'
register	word	reading	count	source
yes	Codex	こーでっくす	10	3 files
EOF
```

Rows already in the active Text Replacements database are reported as `already registered`. Missing rows are printed as `pending UI registration` plus `/user-dict word reading` commands if you use a separate registration skill.

## Safety

- Review every candidate before registration.
- Remove personal data, emails, tokens, paths, and one-off filenames from the exported table.
- Generated output files may contain terms from your private local session history. Do not publish them without review.
- This skill reads `~/Library/KeyboardServices/TextReplacements.db` to avoid duplicate suggestions. It does not write to that database.

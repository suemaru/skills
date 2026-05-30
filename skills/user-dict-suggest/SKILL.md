---
name: user-dict-suggest
description: Analyze recent Claude and Codex session logs, suggest macOS Japanese user dictionary entries, support quick human review, and drive approved entries toward registration. Use when the user asks for dictionary candidates from recent sessions, wants words and readings as editable pairs, or wants to approve a candidate list and register missing rows. Generates TSV and browser-editable HTML, checks approved rows against the active macOS Text Replacements database, and prepares registration commands for missing rows.
---

# user-dict-suggest

## Purpose

Find words that appeared often in recent Claude/Codex sessions, turn them into editable `{登録単語, 読み方}` candidates, and carry approved rows toward macOS Japanese user dictionary registration.

## Workflow

1. Resolve the skill directory, then generate candidates from the last 7 days:

   ```bash
   cd path/to/user-dict-suggest
   scripts/suggest_user_dict_candidates.py
   ```

2. Open or share the generated HTML table. The table is self-contained and editable in the browser.
3. Have the user edit `登録`, `単語`, and `読み方`, press the export button, and paste the exported table directly into chat.
4. Check the pasted approved table through stdin:

   ```bash
   scripts/register_user_dict_tsv.py - <<'EOF'
   register	word	reading	count	source
   yes	Codex	こーでっくす	1665	40 files
   EOF
   ```

   This script verifies rows against the active Text Replacements database. It does not directly write the database during normal operation.

5. For rows reported as `pending UI registration`, register them through your normal macOS user dictionary workflow. If you use a `/user-dict {登録単語} {読み方}` skill, run the generated commands.

   If the approved rows already exist in a file, check that file:

   ```bash
   scripts/register_user_dict_tsv.py /path/to/approved.tsv
   ```

6. Report counts: already registered, pending, skipped, and any entries completed through `/user-dict`.

## Candidate Review Rules

- Always output pairs of `単語` and `読み方`.
- Treat script-generated readings as drafts. Correct readings for project names, English acronyms, person names, and coined terms before registration.
- Keep only terms the user likely types repeatedly and whose conversion is annoying.
- Prefer proper nouns, project names, coined terms, acronyms, brand/tool names, and mixed Japanese/English terms.
- Drop ordinary nouns and English-to-English rows. They are not useful in a Japanese IME user dictionary.
- Remove sensitive personal data, email addresses, tokens, paths, and one-off filenames.
- Do not register candidates until the user approves the table.

## Files

The candidate script writes files to `/tmp/user-dict-suggest-YYYYMMDD-HHMMSS/` by default:

- `candidates.tsv`: editable source table
- `review.html`: browser-editable table
- `summary.json`: counts and scanned file metadata

Approved-row checking reads the active macOS Text Replacements database. Missing rows must be registered through System Settings or another trusted user dictionary workflow, then verified in `TextReplacements.db`.

## Stop Rules

- Stop if the session logs cannot be read.
- Stop if the approved TSV is missing required columns: `register`, `word`, `reading`.
- Stop before registration if rows look like secrets, email addresses, raw paths, or private tokens.
- Do not directly rewrite `TextReplacements.db`.
- Do not bulk-delete or modify existing dictionary entries.

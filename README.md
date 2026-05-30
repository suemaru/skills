# Skills

Public skills intended for sharing.

## Included Skills

- `user-dict-suggest`: suggests macOS Japanese user dictionary entries from recent Claude/Codex session logs, generates an editable HTML review table, and prepares registration commands for approved rows.

## Install

Copy a skill directory into your local skills folder.

```bash
mkdir -p ~/.codex/skills
cp -R user-dict-suggest ~/.codex/skills/
```

Then restart or reload your agent environment if it does not auto-discover new skills.

## Safety

Review every generated candidate before registration. The scripts intentionally avoid direct writes to the macOS Text Replacements database. They only read the database to skip entries that already exist.

Generated review files may contain terms from your local session history. Do not publish generated `candidates.tsv`, `review.html`, or `summary.json` outputs without checking them.

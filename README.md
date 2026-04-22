# notion-reading-list-ingest

Codex skill for adding one or more books to a user's Notion Reading List.

This public version is tuned for a practical book-ingest workflow:

- batch import from a pasted book list
- default `Current page = 0`
- default `Rating = Not yet rated`
- blank page body
- no page icon
- `Summary` prefers Douban `内容简介`
- cover workflow prefers a real local upload:
  1. download the matched Douban cover to a temp file
  2. upload it to Notion as the page cover
  3. delete the temp file

## Layout

- `SKILL.md`: main workflow and guardrails
- `references/notion-reading-list.md`: setup template and database-specific notes
- `scripts/normalize_isbn.py`: ISBN extraction and normalization
- `scripts/parse_book_list.py`: multi-book list parser
- `scripts/download_douban_cover.py`: Douban cover downloader for local cover upload

## One-time setup

Before regular use, point the skill at your own Notion Reading List database.

You can do that in either way:

1. Persistent setup:
   - edit `references/notion-reading-list.md`
   - replace the placeholder database URL and data source ID with your own values
2. Per-run setup:
   - leave the placeholders as they are
   - when the skill asks, provide your Reading List database URL

## Notes

- The skill expects Notion tools for database lookup and page creation/update work.
- For local cover upload, the preferred path is to use Computer Use against the Notion UI after the temp file has been downloaded.
- This repository intentionally ships with placeholders instead of a real user's Notion IDs so it is safe to publish publicly.

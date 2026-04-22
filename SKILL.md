---
name: notion-reading-list-ingest
description: Add books to a user's Notion Reading List from one or more user-provided title-plus-ISBN entries. Use when the user says things like "加到书架", "加入 reading list", "把这本书存到 notion", or pastes a book list and wants metadata auto-filled from Douban or other public catalog pages. Normalize and validate each ISBN, avoid duplicates, populate the Notion page, download the verified cover to a local temp file, upload it to Notion as the page cover, delete the temp file, remove the page icon, keep the page body blank, default Current page to 0, default Rating to Not yet rated, and leave Date started and Date finished blank unless the user explicitly provides them.
---

# Notion Reading List Ingest

## Overview

Turn a short request such as `把《像女孩那样丢球》9787532191741 加到书架` or a multi-line book list into complete entries in the user's Notion Reading List.

Use the bundled list parser for multi-book payloads, then validate each ISBN, check the target Notion database for duplicates, resolve the exact edition by ISBN, and create or update blank Notion pages with verified metadata.

When a usable cover is available, prefer a real local cover upload:

1. download the matched cover into a temp directory
2. upload it to Notion as the page cover
3. delete the temp file after upload succeeds

## Workflow

### 0) Ensure the required tools are available

- Use the Notion plugin tools for database lookup and page creation.
- Use Computer Use when the cover must be uploaded from a local file to the Notion UI.
- Read [references/notion-reading-list.md](references/notion-reading-list.md) before touching Notion.
- If the reference file still contains placeholders, ask the user for their Reading List database URL for this run, then use Notion fetch/query tools to resolve the live data source URL and exact property names.
- If the Notion tools are unavailable, pause and ask the user to connect Notion before continuing.
- Use web search for current book metadata. Prefer ISBN-specific pages and exact edition matches.

### 1) Normalize the input

- Determine whether the user sent a single book or a book list.
- For a single book:
  - Extract the book title and ISBN from the user's message.
  - Run `scripts/normalize_isbn.py "<raw input>"` and use the JSON result.
- For a book list:
  - Run `scripts/parse_book_list.py "<raw list text>"` first.
  - Preserve the user's input order.
  - Treat each parsed entry as its own book-import job.
  - If the parser returns invalid entries, report those lines back to the user instead of guessing.
  - If the same ISBN appears multiple times in the same payload, keep the first occurrence and mark later ones as duplicates to skip.

- Accept either ISBN-10 or ISBN-13 input. Search with the normalized ISBN-13 first and retain ISBN-10 as a fallback.
- Preserve the user's title wording in the final response, but trust the ISBN over the title when sources conflict.
- Default behavior:
  - `Status` = `Not started`
  - `Current page` = `0`
  - `Date started` = blank
  - `Date finished` = blank
  - `Rating` = `Not yet rated`
  - `Approach` = blank unless the user explicitly gives it
- Do not ask the user for reading-progress fields unless they explicitly ask to set them.

### 2) Check for existing entries before creating anything

- Read [references/notion-reading-list.md](references/notion-reading-list.md) for setup rules, property expectations, and query snippets.
- If the configured database URL or data source URL is still a placeholder, resolve them from the user's provided Reading List database URL before continuing.
- Query the Reading List data source by exact ISBN first for each parsed entry.
- If no ISBN match exists, query by exact title as a fallback to catch older rows created before the ISBN field existed.
- If an existing page clearly matches the same edition, update missing metadata instead of creating a duplicate.
- If multiple candidates remain plausible, stop and present the small set of candidates to the user instead of guessing.
- In batch mode, continue processing the rest of the list even if one entry is ambiguous or fails.

### 3) Resolve the authoritative edition

- Search with the normalized ISBN plus title.
- Prefer the Douban book page for Chinese-market editions when the ISBN matches the exact edition.
- If the user already provided a Douban subject URL, treat that URL as the preferred candidate and verify that its title and edition match the requested book.
- If Douban is unavailable or incomplete, use publisher pages, Open Library, WorldCat, library catalogs, or other public book pages as fallbacks.
- Verify that the chosen page matches the exact ISBN before copying metadata.
- Collect these fields when available:
  - title
  - author
  - publisher
  - total pages
  - summary
  - Douban subject URL when applicable
  - cover image URL
  - canonical public link
- When the exact matched source is Douban and the page has a `内容简介` section, copy that section into `Summary`.
- If the source page contains multiple labeled sections such as `编辑推荐`, `内容简介`, and `媒体推荐`, extract only the text inside `内容简介` and stop at the next section heading.
- Only fall back to a short paraphrase when Douban is unavailable, the ISBN cannot be matched there, or the page does not expose a usable `内容简介`.
- Fill `Country` and `Category` only when the mapping is obvious and matches one of the existing Notion options listed in the reference file. Leave them blank when uncertain.

### 4) Create or update the Notion page

- Do not use the Reading List `New book` template by default because it adds an unwanted icon and placeholder body content.
- Always set the page icon to `none`.
- Create new pages with an empty body.
- If an existing or template-generated page contains placeholder content such as `Notes`, clear the page content unless the user explicitly asked to preserve it.
- Populate only the fields that are verified from the chosen edition source.
- Default `Current page` to `0`, default `Rating` to `Not yet rated`, and never infer `Date started` or `Date finished`.
- If the row already exists, patch only missing or stale bibliographic fields and align the icon, cover, and blank-body defaults unless the user explicitly asks to preserve different values.
- In batch mode, process books one by one in the user's original order so per-book duplicate checks and per-book reporting remain clear.

#### Cover workflow

- Prefer a real uploaded cover over a remote image URL.
- When the chosen source is a verified Douban subject page:
  - Run `scripts/download_douban_cover.py "<douban subject url>"`.
  - Save the image into `/tmp/notion-reading-list-covers/`.
  - Use Computer Use to upload that local file as the Notion page cover.
  - After the upload succeeds, delete only the temp file created for that run.
- If upload fails, keep the file only long enough to retry during the same run, then delete it before finishing.
- Only fall back to a verified public cover URL when local upload is impossible in the current toolchain.

### 5) Report the result clearly

- Return the created or updated Notion page URL.
- State which edition source was used.
- Mention whether the cover was uploaded as a local file or set by URL fallback.
- Mention any fields intentionally left blank because the source was missing or ambiguous.
- If the user supplied several books, summarize the result for each title in order:
  - `created`
  - `updated`
  - `skipped as duplicate in Notion`
  - `skipped as duplicate in the submitted list`
  - `failed / needs clarification`
- For batch runs, include a short totals line such as `created 3, updated 1, skipped 2, failed 1`.

## Guardrails

- Prefer exact ISBN matches over fuzzy title matches.
- Never create a duplicate entry when the same ISBN already exists in the Reading List.
- Never create duplicate pages for repeated ISBNs within the same submitted book list.
- Never write a guessed ISBN to Notion.
- Never overwrite the user's own reading-progress fields unless they explicitly ask for it.
- Prefer a blank page body and no page icon for Reading List entries unless the user asks for custom content.
- Never copy `编辑推荐`, `媒体推荐`, or similar marketing sections into `Summary` when a distinct `内容简介` block is available.
- Prefer leaving a field blank to writing a low-confidence guess.
- Prefer a real uploaded Notion cover file over an external image URL when the cover is available.
- Delete temp cover files created during the run after they are no longer needed.

## Resources

- `scripts/normalize_isbn.py` normalizes and validates ISBN input and emits structured JSON for downstream use.
- `scripts/parse_book_list.py` splits a raw multi-line book list into per-book entries, normalizes titles, identifies ISBNs, and flags duplicates inside the submitted payload.
- `scripts/download_douban_cover.py` fetches the cover image from a verified Douban subject page, downloads it into a temp directory, and prints the local file path for upload.
- `references/notion-reading-list.md` contains the setup template, property mapping, allowed select values, blank-page defaults, and ready-to-use duplicate-check queries.

## Example Requests

- `把《像女孩那样丢球》9787532191741 加到书架`
- `把这三本书加入 reading list：`
- `《像女孩那样丢球》 9787532191741`
- `《书名A》 ISBN：978XXXXXXXXXXXX`
- `《书名B》 ISBN：978YYYYYYYYYYYY`

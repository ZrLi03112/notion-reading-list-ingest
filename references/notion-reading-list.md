# Reading List Reference

## Target database

This file is intentionally published as a template.

Before persistent use, replace the placeholders below with your own values. If you do not want to edit the file yet, the skill can still work by asking for the user's Reading List database URL at runtime and resolving the data source from there.

- Database URL: `<your_reading_list_database_url>`
- Data source URL: `collection://<your_data_source_id>`
- Data source ID: `<your_data_source_id>`
- Legacy template ID: `<optional_template_id_or_leave_blank>` (`do not use` by default because it injects an icon and placeholder body content)

## Required default behavior

- Set `Status` to `Not started` on newly created rows.
- Set `Current page` to `0` on newly created rows.
- Set `Rating` to `Not yet rated` on newly created rows.
- Set the page `icon` to `none`.
- Prefer a real local file upload for the page `cover` instead of a remote image URL.
- Cover workflow:
  - If the exact matched source is a Douban subject page, run `scripts/download_douban_cover.py "<douban subject url>"`.
  - Download the file into `/tmp/notion-reading-list-covers/`.
  - Use Computer Use to upload that local file as the Notion page cover.
  - Delete only the temp file created for that run after the upload succeeds.
  - If upload fails, keep the file only long enough to retry in the same run, then delete it before finishing.
- Leave the page body empty on create. If a previous run or template added placeholder content like `Notes`, clear it.
- Leave these fields blank unless the user explicitly supplies values:
  - `Date started`
  - `Date finished`
- Set `Approach` only if the user explicitly says `纸质书`, `calibre`, `电子书PDF`, `微信读书`, or `苹果图书`.
- For `Summary`, prefer copying Douban's `内容简介` verbatim when the ISBN exactly matches that edition.
- If the source page has multiple labeled sections such as `编辑推荐`, `内容简介`, and `媒体推荐`, keep only the `内容简介` block and stop before the next heading.
- Only fall back to a short paraphrase if Douban is unavailable or lacks a usable `内容简介`.
- If the user directly provides a Douban subject URL, prefer that URL over search-engine discovery once the title and edition are confirmed.

## Batch import behavior

- When the user submits a multi-book list, run `scripts/parse_book_list.py "<raw list text>"` first.
- Preserve the input order from the submitted list.
- Use the parsed `isbn13` as the canonical duplicate key both within the payload and against Notion.
- If the same ISBN appears multiple times in the submitted list, keep the first occurrence and skip later duplicates.
- Process books one by one so metadata lookup, duplicate checks, and result reporting stay easy to audit.
- If one book fails validation or needs clarification, continue importing the rest and report the problematic line separately at the end.
- For batch replies, include a short totals line plus one result line per submitted book.

## Key properties to populate

- `Title`
- `ISBN`
- `Author`
- `Publisher`
- `Link`
- `Summary`
- `Total pages`
- `Status`
- `Approach` when provided
- `Country` only when the source supports a high-confidence mapping
- `Category` only when the source supports a high-confidence mapping

## Duplicate-check queries

Replace the placeholder data source URL below with the live value for the current user before executing the query.

Check exact ISBN first:

```sql
SELECT url, "Title", "ISBN", "Author", "Publisher"
FROM "collection://<your_data_source_id>"
WHERE "ISBN" = ?
LIMIT 5
```

Fallback title check for older rows:

```sql
SELECT url, "Title", "ISBN", "Author", "Publisher"
FROM "collection://<your_data_source_id>"
WHERE "Title" = ?
LIMIT 10
```

## Allowed select values

### Status

- `Not started`
- `Reading`
- `Completed`

### Approach

- `纸质书`
- `calibre`
- `电子书PDF`
- `微信读书`
- `苹果图书`

### Country

- `美国`
- `丹麦`
- `意大利`
- `中国`
- `中国台湾`
- `法国`
- `韩国`
- `英国`
- `奥地利`
- `波兰`
- `俄国`
- `德国`
- `日本`
- `土耳其`
- `澳大利亚`
- `荷兰`

### Category

- `Fiction`
- `Non-fiction`
- `Biography`
- `Mystery`
- `Fantasy`
- `Science Fiction`
- `Historical`
- `Romance`
- `Thriller`
- `Self-help`
- `Poetry`
- `Graphic Novel`
- `Adventure`
- `Horror`
- `True Crime`
- `Children's`
- `Young Adult`
- `Classic Literature`
- `Philosophy`
- `Anthology`
- `Sociology`
- `Anthropology`
- `Education`
- `Psychology`

## Create payload skeleton

Use `create_pages` with the data source above. Do not use the legacy template by default:

```json
{
  "parent": {
    "data_source_id": "<your_data_source_id>"
  },
  "pages": [
    {
      "properties": {
        "Title": "<resolved title>",
        "ISBN": "<normalized ISBN>",
        "Author": "<author>",
        "Publisher": "<publisher>",
        "Link": "<douban or fallback public page>",
        "Summary": "<douban 内容简介 or fallback short paraphrase>",
        "Total pages": 0,
        "Status": "Not started",
        "Current page": 0,
        "Rating": "Not yet rated"
      },
      "content": "",
      "icon": "none"
    }
  ]
}
```

Omit fields that are genuinely unavailable rather than guessing. When updating an older page that already has an icon or placeholder body, remove them to match the default Reading List style.

## Cover handling

- Best-effort path: download the verified cover image locally, then upload it to Notion as the page cover.
- For Douban matches, prefer `scripts/download_douban_cover.py` and a real local upload over a remote `cover` URL.
- Fallback path: if the current toolchain cannot upload files in the current run, set `cover` to a verified public image URL and tell the user this may be less reliable than a real upload.
- Delete the temp cover file after a successful upload, or after the final retry if upload fails.
- For Chinese-market editions, prefer the exact cover shown on the matched Douban subject page.

## Batch reply template

Use a compact per-book summary in the user's original order. Recommended statuses:

- `created`
- `updated`
- `skipped as duplicate in Notion`
- `skipped as duplicate in submitted list`
- `failed / needs clarification`

#!/usr/bin/env python3
"""Parse a pasted book list into structured title-plus-ISBN entries."""

from __future__ import annotations

import json
import re
import sys
from dataclasses import asdict, dataclass

import normalize_isbn


INTRO_PREFIX_RE = re.compile(
    r"^\s*(?:把(?:这|以下)?(?:几本|这些)?(?:书)?(?:都)?(?:加入|加到)?\s*reading\s*list[:：]?\s*|加入\s*reading\s*list[:：]?\s*|reading\s*list[:：]?\s*)",
    re.IGNORECASE,
)

TITLE_BRACKETS_RE = re.compile(r"《([^》]+)》")


@dataclass
class ParsedBook:
    index: int
    raw_line: str
    title: str
    isbn10: str | None
    isbn13: str
    duplicate_in_payload: bool


def split_segments(raw_text: str) -> list[str]:
    normalized = raw_text.replace("；", "\n").replace(";", "\n")
    return [segment.strip() for segment in normalized.splitlines() if segment.strip()]


def strip_intro_prefix(text: str) -> str:
    previous = None
    current = text.strip()
    while current != previous:
        previous = current
        current = INTRO_PREFIX_RE.sub("", current).strip()
    return current


def derive_title(segment: str, isbn_fragment: str) -> str:
    bracket_match = TITLE_BRACKETS_RE.search(segment)
    if bracket_match:
        return bracket_match.group(1).strip()

    without_isbn = segment.replace(isbn_fragment, " ")
    without_labels = re.sub(r"\bISBN(?:-1[03])?[:：]?\b", " ", without_isbn, flags=re.IGNORECASE)
    without_punctuation = re.sub(r"^[\s:：,\-]+|[\s:：,\-]+$", "", without_labels)
    collapsed = re.sub(r"\s+", " ", without_punctuation).strip()
    return collapsed.strip("《》")


def main(argv: list[str]) -> int:
    raw_input = " ".join(argv[1:]).strip()
    if not raw_input:
        print(json.dumps({"items": [], "invalid_lines": [{"line": "", "reason": "missing input"}]}, ensure_ascii=False))
        return 1

    seen_isbn13: set[str] = set()
    items: list[dict[str, object]] = []
    invalid_lines: list[dict[str, str]] = []

    for index, raw_segment in enumerate(split_segments(raw_input), start=1):
        segment = strip_intro_prefix(raw_segment)
        if not segment:
            continue

        normalized = normalize_isbn.extract_first_isbn(segment)
        if normalized is None or normalized.isbn13 is None:
            invalid_lines.append({"line": raw_segment, "reason": "no valid ISBN found"})
            continue

        title = derive_title(segment, normalized.raw)
        if not title:
            invalid_lines.append({"line": raw_segment, "reason": "title could not be determined"})
            continue

        duplicate = normalized.isbn13 in seen_isbn13
        if not duplicate:
            seen_isbn13.add(normalized.isbn13)

        item = ParsedBook(
            index=index,
            raw_line=raw_segment,
            title=title,
            isbn10=normalized.isbn10,
            isbn13=normalized.isbn13,
            duplicate_in_payload=duplicate,
        )
        items.append(asdict(item))

    payload = {
        "items": items,
        "invalid_lines": invalid_lines,
        "totals": {
            "parsed": len(items),
            "invalid": len(invalid_lines),
            "duplicates_in_payload": sum(1 for item in items if item["duplicate_in_payload"]),
        },
    }
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if items else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

#!/usr/bin/env python3
"""Extract and normalize the first valid ISBN from free-form text."""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass


ISBN_CANDIDATE_RE = re.compile(r"(?:97[89][0-9][0-9\-\s]{9,20}[0-9Xx]|[0-9][0-9\-\s]{8,20}[0-9Xx])")


@dataclass
class NormalizedIsbn:
    raw: str
    isbn10: str | None
    isbn13: str | None


def clean_candidate(text: str) -> str:
    return re.sub(r"[^0-9Xx]", "", text).upper()


def isbn10_checksum(isbn9: str) -> str:
    total = sum((10 - idx) * int(char) for idx, char in enumerate(isbn9))
    remainder = 11 - (total % 11)
    if remainder == 10:
        return "X"
    if remainder == 11:
        return "0"
    return str(remainder)


def isbn13_checksum(isbn12: str) -> str:
    total = 0
    for idx, char in enumerate(isbn12):
        factor = 1 if idx % 2 == 0 else 3
        total += factor * int(char)
    return str((10 - (total % 10)) % 10)


def is_valid_isbn10(text: str) -> bool:
    return len(text) == 10 and text[:9].isdigit() and isbn10_checksum(text[:9]) == text[-1]


def is_valid_isbn13(text: str) -> bool:
    return len(text) == 13 and text.isdigit() and isbn13_checksum(text[:12]) == text[-1]


def isbn10_to_13(text: str) -> str:
    body = "978" + text[:9]
    return body + isbn13_checksum(body)


def isbn13_to_10(text: str) -> str | None:
    if not text.startswith("978"):
        return None
    body = text[3:12]
    return body + isbn10_checksum(body)


def normalize_isbn(text: str) -> NormalizedIsbn | None:
    candidate = clean_candidate(text)
    if is_valid_isbn13(candidate):
        return NormalizedIsbn(raw=text, isbn10=isbn13_to_10(candidate), isbn13=candidate)
    if is_valid_isbn10(candidate):
        return NormalizedIsbn(raw=text, isbn10=candidate, isbn13=isbn10_to_13(candidate))
    return None


def extract_first_isbn(text: str) -> NormalizedIsbn | None:
    for match in ISBN_CANDIDATE_RE.finditer(text):
        normalized = normalize_isbn(match.group(0))
        if normalized is not None:
            return normalized
    return None


def main(argv: list[str]) -> int:
    raw_input = " ".join(argv[1:]).strip()
    if not raw_input:
        print(json.dumps({"valid": False, "error": "missing input"}, ensure_ascii=False))
        return 1

    result = extract_first_isbn(raw_input)
    if result is None:
        print(
            json.dumps(
                {"valid": False, "error": "no valid ISBN found", "raw_input": raw_input},
                ensure_ascii=False,
            )
        )
        return 1

    payload = {
        "valid": True,
        "raw_input": raw_input,
        "raw_match": result.raw,
        "isbn10": result.isbn10,
        "isbn13": result.isbn13,
    }
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

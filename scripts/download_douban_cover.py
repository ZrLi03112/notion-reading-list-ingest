#!/usr/bin/env python3
"""Download the cover image from a verified Douban subject page."""

from __future__ import annotations

import json
import os
import re
import ssl
import sys
import urllib.parse
import urllib.request
from html import unescape
from pathlib import Path


DOUBAN_OG_IMAGE_RE = re.compile(
    r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
SUBJECT_ID_RE = re.compile(r"/subject/(\d+)/?")

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


def open_url(request: urllib.request.Request):
    try:
        return urllib.request.urlopen(request, timeout=30)
    except ssl.SSLCertVerificationError:
        insecure_context = ssl._create_unverified_context()
        return urllib.request.urlopen(request, timeout=30, context=insecure_context)


def fetch_text(url: str) -> str:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        },
    )
    with open_url(request) as response:
        return response.read().decode("utf-8", errors="replace")


def download_binary(url: str, referer: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Referer": referer,
        },
    )
    with open_url(request) as response:
        return response.read()


def resolve_extension(url: str) -> str:
    suffix = Path(urllib.parse.urlparse(url).path).suffix.lower()
    if suffix in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
        return suffix
    return ".jpg"


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(json.dumps({"ok": False, "error": "missing Douban subject URL"}, ensure_ascii=False))
        return 1

    subject_url = argv[1].strip()
    match = SUBJECT_ID_RE.search(subject_url)
    subject_id = match.group(1) if match else "douban-cover"

    try:
        html = fetch_text(subject_url)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "error": f"failed to fetch subject page: {exc}"}, ensure_ascii=False))
        return 1

    image_match = DOUBAN_OG_IMAGE_RE.search(html)
    if image_match is None:
        print(json.dumps({"ok": False, "error": "og:image not found on Douban page"}, ensure_ascii=False))
        return 1

    cover_url = unescape(image_match.group(1))
    output_dir = Path("/tmp/notion-reading-list-covers")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"douban-{subject_id}{resolve_extension(cover_url)}"

    try:
        data = download_binary(cover_url, referer=subject_url)
        output_path.write_bytes(data)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "error": f"failed to download cover: {exc}"}, ensure_ascii=False))
        return 1

    payload = {
        "ok": True,
        "subject_url": subject_url,
        "cover_url": cover_url,
        "path": os.fspath(output_path),
    }
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

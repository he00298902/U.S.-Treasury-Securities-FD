"""News RSS crawler. One feed for now (Fed press_all); extend FEEDS list to add more."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone

import feedparser
import pandas as pd

FEEDS: list[tuple[str, str]] = [
    ("fed_press", "https://www.federalreserve.gov/feeds/press_all.xml"),
]
HTML_TAG_RE = re.compile(r"<[^>]+>")


def _clean(text: str) -> str:
    return HTML_TAG_RE.sub("", text or "").strip()


def _entry_published(entry) -> datetime:
    if entry.get("published_parsed"):
        return datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
    return datetime.now(timezone.utc)


def fetch_news_items() -> pd.DataFrame:
    """Pull all configured RSS feeds; return one DataFrame ready for merge_doc_table."""
    rows: list[dict] = []
    fetched_at = pd.Timestamp(datetime.now(timezone.utc))
    for source, url in FEEDS:
        feed = feedparser.parse(url)
        for entry in feed.entries:
            link = entry.get("link", "")
            if not link:
                continue
            doc_id = hashlib.sha1(link.encode("utf-8")).hexdigest()[:16]
            rows.append({
                "id": doc_id,
                "published_at": pd.Timestamp(_entry_published(entry)),
                "title": _clean(entry.get("title", "")),
                "url": link,
                "summary_en": _clean(entry.get("summary", "")),
                "source": source,
                "fetched_at": fetched_at,
            })
    return pd.DataFrame(rows)

"""FOMC statement crawler. Discovers via Fed RSS, fetches HTML, extracts body text."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone

import feedparser
import httpx
import pandas as pd
from bs4 import BeautifulSoup

FED_MONETARY_RSS = "https://www.federalreserve.gov/feeds/press_monetary.xml"
FOMC_TITLE_RE = re.compile(r"FOMC\s+statement", re.IGNORECASE)
HTTP_TIMEOUT = 30.0
USER_AGENT = "fdash-etl/0.3 (+local-dev)"


def _entry_published(entry) -> datetime:
    if entry.get("published_parsed"):
        return datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
    return datetime.now(timezone.utc)


def _extract_body(html: str) -> str:
    """Strip federalreserve.gov press-release HTML down to readable text."""
    soup = BeautifulSoup(html, "lxml")
    body = soup.find("div", {"id": "article"}) or soup.find("div", class_="col-xs-12 col-sm-8 col-md-8")
    if body is None:
        body = soup.body or soup
    for tag in body.find_all(["script", "style", "nav", "aside"]):
        tag.decompose()
    text = body.get_text("\n", strip=True)
    return re.sub(r"\n{3,}", "\n\n", text)


def fetch_fomc_documents() -> pd.DataFrame:
    """Return DataFrame of recent FOMC statements with full HTML + extracted text.

    Walks every entry the Fed RSS feed serves (typically 25-50 most recent) and
    keeps the ones whose title matches `FOMC_TITLE_RE`. Dedup by URL hash is done
    downstream by `merge_doc_table` so re-runs are cheap.
    """
    feed = feedparser.parse(FED_MONETARY_RSS)
    rows: list[dict] = []
    with httpx.Client(timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT}) as client:
        for entry in feed.entries:
            title = entry.get("title", "")
            if not FOMC_TITLE_RE.search(title):
                continue
            url = entry.get("link", "")
            published = _entry_published(entry)
            doc_id = hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]
            try:
                r = client.get(url)
                r.raise_for_status()
                html = r.text
                text = _extract_body(html)
            except Exception as e:
                html = ""
                text = f"[fetch error] {e}"
            rows.append({
                "id": doc_id,
                "published_at": pd.Timestamp(published),
                "title": title,
                "url": url,
                "html": html,
                "text": text,
                "fetched_at": pd.Timestamp(datetime.now(timezone.utc)),
            })
    return pd.DataFrame(rows)

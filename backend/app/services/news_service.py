"""Reads public news feeds. Nothing here calls the AI model or the database."""
import hashlib
import html
import logging
import re
from calendar import timegm
from datetime import datetime, timedelta, timezone

import feedparser
import httpx

logger = logging.getLogger(__name__)

NEWS_FEEDS = {
    "gCaptain": "https://gcaptain.com/feed/",
    "Splash247": "https://splash247.com/feed/",
    "Maritime Executive": "https://maritime-executive.com/articles.rss",
    "BBC World": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "GDACS": "https://www.gdacs.org/xml/rss.xml"
}

MAX_AGE = timedelta(days=3)
MAX_SUMMARY_LENGTH = 1000


def fetch_news() -> tuple[list[dict], list[str]]:
    """Returns the recent items and the names of the feeds that failed."""
    items = []
    failed = []

    with httpx.Client(
        timeout=20,
        follow_redirects=True,
        headers={"User-Agent": "CrisisPilot/0.1"}
    ) as http:
        for source, url in NEWS_FEEDS.items():
            try:
                response = http.get(url)
                response.raise_for_status()
                items.extend(parse_feed(source, response.content))
            except (httpx.HTTPError, ValueError) as error:
                logger.warning("News feed %s failed: %s", source, type(error).__name__)
                failed.append(source)

    return items, failed


def parse_feed(source: str, content: bytes) -> list[dict]:
    feed = feedparser.parse(content)
    if not feed.entries and feed.bozo:
        raise ValueError("not a readable feed")

    oldest = datetime.now(timezone.utc) - MAX_AGE
    items = []

    for entry in feed.entries:
        published = entry.get("published_parsed") or entry.get("updated_parsed")
        title = clean_text(entry.get("title", ""))
        link = entry.get("link", "")

        # Only web links may reach the interface.
        if not published or not title or not link.startswith(("http://", "https://")):
            continue

        published_at = datetime.fromtimestamp(timegm(published), timezone.utc)
        if published_at < oldest:
            continue

        # GDACS marks events without expected humanitarian impact as Green.
        if entry.get("gdacs_alertlevel") == "Green":
            continue

        items.append({
            "_id": hashlib.sha256(link.encode()).hexdigest()[:24],
            "source": source,
            "title": title,
            "summary": clean_text(entry.get("summary", ""))[:MAX_SUMMARY_LENGTH],
            "link": link,
            "published_at": published_at,
            "relevant": None,
            "event_id": None
        })

    return items


def clean_text(text: str) -> str:
    without_tags = re.sub(r"<[^>]+>", " ", text)
    return " ".join(html.unescape(without_tags).split())

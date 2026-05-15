import httpx
import logging
from typing import List
from datetime import datetime

from bs4 import BeautifulSoup
from models.schemas import OsintResult, SourceType, Relevance, SearchCategory
from services.osint.base import BaseOsintConnector

logger = logging.getLogger(__name__)

# Verified working Ecuador RSS feeds
ECUADOR_RSS_FEEDS = [
    ("El Comercio (Ecuador)",   "https://www.elcomercio.com/feed/"),
    ("Confirmado (Ecuador)",    "https://confirmado.net/feed/"),
]


def _item_text(item, tag: str) -> str:
    el = item.find(tag)
    if el is None:
        return ""
    return el.get_text(strip=True)


def _build_word_set(terms: List[str]) -> set:
    words: set = set()
    for t in terms:
        words.add(t.lower())           # full phrase
        for word in t.lower().split():
            if len(word) > 3:          # skip very short words
                words.add(word)
    return words


def _score_item(title: str, description: str, word_set: set) -> bool:
    haystack = (title + " " + description).lower()
    return any(w in haystack for w in word_set)


class EcuadorRssConnector(BaseOsintConnector):
    source_name = "Medios Ecuador (RSS)"
    source_type = SourceType.NEWS
    source_icon = "📡"

    async def search(
        self, query: str, category: SearchCategory, max_results: int
    ) -> List[OsintResult]:
        terms = [t.strip() for t in query.split(",") if t.strip()]
        word_set = _build_word_set(terms)
        results: List[OsintResult] = []

        headers = {
            "User-Agent": "Mozilla/5.0 (compatible; OSINT-Monitor/1.0)",
            "Accept": "application/rss+xml, application/xml, text/xml, */*",
        }

        async with httpx.AsyncClient(
            timeout=12.0,
            headers=headers,
            follow_redirects=True,
        ) as client:
            for feed_name, feed_url in ECUADOR_RSS_FEEDS:
                if len(results) >= max_results:
                    break
                try:
                    resp = await client.get(feed_url)
                    resp.raise_for_status()
                    soup = BeautifulSoup(resp.content, "lxml-xml")
                    items = soup.find_all("item")

                    for item in items:
                        title = _item_text(item, "title")
                        link = _item_text(item, "link")
                        desc = _item_text(item, "description")
                        pub_date = _item_text(item, "pubDate")

                        if not _score_item(title, desc, word_set):
                            continue

                        results.append(
                            OsintResult(
                                source=feed_name,
                                source_type=self.source_type,
                                source_icon=self.source_icon,
                                title=title,
                                description=desc[:300] if desc else f"Artículo de {feed_name}",
                                url=link,
                                relevance=Relevance.HIGH,
                                metadata={
                                    "feed": feed_name,
                                    "feed_url": feed_url,
                                    "pub_date": pub_date,
                                },
                                found_at=datetime.utcnow(),
                            )
                        )
                        if len(results) >= max_results:
                            break

                except Exception as e:
                    logger.warning(f"RSS {feed_name}: {e}")

        return results

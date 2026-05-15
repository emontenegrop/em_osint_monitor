import asyncio
import logging
from typing import List
from datetime import datetime

import httpx
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS
from models.schemas import OsintResult, SourceType, Relevance, SearchCategory

logger = logging.getLogger(__name__)

# Common browser User-Agent to avoid bot detection
_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


# ── DuckDuckGo ────────────────────────────────────────────────────────────────

def _ddg_text_search(dork: str, max_results: int):
    """Returns list of results, or None if rate-limited on all backends."""
    ratelimited_count = 0
    for backend in ("html", "lite", "api"):
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(dork, max_results=max_results, backend=backend))
                if results:
                    return results
        except Exception as e:
            err = str(e)
            if "Ratelimit" in err or "202" in err:
                ratelimited_count += 1
                logger.warning(f"DDG rate-limited [{backend}] for '{dork}'")
            else:
                logger.warning(f"DDG text search failed [{backend}] for '{dork}': {e}")
    if ratelimited_count == 3:
        return None   # all backends rate-limited — signal to caller
    return []


def _ddg_news_search(query: str, max_results: int) -> list:
    try:
        with DDGS() as ddgs:
            return list(ddgs.news(query, max_results=max_results))
    except Exception as e:
        logger.warning(f"DDG news search failed for '{query}': {e}")
        return []


DDG_RATELIMITED: bool = False  # module-level flag so orchestrator can read it


async def search_with_dorks(
    dorks: List[str],
    category: SearchCategory,
    max_results_per_dork: int = 5,
) -> List[OsintResult]:
    global DDG_RATELIMITED
    results: List[OsintResult] = []
    seen_urls: set = set()
    DDG_RATELIMITED = False

    for dork in dorks:
        raw_list = await asyncio.to_thread(_ddg_text_search, dork, max_results_per_dork)
        if raw_list is None:          # sentinel from rate-limit
            DDG_RATELIMITED = True
            break
        for item in raw_list:
            url = item.get("href", "")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            results.append(
                OsintResult(
                    source="DuckDuckGo + Google Dorks",
                    source_type=SourceType.WEB,
                    source_icon="🌐",
                    title=item.get("title", "Sin título"),
                    description=item.get("body", "")[:400],
                    url=url,
                    dork_used=dork,
                    relevance=Relevance.MEDIUM,
                    metadata={"engine": "DuckDuckGo", "dork": dork},
                    found_at=datetime.utcnow(),
                )
            )
        if len(results) >= max_results_per_dork * 4:
            break
        await asyncio.sleep(1.2)

    return results


async def search_news(query: str, max_results: int = 10) -> List[OsintResult]:
    raw = await asyncio.to_thread(_ddg_news_search, query, max_results)
    results = []
    for item in raw:
        results.append(
            OsintResult(
                source="DuckDuckGo News",
                source_type=SourceType.NEWS,
                source_icon="📰",
                title=item.get("title", "Sin título"),
                description=item.get("body", "")[:400],
                url=item.get("url", ""),
                relevance=Relevance.MEDIUM,
                metadata={
                    "published": item.get("date", ""),
                    "news_source": item.get("source", ""),
                    "image": item.get("image", ""),
                },
                found_at=datetime.utcnow(),
            )
        )
    return results


# ── Bing Search ───────────────────────────────────────────────────────────────
# Bing does not block scraping as aggressively as Google and supports regional search

async def _bing_scrape(query: str, max_results: int, region: str = "ec") -> list:
    """Scrape Bing search results with a real browser User-Agent."""
    params = {
        "q": query,
        "setlang": "es",
        "cc": region.upper(),
        "count": max_results,
        "first": 1,
    }
    headers = {
        "User-Agent": _UA,
        "Accept-Language": "es-EC,es;q=0.9,en;q=0.8",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    try:
        async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=15.0) as client:
            resp = await client.get("https://www.bing.com/search", params=params)
            resp.raise_for_status()
    except Exception as e:
        logger.warning(f"Bing request failed for '{query}': {e}")
        return []

    soup = BeautifulSoup(resp.text, "lxml")
    items = []
    for li in soup.select("li.b_algo")[:max_results]:
        a_tag = li.select_one("h2 a")
        caption = li.select_one(".b_caption p") or li.select_one("p")
        if not a_tag:
            continue
        title = a_tag.get_text(strip=True)
        url = a_tag.get("href", "")
        description = caption.get_text(strip=True) if caption else ""
        if url and title:
            items.append({"title": title, "url": url, "description": description})

    return items


async def search_bing(query: str, max_results: int = 10) -> List[OsintResult]:
    """Search Bing with Ecuador regional priority."""
    # Run two queries: plain and with Ecuador qualifier
    queries = [query]
    if "ecuador" not in query.lower():
        queries.append(f"{query} Ecuador")

    results: List[OsintResult] = []
    seen_urls: set = set()

    for q in queries:
        raw = await _bing_scrape(q, max_results, region="ec")
        for item in raw:
            url = item["url"]
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            results.append(
                OsintResult(
                    source="Bing Search (Ecuador)",
                    source_type=SourceType.WEB,
                    source_icon="🔎",
                    title=item["title"],
                    description=item["description"][:400],
                    url=url,
                    relevance=Relevance.MEDIUM,
                    metadata={"engine": "Bing", "query": q, "region": "EC"},
                    found_at=datetime.utcnow(),
                )
            )
        if len(results) >= max_results:
            break

    return results

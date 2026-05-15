import asyncio
import logging
import time
from typing import List, Dict, Tuple
from datetime import datetime

from models.schemas import (
    OsintResult,
    SearchRequest,
    SearchResponse,
    SourceStatus,
    SearchCategory,
)
from services.dork_generator import generate_dorks, parse_terms
from services.web_search import search_with_dorks, search_news, search_bing, DDG_RATELIMITED
from services.osint.opensanctions import OpenSanctionsConnector
from services.osint.sercop import SercopConnector
from services.osint.supercias import SuperciasConnector
from services.osint.whois_lookup import WhoisConnector
from services.osint.gdelt_news import GdeltNewsConnector
from services.osint.ecuador_rss import EcuadorRssConnector
from services.osint.ocds import OcdsConnector

logger = logging.getLogger(__name__)


OSINT_CONNECTORS = [
    OpenSanctionsConnector(),
    OcdsConnector(),
    SercopConnector(),
    SuperciasConnector(),
    WhoisConnector(),
    GdeltNewsConnector(),
    EcuadorRssConnector(),
]


async def _run_connector(
    connector, query: str, category: SearchCategory, max_results: int
) -> Tuple[str, List[OsintResult], SourceStatus]:
    source = connector.source_name
    try:
        results = await connector.search(query, category, max_results)
        return source, results, SourceStatus(
            source=source,
            source_type=connector.source_type,
            status="ok",
            results_count=len(results),
        )
    except Exception as e:
        logger.error(f"Connector '{source}' failed: {e}")
        return source, [], SourceStatus(
            source=source,
            source_type=connector.source_type,
            status="error",
            results_count=0,
            error_message=str(e),
        )


async def run_search(request: SearchRequest) -> SearchResponse:
    start = time.time()
    query = request.query.strip()
    category = request.category
    max_results = request.max_results

    terms = parse_terms(query)
    primary_term = terms[0]

    dorks = generate_dorks(query, category, max_dorks=10)

    # News query combines all terms for richer coverage
    news_query = " ".join(terms) if len(terms) > 1 else query

    # Bing query adds Ecuador context for better regional coverage
    bing_query = f"{primary_term} Ecuador" if "ecuador" not in query.lower() else primary_term

    # Web search (DDG + Dorks) and Bing can run concurrently;
    # DDG news and OSINT connectors run concurrently with them
    web_task = asyncio.create_task(
        search_with_dorks(dorks, category, max_results_per_dork=5)
    )
    bing_task = asyncio.create_task(
        search_bing(bing_query, max_results=max_results)
    )
    news_task = asyncio.create_task(
        search_news(news_query, max_results=max_results)
    )
    connector_tasks = [
        asyncio.create_task(_run_connector(c, query, category, max_results))
        for c in OSINT_CONNECTORS
        if c.is_available()
    ]

    web_results, bing_results, news_results = await asyncio.gather(
        web_task, bing_task, news_task
    )
    connector_outcomes = await asyncio.gather(*connector_tasks, return_exceptions=True)

    # ── Aggregate ──────────────────────────────────────────────────────────────
    all_results: List[OsintResult] = []
    results_by_source: Dict[str, List[OsintResult]] = {}
    sources_status: List[SourceStatus] = []

    def _add(source_name: str, source_type: str, items: List[OsintResult]) -> None:
        results_by_source[source_name] = items
        all_results.extend(items)
        sources_status.append(SourceStatus(
            source=source_name,
            source_type=source_type,
            status="ok",
            results_count=len(items),
        ))

    import services.web_search as _ws
    ddg_status = "rate_limited" if _ws.DDG_RATELIMITED else "ok"
    ddg_note = "DuckDuckGo está temporalmente limitado por el número de peticiones. Espera unos minutos e intenta de nuevo." if _ws.DDG_RATELIMITED else None

    results_by_source["DuckDuckGo + Google Dorks"] = web_results
    all_results.extend(web_results)
    sources_status.append(SourceStatus(
        source="DuckDuckGo + Google Dorks",
        source_type="web",
        status=ddg_status,
        results_count=len(web_results),
        error_message=ddg_note,
    ))

    _add("Bing Search (Ecuador)", "web", bing_results)
    _add("DuckDuckGo News", "news", news_results)

    for outcome in connector_outcomes:
        if isinstance(outcome, Exception):
            continue
        source_name, source_results, status = outcome
        results_by_source[source_name] = source_results
        all_results.extend(source_results)
        sources_status.append(status)

    duration_ms = int((time.time() - start) * 1000)

    return SearchResponse(
        query=query,
        category=category,
        dorks_used=dorks,
        total_results=len(all_results),
        results=all_results,
        results_by_source=results_by_source,
        sources_status=sources_status,
        search_duration_ms=duration_ms,
        timestamp=datetime.utcnow(),
    )

import httpx
import logging
from typing import List
from datetime import datetime

from models.schemas import OsintResult, SourceType, Relevance, SearchCategory
from services.osint.base import BaseOsintConnector

logger = logging.getLogger(__name__)

GDELT_URL = "https://api.gdeltproject.org/api/v2/doc/doc"


class GdeltNewsConnector(BaseOsintConnector):
    source_name = "GDELT News Database"
    source_type = SourceType.NEWS
    source_icon = "🗞️"

    async def search(
        self, query: str, category: SearchCategory, max_results: int
    ) -> List[OsintResult]:
        params = {
            "query": query,
            "mode": "artlist",
            "maxrecords": min(max_results, 25),
            "sort": "HybridRel",
            "format": "json",
            "timespan": "2years",
        }

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(GDELT_URL, params=params)
                resp.raise_for_status()
                data = resp.json()
        except Exception as e:
            logger.warning(f"GDELT error: {e}")
            return []

        articles = data.get("articles", [])
        results = []
        for art in articles:
            url = art.get("url", "")
            title = art.get("title", "")
            if not url or not title:
                continue

            domain = art.get("domain", "")
            date_str = art.get("seendate", "")
            country = art.get("sourcecountry", "")
            lang = art.get("language", "")

            desc_parts = []
            if domain:
                desc_parts.append(f"Fuente: {domain}")
            if country:
                desc_parts.append(f"País: {country}")
            if date_str:
                desc_parts.append(f"Fecha: {date_str[:10]}")

            results.append(
                OsintResult(
                    source=self.source_name,
                    source_type=self.source_type,
                    source_icon=self.source_icon,
                    title=title,
                    description=" | ".join(desc_parts),
                    url=url,
                    relevance=Relevance.HIGH if country in ("Ecuador", "Colombia") else Relevance.MEDIUM,
                    metadata={
                        "domain": domain,
                        "country": country,
                        "language": lang,
                        "date": date_str[:10] if date_str else "",
                        "social_share": art.get("socialshare", 0),
                    },
                    found_at=datetime.utcnow(),
                )
            )

        return results

import httpx
import logging
from typing import List
from datetime import datetime

from models.schemas import OsintResult, SourceType, Relevance, SearchCategory
from services.osint.base import BaseOsintConnector

logger = logging.getLogger(__name__)

OCDS_SEARCH_URL = "https://datosabiertos.compraspublicas.gob.ec/PLATAFORMA/api/search_ocds"
OCDS_RECORD_URL = "https://datosabiertos.compraspublicas.gob.ec/PLATAFORMA/api/record"


class OcdsConnector(BaseOsintConnector):
    source_name = "OCDS — Contratación Abierta Ecuador"
    source_type = SourceType.CONTRACTS
    source_icon = "🏛️"

    async def search(
        self, query: str, category: SearchCategory, max_results: int
    ) -> List[OsintResult]:
        terms = [t.strip() for t in query.split(",") if t.strip()]
        primary = terms[0]

        if len(primary) < 3:
            return []

        # For non-contracting categories, return fewer results to avoid noise
        if category not in (SearchCategory.PUBLIC_CONTRACTS, SearchCategory.COMPANY):
            max_results = min(max_results, 3)

        current_year = datetime.utcnow().year
        years_back = 4 if category == SearchCategory.PUBLIC_CONTRACTS else 2
        results: List[OsintResult] = []

        for year in range(current_year, max(current_year - years_back, 2014), -1):
            if len(results) >= max_results:
                break
            batch = await self._search_year(primary, year, max_results - len(results))
            results.extend(batch)

        return results[:max_results]

    async def _search_year(self, search: str, year: int, limit: int) -> List[OsintResult]:
        params = {"year": year, "search": search, "page": 1}
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(OCDS_SEARCH_URL, params=params)
                if resp.status_code != 200:
                    logger.warning(f"OCDS API returned {resp.status_code} for year={year}")
                    return []
                data = resp.json()
        except Exception as e:
            logger.warning(f"OCDS API error (year={year}): {e}")
            return []

        results = []
        for item in data.get("data", [])[:limit]:
            ocid = item.get("ocid", "")
            raw_title = item.get("title") or item.get("description", "Sin título")
            description = item.get("description", "")
            buyer = item.get("buyerName", "")
            supplier = item.get("single_provider", "")
            internal_type = item.get("internal_type", "")
            date_str = item.get("date", "")

            desc_parts = []
            if buyer:
                desc_parts.append(f"Entidad: {buyer}")
            if supplier:
                desc_parts.append(f"Proveedor: {supplier}")
            if internal_type:
                desc_parts.append(f"Tipo: {internal_type}")
            if date_str:
                desc_parts.append(f"Fecha: {date_str[:10]}")
            if description and description[:120] != raw_title[:120]:
                desc_parts.append(description[:300])

            url = f"{OCDS_RECORD_URL}?ocid={ocid}" if ocid else OCDS_SEARCH_URL

            results.append(OsintResult(
                source=self.source_name,
                source_type=self.source_type,
                source_icon=self.source_icon,
                title=f"[{year}] {raw_title}"[:150],
                description=" | ".join(desc_parts),
                url=url,
                relevance=Relevance.HIGH,
                metadata={
                    "ocid": ocid,
                    "entidad": buyer,
                    "buyerId": item.get("buyerId", ""),
                    "proveedor": supplier,
                    "tipo": internal_type,
                    "fecha": date_str[:10] if date_str else "",
                    "anio": str(year),
                },
                found_at=datetime.utcnow(),
            ))

        return results

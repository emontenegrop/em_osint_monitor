import httpx
import logging
from typing import List
from datetime import datetime
from bs4 import BeautifulSoup

from models.schemas import OsintResult, SourceType, Relevance, SearchCategory
from services.osint.base import BaseOsintConnector

logger = logging.getLogger(__name__)

# Supercias — Superintendencia de Compañías, Valores y Seguros Ecuador
SUPERCIAS_SEARCH_URL = "https://appscvs.supercias.gob.ec/rankingMercantil/"


class SuperciasConnector(BaseOsintConnector):
    source_name = "Supercias — Registro Empresarial Ecuador"
    source_type = SourceType.CORPORATE
    source_icon = "🏢"

    async def search(
        self, query: str, category: SearchCategory, max_results: int
    ) -> List[OsintResult]:
        if category == SearchCategory.PERSON:
            return []

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml,*/*",
            "Referer": "https://appscvs.supercias.gob.ec/",
        }

        # Supercias search form POST
        form_data = {
            "nombre": query,
            "tipo": "1",  # search by name
            "btn_buscar": "Buscar",
        }

        try:
            async with httpx.AsyncClient(
                headers=headers, follow_redirects=True, timeout=15.0
            ) as client:
                resp = await client.post(SUPERCIAS_SEARCH_URL, data=form_data)
                resp.raise_for_status()
                soup = BeautifulSoup(resp.text, "lxml")
        except Exception as e:
            logger.warning(f"Supercias error: {e}")
            return []

        results = []
        # Parse results table
        table = soup.find("table", {"id": "tablaResultados"}) or soup.find("table")
        if not table:
            return []

        rows = table.find_all("tr")[1:]  # skip header
        for row in rows[:max_results]:
            cells = row.find_all("td")
            if len(cells) < 3:
                continue

            razon_social = cells[0].get_text(strip=True) if len(cells) > 0 else ""
            ruc = cells[1].get_text(strip=True) if len(cells) > 1 else ""
            estado = cells[2].get_text(strip=True) if len(cells) > 2 else ""
            provincia = cells[3].get_text(strip=True) if len(cells) > 3 else ""
            tipo = cells[4].get_text(strip=True) if len(cells) > 4 else ""

            if not razon_social:
                continue

            title = f"{razon_social}" + (f" (RUC: {ruc})" if ruc else "")
            desc_parts = []
            if estado:
                desc_parts.append(f"Estado: {estado}")
            if provincia:
                desc_parts.append(f"Provincia: {provincia}")
            if tipo:
                desc_parts.append(f"Tipo: {tipo}")

            results.append(OsintResult(
                source=self.source_name,
                source_type=self.source_type,
                source_icon=self.source_icon,
                title=title,
                description=" | ".join(desc_parts) or "Empresa registrada en Supercias",
                url=SUPERCIAS_SEARCH_URL,
                relevance=Relevance.HIGH,
                metadata={
                    "razon_social": razon_social,
                    "ruc": ruc,
                    "estado": estado,
                    "provincia": provincia,
                    "tipo_compania": tipo,
                },
                found_at=datetime.utcnow(),
            ))

        return results

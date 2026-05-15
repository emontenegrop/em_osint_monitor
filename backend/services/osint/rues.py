import httpx
import logging
from typing import List
from datetime import datetime

from models.schemas import OsintResult, SourceType, Relevance, SearchCategory
from services.osint.base import BaseOsintConnector

logger = logging.getLogger(__name__)

# RUES via datos.gov.co — Registro Único Empresarial y Social
RUES_URL = "https://www.datos.gov.co/resource/7kpf-mp67.json"


class RuesConnector(BaseOsintConnector):
    source_name = "RUES — Registro Único Empresarial"
    source_type = SourceType.CORPORATE
    source_icon = "🏢"

    async def search(
        self, query: str, category: SearchCategory, max_results: int
    ) -> List[OsintResult]:
        if category == SearchCategory.PERSON:
            return []

        params = {
            "$q": query,
            "$limit": max_results,
        }

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(RUES_URL, params=params)
                resp.raise_for_status()
                data = resp.json()
        except Exception as e:
            logger.warning(f"RUES error: {e}")
            return []

        results = []
        for item in data:
            razon = item.get("razon_social", item.get("nombre_comercial", ""))
            nit = item.get("nit", "")
            estado = item.get("estado_matricula", item.get("estado", ""))
            ciudad = item.get("ciudad", item.get("municipio", ""))
            camara = item.get("camara_comercio", "")
            actividad = item.get("descripcion_actividad_economica", "")

            if not razon:
                continue

            title = f"{razon}" + (f" (NIT: {nit})" if nit else "")
            desc_parts = []
            if estado:
                desc_parts.append(f"Estado: {estado}")
            if ciudad:
                desc_parts.append(f"Ciudad: {ciudad}")
            if camara:
                desc_parts.append(f"Cámara: {camara}")
            if actividad:
                desc_parts.append(f"Actividad: {actividad[:100]}")

            results.append(
                OsintResult(
                    source=self.source_name,
                    source_type=self.source_type,
                    source_icon=self.source_icon,
                    title=title,
                    description=" | ".join(desc_parts) or "Empresa registrada en RUES",
                    url="https://www.rues.org.co/",
                    relevance=Relevance.HIGH,
                    metadata={
                        "nit": nit,
                        "razon_social": razon,
                        "estado": estado,
                        "ciudad": ciudad,
                        "camara_comercio": camara,
                        "actividad_economica": actividad,
                        "tipo_empresa": item.get("tipo_empresa", ""),
                    },
                    found_at=datetime.utcnow(),
                )
            )

        return results

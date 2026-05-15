import httpx
import logging
from typing import List
from datetime import datetime

from models.schemas import OsintResult, SourceType, Relevance, SearchCategory
from services.osint.base import BaseOsintConnector

logger = logging.getLogger(__name__)

# SERCOP - Sistema de Contratación Pública Ecuador
# Dataset público disponible en datos.gob.ec vía Socrata
SERCOP_URL = "https://datosabiertos.compraspublicas.gob.ec/PLATAFORMA/api/v1/search"

# Fallback: buscar en el portal SERCOP vía datos abiertos Ecuador
DATOS_EC_URL = "https://datos.gob.ec/api/3/action/datastore_search"


class SercopConnector(BaseOsintConnector):
    source_name = "SERCOP — Contratación Pública Ecuador"
    source_type = SourceType.CONTRACTS
    source_icon = "📋"

    async def search(
        self, query: str, category: SearchCategory, max_results: int
    ) -> List[OsintResult]:
        results: List[OsintResult] = []

        # Intentar API SERCOP directa
        results = await self._search_sercop_api(query, max_results)
        if not results:
            results = await self._search_sercop_fallback(query, max_results)

        return results

    async def _search_sercop_api(self, query: str, max_results: int) -> List[OsintResult]:
        params = {
            "q": query,
            "size": max_results,
        }
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(SERCOP_URL, params=params)
                if resp.status_code != 200:
                    return []
                data = resp.json()
        except Exception as e:
            logger.warning(f"SERCOP API error: {e}")
            return []

        results = []
        for item in data.get("data", data.get("results", [])):
            nombre = item.get("nombre_proceso", item.get("objeto_contratacion", ""))
            entidad = item.get("entidad_contratante", item.get("nombre_entidad", ""))
            proveedor = item.get("proveedor", item.get("nombre_proveedor", ""))
            valor = item.get("valor_contrato", item.get("monto", ""))
            estado = item.get("estado", "")
            fecha = item.get("fecha_publicacion", item.get("fecha", ""))
            proceso_id = item.get("codigo_proceso", item.get("id", ""))

            title = (nombre or f"Contrato — {entidad}")[:120]
            desc_parts = []
            if entidad:
                desc_parts.append(f"Entidad: {entidad}")
            if proveedor:
                desc_parts.append(f"Proveedor: {proveedor}")
            if valor:
                desc_parts.append(f"Valor: ${valor}")
            if estado:
                desc_parts.append(f"Estado: {estado}")
            if fecha:
                desc_parts.append(f"Fecha: {str(fecha)[:10]}")

            results.append(OsintResult(
                source=self.source_name,
                source_type=self.source_type,
                source_icon=self.source_icon,
                title=title,
                description=" | ".join(desc_parts),
                url=f"https://www.compraspublicas.gob.ec/ProcesoContratacion/compras/PC/informacionProcesoContratacion2.cpe?idSoliCompra={proceso_id}" if proceso_id else "https://www.compraspublicas.gob.ec",
                relevance=Relevance.HIGH,
                metadata={
                    "entidad": entidad,
                    "proveedor": proveedor,
                    "valor": str(valor),
                    "estado": estado,
                    "fecha": str(fecha)[:10] if fecha else "",
                    "proceso_id": str(proceso_id),
                },
                found_at=datetime.utcnow(),
            ))

        return results

    async def _search_sercop_fallback(self, query: str, max_results: int) -> List[OsintResult]:
        """Fallback: buscar en datos.gob.ec dataset de contratación."""
        # Dataset ID del SERCOP en el portal de datos abiertos de Ecuador
        resource_id = "c2d6dd5f-3f57-4b81-b4da-1e42a0e1b3e9"
        params = {
            "resource_id": resource_id,
            "q": query,
            "limit": max_results,
        }
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(DATOS_EC_URL, params=params)
                resp.raise_for_status()
                data = resp.json()
        except Exception as e:
            logger.warning(f"SERCOP fallback error: {e}")
            return []

        results = []
        for item in data.get("result", {}).get("records", []):
            title = item.get("OBJETO_CONTRATACION", item.get("NOMBRE_PROCESO", ""))[:120]
            entidad = item.get("ENTIDAD_CONTRATANTE", "")
            valor = item.get("VALOR_CONTRATO", "")
            estado = item.get("ESTADO", "")
            fecha = item.get("FECHA_PUBLICACION", "")

            if not title:
                continue

            desc_parts = []
            if entidad:
                desc_parts.append(f"Entidad: {entidad}")
            if valor:
                desc_parts.append(f"Valor: ${valor}")
            if estado:
                desc_parts.append(f"Estado: {estado}")
            if fecha:
                desc_parts.append(f"Fecha: {str(fecha)[:10]}")

            results.append(OsintResult(
                source=self.source_name,
                source_type=self.source_type,
                source_icon=self.source_icon,
                title=title,
                description=" | ".join(desc_parts),
                url="https://www.compraspublicas.gob.ec",
                relevance=Relevance.HIGH,
                metadata={k: str(v) for k, v in item.items()},
                found_at=datetime.utcnow(),
            ))

        return results

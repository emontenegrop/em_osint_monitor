import httpx
import logging
from typing import List
from datetime import datetime

from models.schemas import OsintResult, SourceType, Relevance, SearchCategory
from services.osint.base import BaseOsintConnector

logger = logging.getLogger(__name__)

# SECOP II — Colombia Compra Eficiente (Socrata open data API)
SECOP_URL = "https://www.datos.gov.co/resource/jbjy-vk9h.json"


class SecopConnector(BaseOsintConnector):
    source_name = "SECOP II — Contratación Pública Colombia"
    source_type = SourceType.CONTRACTS
    source_icon = "📋"

    async def search(
        self, query: str, category: SearchCategory, max_results: int
    ) -> List[OsintResult]:
        params = {
            "$q": query,
            "$limit": max_results,
            "$order": "fecha_de_firma DESC",
        }

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(SECOP_URL, params=params)
                resp.raise_for_status()
                data = resp.json()
        except Exception as e:
            logger.warning(f"SECOP error: {e}")
            return []

        results = []
        for item in data:
            entidad = item.get("nombre_entidad", "Entidad desconocida")
            proveedor = item.get("nombre_del_proveedor", "")
            descripcion = item.get("descripcion_del_proceso", "")
            valor = item.get("valor_del_contrato", item.get("valor_contrato", ""))
            estado = item.get("estado_del_proceso", "")
            fecha = item.get("fecha_de_firma", item.get("fecha_firma", ""))
            proceso_id = item.get("id_del_proceso", item.get("referencia_del_contrato", ""))

            title = descripcion[:100] if descripcion else f"Contrato — {entidad}"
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

            results.append(
                OsintResult(
                    source=self.source_name,
                    source_type=self.source_type,
                    source_icon=self.source_icon,
                    title=title,
                    description=" | ".join(desc_parts),
                    url=f"https://www.contratos.gov.co/consultas/detalleProceso.do?numConstancia={proceso_id}"
                    if proceso_id
                    else "https://www.contratos.gov.co",
                    relevance=Relevance.HIGH,
                    metadata={
                        "entidad": entidad,
                        "proveedor": proveedor,
                        "valor": valor,
                        "estado": estado,
                        "fecha_firma": str(fecha)[:10] if fecha else "",
                        "proceso_id": proceso_id,
                        "modalidad": item.get("modalidad_de_contratacion", ""),
                        "tipo_contrato": item.get("tipo_de_contrato", ""),
                    },
                    found_at=datetime.utcnow(),
                )
            )

        return results

import httpx
import logging
from typing import List
from datetime import datetime

from models.schemas import OsintResult, SourceType, Relevance, SearchCategory
from services.osint.base import BaseOsintConnector

logger = logging.getLogger(__name__)

BASE_URL = "https://api.opensanctions.org"


class OpenSanctionsConnector(BaseOsintConnector):
    source_name = "OpenSanctions"
    source_type = SourceType.SANCTIONS
    source_icon = "🚫"

    async def search(
        self, query: str, category: SearchCategory, max_results: int
    ) -> List[OsintResult]:
        schema_map = {
            SearchCategory.PERSON: "Person",
            SearchCategory.COMPANY: "Organization",
            SearchCategory.GENERAL: None,
        }
        schema = schema_map.get(category)
        params = {"q": query, "limit": max_results}
        if schema:
            params["schema"] = schema

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(f"{BASE_URL}/search/default/", params=params)
                resp.raise_for_status()
                data = resp.json()
        except Exception as e:
            logger.warning(f"OpenSanctions error: {e}")
            return []

        results = []
        for entity in data.get("results", []):
            props = entity.get("properties", {})
            datasets = entity.get("datasets", [])
            names = props.get("name", []) or props.get("alias", [])
            title = entity.get("caption", names[0] if names else query)

            desc_parts = []
            if props.get("birthDate"):
                desc_parts.append(f"Nacimiento: {props['birthDate'][0]}")
            if props.get("nationality"):
                desc_parts.append(f"Nacionalidad: {', '.join(props['nationality'])}")
            if props.get("position"):
                desc_parts.append(f"Cargo: {', '.join(props['position'])}")
            if datasets:
                desc_parts.append(f"Encontrado en: {', '.join(datasets)}")

            results.append(
                OsintResult(
                    source=self.source_name,
                    source_type=self.source_type,
                    source_icon=self.source_icon,
                    title=title,
                    description=" | ".join(desc_parts) or "Entidad en lista de sanciones",
                    url=f"https://www.opensanctions.org/entities/{entity.get('id', '')}/",
                    relevance=Relevance.HIGH,
                    metadata={
                        "entity_id": entity.get("id"),
                        "schema": entity.get("schema"),
                        "datasets": datasets,
                        "properties": props,
                        "score": entity.get("score"),
                    },
                    found_at=datetime.utcnow(),
                )
            )

        return results

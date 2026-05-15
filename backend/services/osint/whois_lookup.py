import asyncio
import logging
import re
from typing import List
from datetime import datetime

from models.schemas import OsintResult, SourceType, Relevance, SearchCategory
from services.osint.base import BaseOsintConnector

logger = logging.getLogger(__name__)

DOMAIN_PATTERN = re.compile(
    r"^(?:[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$"
)


def _looks_like_domain(query: str) -> bool:
    return bool(DOMAIN_PATTERN.match(query.strip().lower()))


def _do_whois(domain: str) -> dict:
    try:
        import whois  # type: ignore

        w = whois.whois(domain)
        return {
            "domain_name": w.domain_name,
            "registrar": w.registrar,
            "creation_date": str(w.creation_date) if w.creation_date else None,
            "expiration_date": str(w.expiration_date) if w.expiration_date else None,
            "updated_date": str(w.updated_date) if w.updated_date else None,
            "name_servers": w.name_servers,
            "status": w.status,
            "emails": w.emails,
            "org": w.org,
            "country": w.country,
            "registrant_name": getattr(w, "name", None),
        }
    except Exception as e:
        return {"error": str(e)}


class WhoisConnector(BaseOsintConnector):
    source_name = "WHOIS / Registro de Dominio"
    source_type = SourceType.WHOIS
    source_icon = "🌐"

    async def search(
        self, query: str, category: SearchCategory, max_results: int
    ) -> List[OsintResult]:
        domain = query.strip().lower()
        # If not a domain pattern, try to extract or skip
        if not _looks_like_domain(domain):
            # For company searches, try appending common TLDs
            if category == SearchCategory.COMPANY:
                candidates = [
                    f"{domain.replace(' ', '')}.com",
                    f"{domain.replace(' ', '')}.com.co",
                    f"{domain.replace(' ', '')}.co",
                ]
            else:
                return []
        else:
            candidates = [domain]

        results = []
        for candidate in candidates[:2]:
            data = await asyncio.to_thread(_do_whois, candidate)
            if "error" in data:
                continue

            desc_parts = []
            if data.get("registrar"):
                desc_parts.append(f"Registrador: {data['registrar']}")
            if data.get("org"):
                desc_parts.append(f"Organización: {data['org']}")
            if data.get("country"):
                desc_parts.append(f"País: {data['country']}")
            if data.get("creation_date"):
                created = str(data["creation_date"])[:10]
                desc_parts.append(f"Creado: {created}")
            if data.get("emails"):
                emails = data["emails"]
                if isinstance(emails, list):
                    emails = ", ".join(emails[:2])
                desc_parts.append(f"Email: {emails}")

            results.append(
                OsintResult(
                    source=self.source_name,
                    source_type=self.source_type,
                    source_icon=self.source_icon,
                    title=f"WHOIS: {candidate}",
                    description=" | ".join(desc_parts) or "Información de registro disponible",
                    url=f"https://{candidate}",
                    relevance=Relevance.HIGH,
                    metadata=data,
                    found_at=datetime.utcnow(),
                )
            )

        return results

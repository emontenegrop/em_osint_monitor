from fastapi import APIRouter, HTTPException
from models.schemas import SearchRequest, SearchResponse
from services.search_orchestrator import run_search
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest) -> SearchResponse:
    try:
        return await run_search(request)
    except Exception as e:
        logger.error(f"Search failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sources")
async def list_sources():
    return {
        "sources": [
            {
                "id": "web",
                "name": "DuckDuckGo + Google Dorks",
                "icon": "🌐",
                "description": "Búsqueda web con dorks orientados a Ecuador (.gob.ec, .ec)",
                "free": True,
                "country": "EC",
            },
            {
                "id": "web",
                "name": "Bing Search (Ecuador)",
                "icon": "🔎",
                "description": "Bing con prioridad región Ecuador (cc=EC)",
                "free": True,
                "country": "EC",
            },
            {
                "id": "news",
                "name": "DuckDuckGo News",
                "icon": "📰",
                "description": "Noticias recientes sobre el término buscado",
                "free": True,
            },
            {
                "id": "news",
                "name": "GDELT News Database",
                "icon": "🗞️",
                "description": "Base de datos global de noticias indexadas",
                "free": True,
            },
            {
                "id": "news",
                "name": "Medios Ecuador (RSS)",
                "icon": "📡",
                "description": "El Comercio Ecuador — RSS en tiempo real",
                "free": True,
                "country": "EC",
            },
            {
                "id": "sanctions",
                "name": "OpenSanctions",
                "icon": "🚫",
                "description": "Sanciones internacionales (OFAC, ONU, UE) y PEPs",
                "free": True,
            },
            {
                "id": "contracts",
                "name": "SERCOP — Contratación Pública Ecuador",
                "icon": "📋",
                "description": "Sistema de Contratación Pública del Ecuador",
                "free": True,
                "country": "EC",
            },
            {
                "id": "corporate",
                "name": "Supercias — Registro Empresarial Ecuador",
                "icon": "🏢",
                "description": "Superintendencia de Compañías, Valores y Seguros",
                "free": True,
                "country": "EC",
            },
            {
                "id": "whois",
                "name": "WHOIS",
                "icon": "🌐",
                "description": "Registro de dominios web (prioriza .ec)",
                "free": True,
            },
        ]
    }

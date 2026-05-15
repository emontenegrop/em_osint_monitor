from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import uuid


class SearchCategory(str, Enum):
    PERSON = "person"
    COMPANY = "company"
    GENERAL = "general"
    PUBLIC_CONTRACTS = "public_contracts"


class SourceType(str, Enum):
    WEB = "web"
    SANCTIONS = "sanctions"
    CONTRACTS = "contracts"
    NEWS = "news"
    WHOIS = "whois"
    CORPORATE = "corporate"
    JUDICIAL = "judicial"


class Relevance(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class OsintResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source: str
    source_type: SourceType
    source_icon: str = "🔍"
    title: str
    description: str
    url: Optional[str] = None
    dork_used: Optional[str] = None
    relevance: Relevance = Relevance.MEDIUM
    metadata: Dict[str, Any] = Field(default_factory=dict)
    found_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        use_enum_values = True


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=200)
    category: SearchCategory
    max_results: int = Field(default=10, ge=1, le=50)


class SourceStatus(BaseModel):
    source: str
    source_type: str
    status: str  # ok | error | skipped
    results_count: int
    error_message: Optional[str] = None


class SearchResponse(BaseModel):
    query: str
    category: str
    dorks_used: List[str]
    total_results: int
    results: List[OsintResult]
    results_by_source: Dict[str, List[OsintResult]]
    sources_status: List[SourceStatus]
    search_duration_ms: int
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        use_enum_values = True

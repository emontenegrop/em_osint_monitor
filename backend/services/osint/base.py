from abc import ABC, abstractmethod
from typing import List
from models.schemas import OsintResult, SearchCategory


class BaseOsintConnector(ABC):
    source_name: str = "Unknown"
    source_type: str = "web"
    source_icon: str = "🔍"

    @abstractmethod
    async def search(
        self, query: str, category: SearchCategory, max_results: int
    ) -> List[OsintResult]:
        pass

    def is_available(self) -> bool:
        return True

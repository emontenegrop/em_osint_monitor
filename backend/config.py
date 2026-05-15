from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    backend_port: int = 8000
    frontend_port: int = 5000
    cors_origins: str = "http://localhost:5000,http://127.0.0.1:5000"

    newsapi_key: str = ""
    hunter_io_key: str = ""
    shodan_key: str = ""
    virustotal_key: str = ""

    request_timeout: int = 15
    max_results_per_source: int = 10

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",")]

    class Config:
        env_file = ".env"


settings = Settings()

from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    legacy_hub_base_url: AnyHttpUrl = "http://localhost:8000"
    legacy_hub_token: str = Field(min_length=1)
    legacy_mcp_transport: Literal["stdio", "streamable-http"] = "stdio"
    legacy_mcp_http_host: str = "127.0.0.1"
    legacy_mcp_http_port: int = Field(default=8001, ge=1, le=65535)
    legacy_mcp_request_timeout_seconds: float = Field(default=30, gt=0, le=120)


@lru_cache
def get_settings() -> Settings:
    return Settings()


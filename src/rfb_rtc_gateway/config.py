"""Configuration management for the RFB RTC Unified API Gateway."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Literal

EngineModeConfig = Literal["auto", "live", "sandbox"]


def _parse_mode(raw: str | None) -> EngineModeConfig:
    value = (raw or "auto").strip().lower()
    if value in ("auto", "live", "sandbox"):
        return value  # type: ignore[return-value]
    return "auto"


@dataclass(frozen=True)
class GatewaySettings:
    """Runtime settings loaded from environment variables."""

    rfb_mode: EngineModeConfig = "auto"
    regime_geral_url: str = "http://localhost:8080/api/calculadora"
    simples_nacional_url: str = "http://localhost:8082/api"
    danfse_url: str = "http://localhost:8081"
    http_timeout: float = 5.0
    http_retries: int = 2
    cache_ttl_seconds: int = 300
    cache_maxsize: int = 256
    gateway_api_key: str | None = None
    app_version: str = "0.1.0"

    @classmethod
    def from_env(cls) -> "GatewaySettings":
        api_key = os.getenv("GATEWAY_API_KEY", "").strip() or None
        return cls(
            rfb_mode=_parse_mode(os.getenv("RFB_MODE", "auto")),
            regime_geral_url=os.getenv(
                "RFB_REGIME_GERAL_URL", "http://localhost:8080/api/calculadora"
            ).rstrip("/"),
            simples_nacional_url=os.getenv(
                "RFB_SIMPLES_NACIONAL_URL", "http://localhost:8082/api"
            ).rstrip("/"),
            danfse_url=os.getenv("RFB_DANFSE_URL", "http://localhost:8081").rstrip("/"),
            http_timeout=float(os.getenv("RFB_HTTP_TIMEOUT", "5.0")),
            http_retries=max(0, int(os.getenv("RFB_HTTP_RETRIES", "2"))),
            cache_ttl_seconds=max(1, int(os.getenv("RFB_CACHE_TTL_SECONDS", "300"))),
            cache_maxsize=max(16, int(os.getenv("RFB_CACHE_MAXSIZE", "256"))),
            gateway_api_key=api_key,
        )

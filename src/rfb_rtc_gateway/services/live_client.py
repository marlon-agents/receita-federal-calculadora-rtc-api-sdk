"""Real async HTTP client targeting the 3 official Receita Federal RTC microservices.

Services:
1. calculadora-rtc-regime-regular (default: http://localhost:8080/api/calculadora)
2. calculadora-rtc-simples-nacional (default: http://localhost:8082/api)
3. calculadora-rtc-gerador-danfse (default: http://localhost:8081)
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx

from rfb_rtc_gateway.config import GatewaySettings
from rfb_rtc_gateway.schemas.rfb_contracts import ServiceProbeStatus


class RFBLiveUnavailableError(Exception):
    """Raised when an official RFB microservice cannot be reached or returns 5xx."""


class RFBUpstreamError(Exception):
    """Raised when an official RFB microservice returns a non-retryable 4xx response."""

    def __init__(self, status_code: int, detail: Any) -> None:
        super().__init__(f"RFB upstream returned HTTP {status_code}")
        self.status_code = status_code
        self.detail = detail


class RFBLiveClient:
    """Async httpx client with exponential-backoff retries and header propagation."""

    def __init__(
        self,
        settings: GatewaySettings,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.settings = settings
        self._external_client = client
        self._client: httpx.AsyncClient | None = client

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(
                    connect=min(2.0, self.settings.http_timeout),
                    read=self.settings.http_timeout,
                    write=self.settings.http_timeout,
                    pool=self.settings.http_timeout,
                ),
                follow_redirects=True,
            )
        return self._client

    async def aclose(self) -> None:
        if self._client is not None and self._external_client is None:
            await self._client.aclose()
            self._client = None

    @staticmethod
    def _build_headers(
        extra: dict[str, str] | None = None,
        propagate: dict[str, str] | None = None,
    ) -> dict[str, str]:
        headers: dict[str, str] = {"User-Agent": "rfb-rtc-gateway-sdk/0.1.0"}
        if propagate:
            for key in ("x-request-id", "x-correlation-id", "traceparent", "accept-language"):
                for k, v in propagate.items():
                    if k.lower() == key and v:
                        headers[k] = v
        if extra:
            headers.update(extra)
        return headers

    async def _request(
        self,
        method: str,
        url: str,
        *,
        json_body: dict[str, Any] | None = None,
        content: bytes | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        propagate_headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        client = self._get_client()
        req_headers = self._build_headers(extra=headers, propagate=propagate_headers)
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}

        last_exc: Exception | None = None
        attempts = self.settings.http_retries + 1

        for attempt in range(attempts):
            try:
                response = await client.request(
                    method=method,
                    url=url,
                    json=json_body,
                    content=content,
                    params=clean_params or None,
                    headers=req_headers,
                )
            except (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout, httpx.PoolTimeout, httpx.RemoteProtocolError) as exc:
                last_exc = exc
                if attempt < attempts - 1:
                    await asyncio.sleep(0.15 * (2**attempt))
                    continue
                raise RFBLiveUnavailableError(f"Falha ao conectar em {url}: {exc}") from exc
            except httpx.HTTPError as exc:
                raise RFBLiveUnavailableError(f"Erro HTTP em {url}: {exc}") from exc

            if response.status_code >= 500:
                last_exc = RFBLiveUnavailableError(f"RFB {url} respondeu HTTP {response.status_code}")
                if attempt < attempts - 1:
                    await asyncio.sleep(0.15 * (2**attempt))
                    continue
                raise last_exc

            if response.status_code >= 400:
                try:
                    detail: Any = response.json()
                except ValueError:
                    detail = response.text
                raise RFBUpstreamError(status_code=response.status_code, detail=detail)

            return response

        raise RFBLiveUnavailableError(f"Serviço RFB indisponível em {url}: {last_exc}")

    # -----------------------------------------------------------------------
    # 1. calculadora-rtc-regime-regular
    # -----------------------------------------------------------------------

    async def calcular_regime_geral(
        self, payload: dict[str, Any], propagate_headers: dict[str, str] | None = None
    ) -> dict[str, Any]:
        resp = await self._request(
            "POST",
            f"{self.settings.regime_geral_url}/regime-geral",
            json_body=payload,
            propagate_headers=propagate_headers,
        )
        return resp.json()

    async def observabilidade_regime_geral(
        self, payload: dict[str, Any], propagate_headers: dict[str, str] | None = None
    ) -> dict[str, Any]:
        resp = await self._request(
            "POST",
            f"{self.settings.regime_geral_url}/observabilidade/regime-geral",
            json_body=payload,
            propagate_headers=propagate_headers,
        )
        return resp.json()

    async def calcular_base_unificada(
        self, payload: dict[str, Any], propagate_headers: dict[str, str] | None = None
    ) -> dict[str, Any]:
        resp = await self._request(
            "POST",
            f"{self.settings.regime_geral_url}/base-calculo/unificada",
            json_body=payload,
            propagate_headers=propagate_headers,
        )
        return resp.json()

    async def gerar_xml(
        self, payload: dict[str, Any], propagate_headers: dict[str, str] | None = None
    ) -> dict[str, Any]:
        resp = await self._request(
            "POST",
            f"{self.settings.regime_geral_url}/xml/generate",
            json_body=payload,
            propagate_headers=propagate_headers,
        )
        return resp.json()

    async def validar_xml(
        self,
        xml_content: str,
        tipo: str = "nfe",
        subtipo: str = "grupo",
        propagate_headers: dict[str, str] | None = None,
    ) -> bool:
        resp = await self._request(
            "POST",
            f"{self.settings.regime_geral_url}/xml/validate",
            content=xml_content.encode("utf-8"),
            params={"tipo": tipo, "subtipo": subtipo},
            headers={"Content-Type": "application/xml"},
            propagate_headers=propagate_headers,
        )
        try:
            return bool(resp.json())
        except ValueError:
            return resp.text.strip().lower() == "true"

    async def dados_abertos(
        self,
        recurso: str,
        params: dict[str, str | None] | None = None,
        propagate_headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        base = (
            self.settings.simples_nacional_url
            if recurso == "atividades-simples"
            else self.settings.regime_geral_url
        )
        resp = await self._request(
            "GET",
            f"{base}/dados-abertos/{recurso}",
            params=params,
            propagate_headers=propagate_headers,
        )
        return resp.json()

    # -----------------------------------------------------------------------
    # 2. calculadora-rtc-simples-nacional
    # -----------------------------------------------------------------------

    async def observabilidade_simples_nacional(
        self, payload: dict[str, Any], propagate_headers: dict[str, str] | None = None
    ) -> dict[str, Any]:
        resp = await self._request(
            "POST",
            f"{self.settings.simples_nacional_url}/observabilidade/simples-nacional",
            json_body=payload,
            propagate_headers=propagate_headers,
        )
        return resp.json()

    async def simples_nacional_nao_assistido(
        self, payload: dict[str, Any], propagate_headers: dict[str, str] | None = None
    ) -> dict[str, Any]:
        resp = await self._request(
            "POST",
            f"{self.settings.simples_nacional_url}/nao-assistido",
            json_body=payload,
            propagate_headers=propagate_headers,
        )
        return resp.json()

    # -----------------------------------------------------------------------
    # 3. calculadora-rtc-gerador-danfse
    # -----------------------------------------------------------------------

    async def gerar_danfse_pdf(
        self,
        xml_content: str,
        stc: int = 0,
        canhoto: bool = False,
        propagate_headers: dict[str, str] | None = None,
    ) -> bytes:
        resp = await self._request(
            "POST",
            f"{self.settings.danfse_url}/danfse/pdf",
            content=xml_content.encode("utf-8"),
            params={"stc": stc, "canhoto": str(canhoto).lower()},
            headers={"Content-Type": "application/xml", "Accept": "application/pdf"},
            propagate_headers=propagate_headers,
        )
        return resp.content

    # -----------------------------------------------------------------------
    # Health Probes
    # -----------------------------------------------------------------------

    async def probe_services(self) -> list[ServiceProbeStatus]:
        targets = [
            ("calculadora-rtc-regime-regular", f"{self.settings.regime_geral_url}/actuator/health"),
            ("calculadora-rtc-simples-nacional", f"{self.settings.simples_nacional_url}/health"),
            ("calculadora-rtc-gerador-danfse", f"{self.settings.danfse_url}/health"),
        ]
        client = self._get_client()

        async def _probe(name: str, url: str) -> ServiceProbeStatus:
            start = time.perf_counter()
            try:
                resp = await client.get(url, timeout=0.6)
                elapsed = round((time.perf_counter() - start) * 1000, 2)
                ok = resp.status_code < 500
                return ServiceProbeStatus(
                    name=name,
                    url=url,
                    reachable=ok,
                    latencyMs=elapsed,
                    detail=f"HTTP {resp.status_code}",
                )
            except httpx.HTTPError as exc:
                elapsed = round((time.perf_counter() - start) * 1000, 2)
                return ServiceProbeStatus(
                    name=name,
                    url=url,
                    reachable=False,
                    latencyMs=elapsed,
                    detail=type(exc).__name__,
                )

        return list(await asyncio.gather(*(_probe(n, u) for n, u in targets)))

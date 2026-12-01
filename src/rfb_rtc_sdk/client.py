"""Typed synchronous and asynchronous Python SDK clients for RFB RTC Gateway."""

from __future__ import annotations

import os
from typing import Any

import httpx
from pydantic import BaseModel

from rfb_rtc_gateway.schemas.rfb_contracts import (
    BaseUnificadaRequest,
    BaseUnificadaResponse,
    CompararRegimesRequest,
    CompararRegimesResponse,
    DadosAbertosResponse,
    HealthResponse,
    RegimeGeralObservabilidadeResponse,
    RegimeGeralRequest,
    RegimeGeralResponse,
    SimplesNacionalNaoAssistidoRequest,
    SimplesNacionalNaoAssistidoResponse,
    SimplesNacionalObservabilidadeRequest,
    SimplesNacionalObservabilidadeResponse,
    XmlGenerateRequest,
    XmlGenerateResponse,
    XmlValidationErrorItem,
)


class RfbRtcError(Exception):
    """Base error raised by the RFB RTC SDK."""

    def __init__(self, message: str, status_code: int | None = None, detail: Any = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.detail = detail


class RfbRtcAuthError(RfbRtcError):
    """Raised on HTTP 401/403 authentication errors."""


class RfbRtcValidationError(RfbRtcError):
    """Raised on HTTP 422 XML or payload validation failures."""

    def __init__(
        self,
        message: str,
        erros: list[XmlValidationErrorItem] | list[dict[str, Any]] | None = None,
        detail: Any = None,
    ) -> None:
        super().__init__(message, status_code=422, detail=detail)
        self.erros = erros or []


def _to_dict(payload: BaseModel | dict[str, Any]) -> dict[str, Any]:
    if isinstance(payload, BaseModel):
        return payload.model_dump(exclude_none=True)
    return dict(payload)


def _handle_error_response(response: httpx.Response) -> None:
    if response.status_code < 400:
        return
    try:
        body: Any = response.json()
    except ValueError:
        body = response.text

    if response.status_code in (401, 403):
        msg = body.get("detail", "Falha de autenticação") if isinstance(body, dict) else str(body)
        raise RfbRtcAuthError(msg, status_code=response.status_code, detail=body)

    if response.status_code == 422:
        erros: list[XmlValidationErrorItem] = []
        if isinstance(body, dict) and isinstance(body.get("erros"), list):
            for item in body["erros"]:
                if isinstance(item, dict) and "codigo" in item and "mensagem" in item:
                    erros.append(XmlValidationErrorItem.model_validate(item))
        raise RfbRtcValidationError(
            f"Erro de validação (HTTP 422): {len(erros)} ocorrência(s)." if erros else f"HTTP 422: {body}",
            erros=erros,
            detail=body,
        )

    raise RfbRtcError(
        f"Erro HTTP {response.status_code} ao chamar {response.request.url}: {body}",
        status_code=response.status_code,
        detail=body,
    )


class RfbRtcClient:
    """Synchronous Python SDK client for the RFB RTC Unified API Gateway."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float = 15.0,
        engine_mode: str | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = (base_url or os.getenv("RFB_GATEWAY_URL") or "http://localhost:8000").rstrip("/")
        self.api_key = api_key if api_key is not None else (os.getenv("GATEWAY_API_KEY") or None)
        self.engine_mode = engine_mode
        self.last_engine_mode: str | None = None
        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=timeout,
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "RfbRtcClient":
        return self

    def __exit__(self, *_args: Any) -> None:
        self.close()

    def _headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        headers: dict[str, str] = {}
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        if self.engine_mode:
            headers["X-RFB-Mode"] = self.engine_mode
        if extra:
            headers.update(extra)
        return headers

    def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        content: bytes | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}
        response = self._client.request(
            method=method,
            url=path,
            json=json_body,
            content=content,
            params=clean_params or None,
            headers=self._headers(headers),
        )
        self.last_engine_mode = response.headers.get("X-RFB-Engine-Mode")
        _handle_error_response(response)
        return response

    def health(self) -> HealthResponse:
        resp = self._request("GET", "/health")
        return HealthResponse.model_validate(resp.json())

    def calcular_regime_geral(
        self, payload: RegimeGeralRequest | dict[str, Any]
    ) -> RegimeGeralResponse:
        resp = self._request("POST", "/v1/regime-geral/calcular", json_body=_to_dict(payload))
        return RegimeGeralResponse.model_validate(resp.json())

    def observabilidade_regime_geral(
        self, payload: RegimeGeralRequest | dict[str, Any]
    ) -> RegimeGeralObservabilidadeResponse:
        resp = self._request("POST", "/v1/regime-geral/observabilidade", json_body=_to_dict(payload))
        return RegimeGeralObservabilidadeResponse.model_validate(resp.json())

    def observabilidade_simples_nacional(
        self, payload: SimplesNacionalObservabilidadeRequest | dict[str, Any]
    ) -> SimplesNacionalObservabilidadeResponse:
        resp = self._request("POST", "/v1/simples-nacional/observabilidade", json_body=_to_dict(payload))
        return SimplesNacionalObservabilidadeResponse.model_validate(resp.json())

    def simples_nacional_nao_assistido(
        self, payload: SimplesNacionalNaoAssistidoRequest | dict[str, Any]
    ) -> SimplesNacionalNaoAssistidoResponse:
        resp = self._request("POST", "/v1/simples-nacional/nao-assistido", json_body=_to_dict(payload))
        return SimplesNacionalNaoAssistidoResponse.model_validate(resp.json())

    def comparar_regimes(
        self, payload: CompararRegimesRequest | dict[str, Any]
    ) -> CompararRegimesResponse:
        resp = self._request("POST", "/v1/comparar-regimes", json_body=_to_dict(payload))
        return CompararRegimesResponse.model_validate(resp.json())

    def calcular_base_unificada(
        self, payload: BaseUnificadaRequest | dict[str, Any]
    ) -> BaseUnificadaResponse:
        resp = self._request("POST", "/v1/base-calculo/unificada", json_body=_to_dict(payload))
        return BaseUnificadaResponse.model_validate(resp.json())

    def gerar_xml(self, payload: XmlGenerateRequest | dict[str, Any]) -> XmlGenerateResponse:
        resp = self._request("POST", "/v1/xml/generate", json_body=_to_dict(payload))
        return XmlGenerateResponse.model_validate(resp.json())

    def validar_xml(
        self, xml_content: str, tipo: str = "nfe", subtipo: str = "grupo"
    ) -> bool:
        resp = self._request(
            "POST",
            "/v1/xml/validate",
            content=xml_content.encode("utf-8"),
            params={"tipo": tipo, "subtipo": subtipo},
            headers={"Content-Type": "application/xml"},
        )
        return bool(resp.json())

    def gerar_danfse_pdf(
        self, xml_content: str, stc: int = 0, canhoto: bool = False
    ) -> bytes:
        resp = self._request(
            "POST",
            "/v1/danfse/pdf",
            content=xml_content.encode("utf-8"),
            params={"stc": stc, "canhoto": str(canhoto).lower()},
            headers={"Content-Type": "application/xml", "Accept": "application/pdf"},
        )
        return resp.content

    def dados_abertos(self, recurso: str, **params: str | None) -> DadosAbertosResponse:
        resp = self._request("GET", f"/v1/dados-abertos/{recurso}", params=params)
        return DadosAbertosResponse.model_validate(resp.json())


class AsyncRfbRtcClient:
    """Asynchronous Python SDK client for the RFB RTC Unified API Gateway."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float = 15.0,
        engine_mode: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = (base_url or os.getenv("RFB_GATEWAY_URL") or "http://localhost:8000").rstrip("/")
        self.api_key = api_key if api_key is not None else (os.getenv("GATEWAY_API_KEY") or None)
        self.engine_mode = engine_mode
        self.last_engine_mode: str | None = None
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=timeout,
            transport=transport,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> "AsyncRfbRtcClient":
        return self

    async def __aexit__(self, *_args: Any) -> None:
        await self.aclose()

    def _headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        headers: dict[str, str] = {}
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        if self.engine_mode:
            headers["X-RFB-Mode"] = self.engine_mode
        if extra:
            headers.update(extra)
        return headers

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        content: bytes | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}
        response = await self._client.request(
            method=method,
            url=path,
            json=json_body,
            content=content,
            params=clean_params or None,
            headers=self._headers(headers),
        )
        self.last_engine_mode = response.headers.get("X-RFB-Engine-Mode")
        _handle_error_response(response)
        return response

    async def health(self) -> HealthResponse:
        resp = await self._request("GET", "/health")
        return HealthResponse.model_validate(resp.json())

    async def calcular_regime_geral(
        self, payload: RegimeGeralRequest | dict[str, Any]
    ) -> RegimeGeralResponse:
        resp = await self._request("POST", "/v1/regime-geral/calcular", json_body=_to_dict(payload))
        return RegimeGeralResponse.model_validate(resp.json())

    async def observabilidade_regime_geral(
        self, payload: RegimeGeralRequest | dict[str, Any]
    ) -> RegimeGeralObservabilidadeResponse:
        resp = await self._request("POST", "/v1/regime-geral/observabilidade", json_body=_to_dict(payload))
        return RegimeGeralObservabilidadeResponse.model_validate(resp.json())

    async def observabilidade_simples_nacional(
        self, payload: SimplesNacionalObservabilidadeRequest | dict[str, Any]
    ) -> SimplesNacionalObservabilidadeResponse:
        resp = await self._request("POST", "/v1/simples-nacional/observabilidade", json_body=_to_dict(payload))
        return SimplesNacionalObservabilidadeResponse.model_validate(resp.json())

    async def simples_nacional_nao_assistido(
        self, payload: SimplesNacionalNaoAssistidoRequest | dict[str, Any]
    ) -> SimplesNacionalNaoAssistidoResponse:
        resp = await self._request("POST", "/v1/simples-nacional/nao-assistido", json_body=_to_dict(payload))
        return SimplesNacionalNaoAssistidoResponse.model_validate(resp.json())

    async def comparar_regimes(
        self, payload: CompararRegimesRequest | dict[str, Any]
    ) -> CompararRegimesResponse:
        resp = await self._request("POST", "/v1/comparar-regimes", json_body=_to_dict(payload))
        return CompararRegimesResponse.model_validate(resp.json())

    async def calcular_base_unificada(
        self, payload: BaseUnificadaRequest | dict[str, Any]
    ) -> BaseUnificadaResponse:
        resp = await self._request("POST", "/v1/base-calculo/unificada", json_body=_to_dict(payload))
        return BaseUnificadaResponse.model_validate(resp.json())

    async def gerar_xml(self, payload: XmlGenerateRequest | dict[str, Any]) -> XmlGenerateResponse:
        resp = await self._request("POST", "/v1/xml/generate", json_body=_to_dict(payload))
        return XmlGenerateResponse.model_validate(resp.json())

    async def validar_xml(
        self, xml_content: str, tipo: str = "nfe", subtipo: str = "grupo"
    ) -> bool:
        resp = await self._request(
            "POST",
            "/v1/xml/validate",
            content=xml_content.encode("utf-8"),
            params={"tipo": tipo, "subtipo": subtipo},
            headers={"Content-Type": "application/xml"},
        )
        return bool(resp.json())

    async def gerar_danfse_pdf(
        self, xml_content: str, stc: int = 0, canhoto: bool = False
    ) -> bytes:
        resp = await self._request(
            "POST",
            "/v1/danfse/pdf",
            content=xml_content.encode("utf-8"),
            params={"stc": stc, "canhoto": str(canhoto).lower()},
            headers={"Content-Type": "application/xml", "Accept": "application/pdf"},
        )
        return resp.content

    async def dados_abertos(self, recurso: str, **params: str | None) -> DadosAbertosResponse:
        resp = await self._request("GET", f"/v1/dados-abertos/{recurso}", params=params)
        return DadosAbertosResponse.model_validate(resp.json())

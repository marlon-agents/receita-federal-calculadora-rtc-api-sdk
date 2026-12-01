"""Hybrid Router Service orchestrating RFB_MODE=auto|live|sandbox with TTLCache."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any, Literal, TypeVar

from cachetools import TTLCache

from rfb_rtc_gateway.config import GatewaySettings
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
from rfb_rtc_gateway.services.live_client import RFBLiveClient, RFBLiveUnavailableError
from rfb_rtc_gateway.services.sandbox_engine import SandboxEngine

EffectiveMode = Literal["live", "sandbox"]
T = TypeVar("T")


class HybridRouterService:
    """Routes requests between official RFB live APIs and the deterministic LC 214/2025 sandbox."""

    def __init__(
        self,
        settings: GatewaySettings,
        live_client: RFBLiveClient | None = None,
        sandbox: SandboxEngine | None = None,
    ) -> None:
        self.settings = settings
        self.live_client = live_client or RFBLiveClient(settings)
        self.sandbox = sandbox or SandboxEngine()
        self.dados_abertos_cache: TTLCache[tuple[Any, ...], tuple[Any, EffectiveMode]] = TTLCache(
            maxsize=settings.cache_maxsize,
            ttl=settings.cache_ttl_seconds,
        )

    async def aclose(self) -> None:
        await self.live_client.aclose()

    async def _dispatch(
        self,
        live_fn: Callable[[], Awaitable[T]],
        sandbox_fn: Callable[[], T],
        override_mode: str | None = None,
    ) -> tuple[T, EffectiveMode]:
        mode = (override_mode or self.settings.rfb_mode).strip().lower()
        if mode not in ("auto", "live", "sandbox"):
            mode = self.settings.rfb_mode

        if mode == "sandbox":
            return sandbox_fn(), "sandbox"

        if mode == "live":
            result = await live_fn()
            return result, "live"

        # mode == "auto"
        try:
            result = await live_fn()
            return result, "live"
        except RFBLiveUnavailableError:
            return sandbox_fn(), "sandbox"

    # -----------------------------------------------------------------------
    # Endpoints
    # -----------------------------------------------------------------------

    async def health(self) -> tuple[HealthResponse, EffectiveMode]:
        if self.settings.rfb_mode == "sandbox":
            probes = []
            effective: EffectiveMode = "sandbox"
            status: Literal["ok", "degraded"] = "ok"
        else:
            probes = await self.live_client.probe_services()
            all_live = bool(probes) and all(p.reachable for p in probes)
            effective = "live" if all_live else "sandbox"
            if self.settings.rfb_mode == "live" and not all_live:
                status = "degraded"
            else:
                status = "ok"

        return (
            HealthResponse(
                status=status,
                version=self.settings.app_version,
                configuredMode=self.settings.rfb_mode,
                effectiveMode=effective,
                authEnabled=bool(self.settings.gateway_api_key),
                cacheSize=len(self.dados_abertos_cache),
                cacheTtlSeconds=self.settings.cache_ttl_seconds,
                services=probes,
            ),
            effective,
        )

    async def calcular_regime_geral(
        self,
        req: RegimeGeralRequest,
        propagate_headers: dict[str, str] | None = None,
        override_mode: str | None = None,
    ) -> tuple[RegimeGeralResponse | dict[str, Any], EffectiveMode]:
        return await self._dispatch(
            live_fn=lambda: self.live_client.calcular_regime_geral(
                req.model_dump(exclude_none=True), propagate_headers=propagate_headers
            ),
            sandbox_fn=lambda: self.sandbox.calcular_regime_geral(req),
            override_mode=override_mode,
        )

    async def observabilidade_regime_geral(
        self,
        req: RegimeGeralRequest,
        propagate_headers: dict[str, str] | None = None,
        override_mode: str | None = None,
    ) -> tuple[RegimeGeralObservabilidadeResponse | dict[str, Any], EffectiveMode]:
        return await self._dispatch(
            live_fn=lambda: self.live_client.observabilidade_regime_geral(
                req.model_dump(exclude_none=True), propagate_headers=propagate_headers
            ),
            sandbox_fn=lambda: self.sandbox.observabilidade_regime_geral(req),
            override_mode=override_mode,
        )

    async def observabilidade_simples_nacional(
        self,
        req: SimplesNacionalObservabilidadeRequest,
        propagate_headers: dict[str, str] | None = None,
        override_mode: str | None = None,
    ) -> tuple[SimplesNacionalObservabilidadeResponse | dict[str, Any], EffectiveMode]:
        return await self._dispatch(
            live_fn=lambda: self.live_client.observabilidade_simples_nacional(
                req.model_dump(exclude_none=True), propagate_headers=propagate_headers
            ),
            sandbox_fn=lambda: self.sandbox.observabilidade_simples_nacional(req),
            override_mode=override_mode,
        )

    async def simples_nacional_nao_assistido(
        self,
        req: SimplesNacionalNaoAssistidoRequest,
        propagate_headers: dict[str, str] | None = None,
        override_mode: str | None = None,
    ) -> tuple[SimplesNacionalNaoAssistidoResponse | dict[str, Any], EffectiveMode]:
        return await self._dispatch(
            live_fn=lambda: self.live_client.simples_nacional_nao_assistido(
                req.model_dump(exclude_none=True), propagate_headers=propagate_headers
            ),
            sandbox_fn=lambda: self.sandbox.simples_nacional_nao_assistido(req),
            override_mode=override_mode,
        )

    async def comparar_regimes(
        self,
        req: CompararRegimesRequest,
        propagate_headers: dict[str, str] | None = None,
        override_mode: str | None = None,
    ) -> tuple[CompararRegimesResponse, EffectiveMode]:
        async def _live_compare() -> CompararRegimesResponse:
            # Verify live Regime Geral & Simples Nacional engines are reachable in live mode
            rg_payload = RegimeGeralRequest(
                id=f"{req.id}-rg",
                dhFatoGerador=req.dhFatoGerador,
                municipio=req.municipio,
                uf=req.uf,
                itens=req.itens,
            ).model_dump(exclude_none=True)
            rg_live = await self.live_client.calcular_regime_geral(
                rg_payload, propagate_headers=propagate_headers
            )
            base_result = self.sandbox.comparar_regimes(req)
            if isinstance(rg_live, dict) and "objetos" in rg_live and "total" in rg_live:
                rg_model = RegimeGeralResponse.model_validate(rg_live)
                base_result.regimeGeral = rg_model
                base_result.comparativo.totalRegimeGeral = rg_model.total.vTotalTributos
            return base_result

        return await self._dispatch(
            live_fn=_live_compare,
            sandbox_fn=lambda: self.sandbox.comparar_regimes(req),
            override_mode=override_mode,
        )

    async def calcular_base_unificada(
        self,
        req: BaseUnificadaRequest,
        propagate_headers: dict[str, str] | None = None,
        override_mode: str | None = None,
    ) -> tuple[BaseUnificadaResponse | dict[str, Any], EffectiveMode]:
        return await self._dispatch(
            live_fn=lambda: self.live_client.calcular_base_unificada(
                req.model_dump(), propagate_headers=propagate_headers
            ),
            sandbox_fn=lambda: self.sandbox.calcular_base_unificada(req),
            override_mode=override_mode,
        )

    async def gerar_xml(
        self,
        req: XmlGenerateRequest,
        propagate_headers: dict[str, str] | None = None,
        override_mode: str | None = None,
    ) -> tuple[XmlGenerateResponse | dict[str, Any], EffectiveMode]:
        return await self._dispatch(
            live_fn=lambda: self.live_client.gerar_xml(
                req.model_dump(exclude_none=True), propagate_headers=propagate_headers
            ),
            sandbox_fn=lambda: self.sandbox.gerar_xml(req),
            override_mode=override_mode,
        )

    async def validar_xml(
        self,
        xml_content: str,
        tipo: str = "nfe",
        subtipo: str = "grupo",
        propagate_headers: dict[str, str] | None = None,
        override_mode: str | None = None,
    ) -> tuple[list[XmlValidationErrorItem], EffectiveMode]:
        async def _live_validate() -> list[XmlValidationErrorItem]:
            ok = await self.live_client.validar_xml(
                xml_content=xml_content,
                tipo=tipo,
                subtipo=subtipo,
                propagate_headers=propagate_headers,
            )
            if ok:
                return []
            return [
                XmlValidationErrorItem(
                    codigo="XML-LIVE",
                    mensagem="XML rejeitado pelo serviço oficial da Receita Federal.",
                    linha=1,
                    coluna=1,
                )
            ]

        return await self._dispatch(
            live_fn=_live_validate,
            sandbox_fn=lambda: self.sandbox.validar_xml(xml_content, tipo=tipo, subtipo=subtipo),
            override_mode=override_mode,
        )

    async def gerar_danfse_pdf(
        self,
        xml_content: str,
        stc: int = 0,
        canhoto: bool = False,
        propagate_headers: dict[str, str] | None = None,
        override_mode: str | None = None,
    ) -> tuple[bytes, EffectiveMode]:
        return await self._dispatch(
            live_fn=lambda: self.live_client.gerar_danfse_pdf(
                xml_content=xml_content,
                stc=stc,
                canhoto=canhoto,
                propagate_headers=propagate_headers,
            ),
            sandbox_fn=lambda: self.sandbox.gerar_danfse_pdf(
                xml_content=xml_content, stc=stc, canhoto=canhoto
            ),
            override_mode=override_mode,
        )

    async def dados_abertos(
        self,
        recurso: str,
        params: dict[str, str | None] | None = None,
        propagate_headers: dict[str, str] | None = None,
        override_mode: str | None = None,
    ) -> tuple[DadosAbertosResponse | dict[str, Any], EffectiveMode, bool]:
        """Fetch Dados Abertos with TTLCache. Returns (payload, mode, cache_hit)."""
        mode_key = (override_mode or self.settings.rfb_mode).strip().lower()
        sorted_params = tuple(sorted((k, v) for k, v in (params or {}).items() if v is not None))
        cache_key = (mode_key, recurso, sorted_params)

        cached = self.dados_abertos_cache.get(cache_key)
        if cached is not None:
            payload, cached_mode = cached
            return payload, cached_mode, True

        payload, effective_mode = await self._dispatch(
            live_fn=lambda: self.live_client.dados_abertos(
                recurso=recurso, params=params, propagate_headers=propagate_headers
            ),
            sandbox_fn=lambda: self.sandbox.dados_abertos(recurso=recurso, params=params),
            override_mode=override_mode,
        )
        self.dados_abertos_cache[cache_key] = (payload, effective_mode)
        return payload, effective_mode, False

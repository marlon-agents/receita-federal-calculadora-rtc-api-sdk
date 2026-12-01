"""Unified FastAPI API Gateway for Receita Federal Tax Reform (LC 214/2025 & NT 2026.005)."""

from __future__ import annotations

import hmac
import json
from contextlib import asynccontextmanager
from typing import Any
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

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
from rfb_rtc_gateway.services.dados_abertos import VALID_DADOS_ABERTOS_RESOURCES
from rfb_rtc_gateway.services.danfse_pdf import DanfseXmlError
from rfb_rtc_gateway.services.live_client import RFBLiveUnavailableError, RFBUpstreamError
from rfb_rtc_gateway.services.router_service import HybridRouterService


def _extract_propagation_headers(request: Request) -> dict[str, str]:
    request_id = request.headers.get("x-request-id") or str(uuid4())
    propagated = {"X-Request-ID": request_id}
    for key in ("x-correlation-id", "traceparent", "accept-language"):
        val = request.headers.get(key)
        if val:
            propagated[key] = val
    return propagated


def create_app(
    settings: GatewaySettings | None = None,
    router_service: HybridRouterService | None = None,
) -> FastAPI:
    """Create and configure the FastAPI Gateway application."""
    cfg = settings or GatewaySettings.from_env()
    router = router_service or HybridRouterService(cfg)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        await router.aclose()

    application = FastAPI(
        title="API Gateway Unificada — Calculadora RTC (Receita Federal)",
        description=(
            "API Gateway unificada para os 3 repositórios oficiais open-source da Reforma Tributária "
            "da Receita Federal (LC 214/2025 e NT 2026.005): Regime Geral, Simples Nacional e Gerador DANFSe, "
            "com motor híbrido auto|live|sandbox."
        ),
        version=cfg.app_version,
        lifespan=lifespan,
    )

    application.state.settings = cfg
    application.state.router = router

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-RFB-Engine-Mode", "X-RFB-Cache", "X-Request-ID"],
    )

    @application.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        req_id = request.headers.get("x-request-id") or str(uuid4())
        response = await call_next(request)
        response.headers.setdefault("X-Request-ID", req_id)
        return response

    @application.exception_handler(RFBLiveUnavailableError)
    async def handle_live_unavailable(_request: Request, exc: RFBLiveUnavailableError):
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "error": "RFB_LIVE_UNAVAILABLE",
                "detail": str(exc),
                "hint": "Defina RFB_MODE=auto ou RFB_MODE=sandbox, ou suba os containers com `docker compose --profile rfb-official up`.",
            },
            headers={"X-RFB-Engine-Mode": "live"},
        )

    @application.exception_handler(RFBUpstreamError)
    async def handle_upstream_error(_request: Request, exc: RFBUpstreamError):
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": "RFB_UPSTREAM_ERROR", "detail": exc.detail},
            headers={"X-RFB-Engine-Mode": "live"},
        )

    @application.exception_handler(DanfseXmlError)
    async def handle_danfse_xml_error(_request: Request, exc: DanfseXmlError):
        return JSONResponse(
            status_code=422,
            content={
                "valido": False,
                "erros": [
                    {
                        "codigo": "XML-001",
                        "mensagem": str(exc),
                        "linha": exc.line,
                        "coluna": exc.column,
                    }
                ],
            },
            headers={"X-RFB-Engine-Mode": "sandbox"},
        )

    def verify_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> None:
        expected = cfg.gateway_api_key
        if not expected:
            return
        if not x_api_key or not hmac.compare_digest(x_api_key, expected):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="API key inválida ou ausente no header X-API-Key.",
            )

    # -----------------------------------------------------------------------
    # Health
    # -----------------------------------------------------------------------

    @application.get("/health", response_model=HealthResponse, tags=["Infraestrutura"])
    async def health_check(response: Response) -> HealthResponse:
        result, mode = await router.health()
        response.headers["X-RFB-Engine-Mode"] = mode
        return result

    # -----------------------------------------------------------------------
    # Regime Geral
    # -----------------------------------------------------------------------

    @application.post(
        "/v1/regime-geral/calcular",
        response_model=RegimeGeralResponse,
        tags=["Regime Geral"],
        dependencies=[Depends(verify_api_key)],
    )
    async def calcular_regime_geral(
        payload: RegimeGeralRequest,
        request: Request,
        response: Response,
        x_rfb_mode: str | None = Header(default=None, alias="X-RFB-Mode"),
    ) -> Any:
        result, mode = await router.calcular_regime_geral(
            payload,
            propagate_headers=_extract_propagation_headers(request),
            override_mode=x_rfb_mode,
        )
        response.headers["X-RFB-Engine-Mode"] = mode
        return result

    @application.post(
        "/v1/regime-geral/observabilidade",
        response_model=RegimeGeralObservabilidadeResponse,
        tags=["Regime Geral"],
        dependencies=[Depends(verify_api_key)],
    )
    async def observabilidade_regime_geral(
        payload: RegimeGeralRequest,
        request: Request,
        response: Response,
        x_rfb_mode: str | None = Header(default=None, alias="X-RFB-Mode"),
    ) -> Any:
        result, mode = await router.observabilidade_regime_geral(
            payload,
            propagate_headers=_extract_propagation_headers(request),
            override_mode=x_rfb_mode,
        )
        response.headers["X-RFB-Engine-Mode"] = mode
        return result

    # -----------------------------------------------------------------------
    # Simples Nacional
    # -----------------------------------------------------------------------

    @application.post(
        "/v1/simples-nacional/observabilidade",
        response_model=SimplesNacionalObservabilidadeResponse,
        tags=["Simples Nacional"],
        dependencies=[Depends(verify_api_key)],
    )
    async def observabilidade_simples_nacional(
        payload: SimplesNacionalObservabilidadeRequest,
        request: Request,
        response: Response,
        x_rfb_mode: str | None = Header(default=None, alias="X-RFB-Mode"),
    ) -> Any:
        result, mode = await router.observabilidade_simples_nacional(
            payload,
            propagate_headers=_extract_propagation_headers(request),
            override_mode=x_rfb_mode,
        )
        response.headers["X-RFB-Engine-Mode"] = mode
        return result

    @application.post(
        "/v1/simples-nacional/nao-assistido",
        response_model=SimplesNacionalNaoAssistidoResponse,
        tags=["Simples Nacional"],
        dependencies=[Depends(verify_api_key)],
    )
    async def simples_nacional_nao_assistido(
        payload: SimplesNacionalNaoAssistidoRequest,
        request: Request,
        response: Response,
        x_rfb_mode: str | None = Header(default=None, alias="X-RFB-Mode"),
    ) -> Any:
        result, mode = await router.simples_nacional_nao_assistido(
            payload,
            propagate_headers=_extract_propagation_headers(request),
            override_mode=x_rfb_mode,
        )
        response.headers["X-RFB-Engine-Mode"] = mode
        return result

    # -----------------------------------------------------------------------
    # Comparador de Regimes
    # -----------------------------------------------------------------------

    @application.post(
        "/v1/comparar-regimes",
        response_model=CompararRegimesResponse,
        tags=["Comparador"],
        dependencies=[Depends(verify_api_key)],
    )
    async def comparar_regimes(
        payload: CompararRegimesRequest,
        request: Request,
        response: Response,
        x_rfb_mode: str | None = Header(default=None, alias="X-RFB-Mode"),
    ) -> CompararRegimesResponse:
        result, mode = await router.comparar_regimes(
            payload,
            propagate_headers=_extract_propagation_headers(request),
            override_mode=x_rfb_mode,
        )
        response.headers["X-RFB-Engine-Mode"] = mode
        return result

    # -----------------------------------------------------------------------
    # Base de Cálculo Unificada
    # -----------------------------------------------------------------------

    @application.post(
        "/v1/base-calculo/unificada",
        response_model=BaseUnificadaResponse,
        tags=["Base Unificada"],
        dependencies=[Depends(verify_api_key)],
    )
    async def calcular_base_unificada(
        payload: BaseUnificadaRequest,
        request: Request,
        response: Response,
        x_rfb_mode: str | None = Header(default=None, alias="X-RFB-Mode"),
    ) -> Any:
        result, mode = await router.calcular_base_unificada(
            payload,
            propagate_headers=_extract_propagation_headers(request),
            override_mode=x_rfb_mode,
        )
        response.headers["X-RFB-Engine-Mode"] = mode
        return result

    # -----------------------------------------------------------------------
    # XML Generate & Validate
    # -----------------------------------------------------------------------

    @application.post(
        "/v1/xml/generate",
        response_model=XmlGenerateResponse,
        tags=["XML NT 2026.005"],
        dependencies=[Depends(verify_api_key)],
    )
    async def gerar_xml(
        payload: XmlGenerateRequest,
        request: Request,
        response: Response,
        x_rfb_mode: str | None = Header(default=None, alias="X-RFB-Mode"),
    ) -> Any:
        result, mode = await router.gerar_xml(
            payload,
            propagate_headers=_extract_propagation_headers(request),
            override_mode=x_rfb_mode,
        )
        accept = (request.headers.get("accept") or "").lower()
        if "application/xml" in accept and "application/json" not in accept:
            xml_text = result.xml if isinstance(result, XmlGenerateResponse) else result.get("xml", "")
            return Response(
                content=xml_text.encode("utf-8"),
                media_type="application/xml",
                headers={"X-RFB-Engine-Mode": mode},
            )
        response.headers["X-RFB-Engine-Mode"] = mode
        return result

    @application.post(
        "/v1/xml/validate",
        tags=["XML NT 2026.005"],
        dependencies=[Depends(verify_api_key)],
    )
    async def validar_xml(
        request: Request,
        tipo: str = Query(default="nfe", pattern="^(nfe|nfce|nfse)$"),
        subtipo: str = Query(default="grupo", pattern="^(grupo|nota)$"),
        x_rfb_mode: str | None = Header(default=None, alias="X-RFB-Mode"),
    ) -> Response:
        content_type = (request.headers.get("content-type") or "").lower()
        raw_body = await request.body()

        if "application/json" in content_type:
            try:
                parsed = json.loads(raw_body.decode("utf-8"))
                xml_content = str(parsed.get("xml", ""))
                tipo = str(parsed.get("tipo", tipo))
                subtipo = str(parsed.get("subtipo", subtipo))
            except (UnicodeDecodeError, json.JSONDecodeError, AttributeError):
                return JSONResponse(
                    status_code=422,
                    content={
                        "valido": False,
                        "erros": [
                            {
                                "codigo": "XML-001",
                                "mensagem": "Payload JSON inválido para validação XML.",
                                "linha": 1,
                                "coluna": 1,
                            }
                        ],
                    },
                    headers={"X-RFB-Engine-Mode": "sandbox"},
                )
        else:
            xml_content = raw_body.decode("utf-8", errors="replace")

        errors, mode = await router.validar_xml(
            xml_content=xml_content,
            tipo=tipo,
            subtipo=subtipo,
            propagate_headers=_extract_propagation_headers(request),
            override_mode=x_rfb_mode,
        )

        if errors:
            serialized = [
                e.model_dump() if isinstance(e, XmlValidationErrorItem) else e
                for e in errors
            ]
            return JSONResponse(
                status_code=422,
                content={"valido": False, "erros": serialized},
                headers={"X-RFB-Engine-Mode": mode},
            )

        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content=True,
            headers={"X-RFB-Engine-Mode": mode},
        )

    # -----------------------------------------------------------------------
    # DANFSe PDF
    # -----------------------------------------------------------------------

    @application.post(
        "/v1/danfse/pdf",
        tags=["DANFSe"],
        dependencies=[Depends(verify_api_key)],
        responses={
            200: {"content": {"application/pdf": {}}},
            422: {"description": "XML NFS-e malformado"},
        },
    )
    async def gerar_danfse_pdf(
        request: Request,
        stc: int = Query(default=0, ge=0, le=2, description="0=Normal, 1=Cancelada, 2=Substituída"),
        canhoto: bool = Query(default=False, description="Incluir canhoto destacável de recebimento"),
        x_rfb_mode: str | None = Header(default=None, alias="X-RFB-Mode"),
    ) -> Response:
        raw_body = await request.body()
        xml_content = raw_body.decode("utf-8", errors="replace")
        pdf_bytes, mode = await router.gerar_danfse_pdf(
            xml_content=xml_content,
            stc=stc,
            canhoto=canhoto,
            propagate_headers=_extract_propagation_headers(request),
            override_mode=x_rfb_mode,
        )
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": 'inline; filename="danfse.pdf"',
                "X-RFB-Engine-Mode": mode,
            },
        )

    # -----------------------------------------------------------------------
    # Dados Abertos (8 resources with TTLCache)
    # -----------------------------------------------------------------------

    @application.get(
        "/v1/dados-abertos/{recurso}",
        response_model=DadosAbertosResponse,
        tags=["Dados Abertos"],
        dependencies=[Depends(verify_api_key)],
    )
    async def dados_abertos(
        recurso: str,
        request: Request,
        response: Response,
        q: str | None = Query(default=None),
        codigo: str | None = Query(default=None),
        cst: str | None = Query(default=None),
        ano: str | None = Query(default=None),
        uf: str | None = Query(default=None),
        anexo: str | None = Query(default=None),
        prefixo: str | None = Query(default=None),
        x_rfb_mode: str | None = Header(default=None, alias="X-RFB-Mode"),
    ) -> Any:
        recurso_norm = recurso.strip().lower()
        if recurso_norm not in VALID_DADOS_ABERTOS_RESOURCES:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=(
                    f"Recurso '{recurso}' inválido. Recursos disponíveis: "
                    f"{', '.join(sorted(VALID_DADOS_ABERTOS_RESOURCES))}."
                ),
            )
        params = {
            "q": q,
            "codigo": codigo,
            "cst": cst,
            "ano": ano,
            "uf": uf,
            "anexo": anexo,
            "prefixo": prefixo,
        }
        result, mode, cache_hit = await router.dados_abertos(
            recurso=recurso_norm,
            params=params,
            propagate_headers=_extract_propagation_headers(request),
            override_mode=x_rfb_mode,
        )
        response.headers["X-RFB-Engine-Mode"] = mode
        response.headers["X-RFB-Cache"] = "HIT" if cache_hit else "MISS"
        return result

    return application


app = create_app()

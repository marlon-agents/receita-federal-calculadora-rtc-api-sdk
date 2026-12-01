"""Tests for Dados Abertos + TTLCache, Hybrid auto/live/sandbox router, Auth, Python SDK, and CLI."""

from __future__ import annotations

import httpx
import pytest
import respx
from conftest import SAMPLE_NFSE_XML
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from rfb_rtc_gateway.app import create_app
from rfb_rtc_gateway.config import GatewaySettings
from rfb_rtc_sdk.cli import app as cli_app
from rfb_rtc_sdk.client import (
    AsyncRfbRtcClient,
    RfbRtcAuthError,
    RfbRtcClient,
    RfbRtcValidationError,
)


@pytest.mark.parametrize(
    "recurso",
    [
        "ncm",
        "nbs",
        "cst",
        "cclasstrib",
        "aliquotas",
        "atividades-simples",
        "fundamentacoes",
        "erros",
    ],
)
def test_dados_abertos_all_8_resources_and_ttl_cache(client, recurso):
    first = client.get(f"/v1/dados-abertos/{recurso}")
    assert first.status_code == 200
    assert first.headers["X-RFB-Cache"] == "MISS"
    assert first.headers["X-RFB-Engine-Mode"] == "sandbox"
    data = first.json()
    assert data["recurso"] == recurso
    assert data["total"] >= 1

    second = client.get(f"/v1/dados-abertos/{recurso}")
    assert second.status_code == 200
    assert second.headers["X-RFB-Cache"] == "HIT"
    assert second.json() == data


def test_optional_api_key_authentication(auth_client):
    # /health stays open
    h = auth_client.get("/health")
    assert h.status_code == 200
    assert h.json()["authEnabled"] is True

    # Missing API key -> 401
    r_missing = auth_client.get("/v1/dados-abertos/ncm")
    assert r_missing.status_code == 401

    # Wrong API key -> 401
    r_wrong = auth_client.get("/v1/dados-abertos/ncm", headers={"X-API-Key": "wrong"})
    assert r_wrong.status_code == 401

    # Valid API key -> 200
    r_ok = auth_client.get("/v1/dados-abertos/ncm", headers={"X-API-Key": "super-secret-rfb-key"})
    assert r_ok.status_code == 200


@respx.mock
def test_hybrid_mode_auto_fallback_and_live_propagation():
    # 1. RFB_MODE=auto when live API fails -> falls back transparently to sandbox
    respx.post("http://rfb-rg.local/api/calculadora/regime-geral").mock(
        side_effect=httpx.ConnectError("Connection refused")
    )
    auto_app = create_app(
        GatewaySettings(
            rfb_mode="auto",
            regime_geral_url="http://rfb-rg.local/api/calculadora",
            http_retries=0,
        )
    )
    with TestClient(auto_app) as c:
        resp = c.post(
            "/v1/regime-geral/calcular",
            json={
                "itens": [
                    {"numero": 1, "ncm": "10063021", "cst": "200", "cClassTrib": "200003", "baseCalculo": 500.0}
                ]
            },
        )
        assert resp.status_code == 200
        assert resp.headers["X-RFB-Engine-Mode"] == "sandbox"

    # 2. RFB_MODE=live when live API fails -> returns HTTP 503
    live_fail_app = create_app(
        GatewaySettings(
            rfb_mode="live",
            regime_geral_url="http://rfb-rg.local/api/calculadora",
            http_retries=0,
        )
    )
    with TestClient(live_fail_app) as c:
        resp_503 = c.post(
            "/v1/regime-geral/calcular",
            json={
                "itens": [
                    {"numero": 1, "ncm": "10063021", "cst": "200", "cClassTrib": "200003", "baseCalculo": 500.0}
                ]
            },
        )
        assert resp_503.status_code == 503
        assert resp_503.json()["error"] == "RFB_LIVE_UNAVAILABLE"

    # 3. RFB_MODE=live when live API responds -> returns live payload + X-RFB-Engine-Mode: live + propagates X-Request-ID
    mock_live_payload = {
        "id": "live-001",
        "versao": "2026.005",
        "dhFatoGerador": "2026-06-15T10:00:00-03:00",
        "municipio": "3550308",
        "uf": "SP",
        "objetos": [],
        "total": {
            "vBC": 0.0,
            "vCBS": 0.0,
            "vIBSUF": 0.0,
            "vIBSMun": 0.0,
            "vIBS": 0.0,
            "vIS": 0.0,
            "vTotalTributos": 0.0,
            "itensValidos": 0,
            "itensComInconsistencia": 0,
        },
    }
    route = respx.post("http://rfb-rg.local/api/calculadora/regime-geral").mock(
        return_value=httpx.Response(200, json=mock_live_payload)
    )
    with TestClient(live_fail_app) as c:
        resp_live = c.post(
            "/v1/regime-geral/calcular",
            headers={"X-Request-ID": "trace-abc-999"},
            json={
                "itens": [
                    {"numero": 1, "ncm": "10063021", "cst": "200", "cClassTrib": "200003", "baseCalculo": 500.0}
                ]
            },
        )
        assert resp_live.status_code == 200
        assert resp_live.headers["X-RFB-Engine-Mode"] == "live"
        assert resp_live.json()["id"] == "live-001"
        assert route.calls.last.request.headers["X-Request-ID"] == "trace-abc-999"


@pytest.mark.asyncio
async def test_python_sdk_async_and_error_classes():
    app = create_app(GatewaySettings(rfb_mode="sandbox", gateway_api_key="sdk-key"))
    transport = httpx.ASGITransport(app=app)

    # Unauthorized SDK client
    async with AsyncRfbRtcClient(base_url="http://testserver", transport=transport) as unauth_sdk:
        with pytest.raises(RfbRtcAuthError):
            await unauth_sdk.dados_abertos("ncm")

    # Authenticated SDK client covering main endpoints
    async with AsyncRfbRtcClient(
        base_url="http://testserver", api_key="sdk-key", transport=transport
    ) as sdk:
        health = await sdk.health()
        assert health.status == "ok"
        assert sdk.last_engine_mode == "sandbox"

        rg = await sdk.calcular_regime_geral(
            {
                "itens": [
                    {"numero": 1, "nbs": "122011200", "cst": "200", "cClassTrib": "200028", "baseCalculo": 1000.0}
                ]
            }
        )
        assert rg.objetos[0].tribCalc.reducaoAliquota == 60.0

        pdf = await sdk.gerar_danfse_pdf(SAMPLE_NFSE_XML, stc=1, canhoto=True)
        assert pdf.startswith(b"%PDF-")

        with pytest.raises(RfbRtcValidationError) as exc_info:
            await sdk.validar_xml("<bad><xml>")
        assert exc_info.value.erros[0].linha == 1


def test_python_sdk_sync_with_mock_transport():
    def _handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/health":
            return httpx.Response(
                200,
                headers={"X-RFB-Engine-Mode": "sandbox"},
                json={
                    "status": "ok",
                    "version": "0.1.0",
                    "configuredMode": "sandbox",
                    "effectiveMode": "sandbox",
                    "authEnabled": False,
                    "cacheSize": 0,
                    "cacheTtlSeconds": 300,
                    "services": [],
                },
            )
        return httpx.Response(404)

    with RfbRtcClient(base_url="http://mock.local", transport=httpx.MockTransport(_handler)) as sdk:
        h = sdk.health()
        assert h.effectiveMode == "sandbox"
        assert sdk.last_engine_mode == "sandbox"


def test_typer_cli_commands(tmp_path):
    runner = CliRunner()

    res_calc = runner.invoke(
        cli_app,
        ["calcular", "--ncm", "10063021", "--cst", "200", "--cclasstrib", "200003", "--base", "1000", "--json"],
    )
    assert res_calc.exit_code == 0
    assert '"reducaoAliquota": 100.0' in res_calc.stdout

    res_base = runner.invoke(
        cli_app,
        ["base-unificada", "--ano", "2027", "--vprod", "1000", "--vpis", "16.5", "--vcofins", "76", "--json"],
    )
    assert res_base.exit_code == 0
    assert '"baseIS": 800.0' in res_base.stdout

    res_da = runner.invoke(cli_app, ["dados-abertos", "erros", "--codigo", "REG-011", "--json"])
    assert res_da.exit_code == 0
    assert "REG-011" in res_da.stdout

    nfse_file = tmp_path / "nota.xml"
    nfse_file.write_text(SAMPLE_NFSE_XML, encoding="utf-8")
    out_pdf = tmp_path / "out.pdf"
    res_pdf = runner.invoke(cli_app, ["danfse", str(nfse_file), "--output", str(out_pdf), "--stc", "2", "--canhoto"])
    assert res_pdf.exit_code == 0
    assert out_pdf.exists()
    assert out_pdf.read_bytes().startswith(b"%PDF-")

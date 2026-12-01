"""Tests for Base de Cálculo Unificada (2026-2033+), XML NT 2026.005, and DANFSe PDF."""

from __future__ import annotations

from conftest import SAMPLE_NFSE_XML


def test_base_unificada_vigencia_2026_deduz_todos_legados(client):
    payload = {
        "anoFatoGerador": 2026,
        "tipoDocumento": 55,
        "natureza": "bem",
        "vProd": 1000.0,
        "vFrete": 100.0,
        "vSeg": 20.0,
        "vOutro": 30.0,
        "vDesc": 50.0,
        "vIS": 80.0,
        "vPIS": 16.5,
        "vCOFINS": 76.0,
        "vICMS": 180.0,
        "vFCP": 20.0,
    }
    resp = client.post("/v1/base-calculo/unificada", json=payload)
    assert resp.status_code == 200
    data = resp.json()

    # valorBruto = 1000 + 100 + 20 + 30 - 50 = 1100.00
    # deducoes 2026 = 16.5 + 76 + 180 + 20 = 292.50
    # baseIS = 1100 - 292.50 = 807.50
    # baseRG = 807.50 + 80.00 (vIS) = 887.50
    assert data["valorBrutoOperacao"] == 1100.0
    assert data["deducoesAplicadas"]["totalDeducoes"] == 292.5
    assert data["baseIS"] == 807.5
    assert data["baseRG"] == 887.5
    assert data["baseSN"] == 1100.0
    assert data["avisos"] == []


def test_base_unificada_vigencia_2027_ignora_pis_cofins_com_aviso(client):
    payload = {
        "anoFatoGerador": 2027,
        "tipoDocumento": 55,
        "natureza": "bem",
        "vProd": 1000.0,
        "vIS": 50.0,
        "vPIS": 16.5,
        "vCOFINS": 76.0,
        "vICMS": 180.0,
        "vFCP": 20.0,
    }
    resp = client.post("/v1/base-calculo/unificada", json=payload)
    assert resp.status_code == 200
    data = resp.json()

    # Only ICMS + FCP deducted (200.0)
    assert data["deducoesAplicadas"]["vPIS"] == 0.0
    assert data["deducoesAplicadas"]["vCOFINS"] == 0.0
    assert data["deducoesAplicadas"]["totalDeducoes"] == 200.0
    assert data["baseIS"] == 800.0
    assert data["baseRG"] == 850.0
    assert any("PIS" in a and "COFINS" in a for a in data["avisos"])


def test_base_unificada_vigencia_2033_ignora_todos_legados_com_avisos(client):
    payload = {
        "anoFatoGerador": 2033,
        "tipoDocumento": 65,
        "natureza": "bem",
        "vProd": 1000.0,
        "vIS": 100.0,
        "vPIS": 16.5,
        "vCOFINS": 76.0,
        "vICMS": 180.0,
        "vFCP": 20.0,
    }
    resp = client.post("/v1/base-calculo/unificada", json=payload)
    assert resp.status_code == 200
    data = resp.json()

    assert data["deducoesAplicadas"]["totalDeducoes"] == 0.0
    assert data["baseIS"] == 1000.0
    assert data["baseRG"] == 1100.0
    assert data["baseSN"] == 1000.0
    assert any("PIS" in a for a in data["avisos"])
    assert any("ICMS" in a for a in data["avisos"])


def test_xml_generate_and_validate_roundtrip_ibscbs_and_is(client):
    gen_resp = client.post(
        "/v1/xml/generate",
        json={
            "tipo": "nfe",
            "subtipo": "nota",
            "operacao": {
                "id": "xml-roundtrip-01",
                "dhFatoGerador": "2027-06-15T10:00:00-03:00",
                "uf": "SP",
                "municipio": 3550308,
                "itens": [
                    {
                        "numero": 1,
                        "ncm": "22030000",
                        "cst": "000",
                        "cClassTrib": "000001",
                        "baseCalculo": 1000.0,
                    }
                ],
            },
        },
    )
    assert gen_resp.status_code == 200
    gen = gen_resp.json()
    assert "IBSCBS" in gen["gruposGerados"]
    assert "IS" in gen["gruposGerados"]
    assert "<IBSCBS>" in gen["xml"]
    assert "<IS>" in gen["xml"]

    # Validate generated XML -> must return HTTP 200 literal true
    val_resp = client.post(
        "/v1/xml/validate?tipo=nfe&subtipo=nota",
        content=gen["xml"].encode("utf-8"),
        headers={"Content-Type": "application/xml"},
    )
    assert val_resp.status_code == 200
    assert val_resp.json() is True
    assert val_resp.headers["X-RFB-Engine-Mode"] == "sandbox"


def test_xml_validate_malformed_and_missing_tags_returns_422_with_line_col(client):
    # 1. Malformed XML syntax error with exact line/column
    bad_xml = "<RTCGrupoTributario>\n  <IBSCBS>\n    <CST>000</CST>\n  </broken>\n</RTCGrupoTributario>"
    resp = client.post(
        "/v1/xml/validate",
        content=bad_xml.encode("utf-8"),
        headers={"Content-Type": "application/xml"},
    )
    assert resp.status_code == 422
    body = resp.json()
    assert body["valido"] is False
    assert body["erros"][0]["codigo"] == "XML-001"
    assert body["erros"][0]["linha"] >= 4
    assert body["erros"][0]["coluna"] >= 1

    # 2. Well-formed XML missing required <gIBSCBS> and bad CST format
    incomplete_xml = "<RTCGrupoTributario>\n  <IBSCBS>\n    <CST>99</CST>\n  </IBSCBS>\n</RTCGrupoTributario>"
    resp2 = client.post(
        "/v1/xml/validate",
        json={"xml": incomplete_xml, "tipo": "nfe", "subtipo": "grupo"},
    )
    assert resp2.status_code == 422
    codes = {e["codigo"] for e in resp2.json()["erros"]}
    assert "XML-003" in codes
    assert "XML-004" in codes


def test_danfse_pdf_generation_normal_watermarks_and_canhoto(client):
    # Normal (stc=0, canhoto=false)
    r0 = client.post(
        "/v1/danfse/pdf?stc=0&canhoto=false",
        content=SAMPLE_NFSE_XML.encode("utf-8"),
        headers={"Content-Type": "application/xml"},
    )
    assert r0.status_code == 200
    assert r0.headers["content-type"] == "application/pdf"
    assert r0.headers["X-RFB-Engine-Mode"] == "sandbox"
    assert r0.content.startswith(b"%PDF-")
    assert len(r0.content) > 1500

    # Cancelada (stc=1) with canhoto=true
    r1 = client.post(
        "/v1/danfse/pdf?stc=1&canhoto=true",
        content=SAMPLE_NFSE_XML.encode("utf-8"),
        headers={"Content-Type": "application/xml"},
    )
    assert r1.status_code == 200
    assert r1.content.startswith(b"%PDF-")
    assert r1.content != r0.content

    # Substituída (stc=2)
    r2 = client.post(
        "/v1/danfse/pdf?stc=2&canhoto=false",
        content=SAMPLE_NFSE_XML.encode("utf-8"),
        headers={"Content-Type": "application/xml"},
    )
    assert r2.status_code == 200
    assert r2.content.startswith(b"%PDF-")
    assert r2.content != r0.content

    # Malformed XML -> 422
    r_bad = client.post(
        "/v1/danfse/pdf",
        content=b"<NFSe><unclosed>",
        headers={"Content-Type": "application/xml"},
    )
    assert r_bad.status_code == 422
    assert r_bad.json()["erros"][0]["linha"] >= 1

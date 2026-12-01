"""Tests for Simples Nacional Observabilidade, Não-Assistido & Comparador."""

from __future__ import annotations


def test_simples_observabilidade_das_e_ente_gov(client):
    payload = {
        "id": "sn-obs-001",
        "versao": "2026.005",
        "data": "2026-06-15",
        "tpDoc": 55,
        "CRT": 1,
        "tpRegimeIBSCBS": 1,
        "tpEnteGov": 1,
        "rbt12": 360000.0,
        "anexo": "I",
        "itens": [
            {"numero": 1, "ncm": "84713012", "valorOperacao": 2000.0},
        ],
    }
    resp = client.post("/v1/simples-nacional/observabilidade", json=payload)
    assert resp.status_code == 200
    data = resp.json()

    assert data["regimeAplicado"] == "SIMPLES_NACIONAL_DAS"
    codes = {d["codigo"] for d in data["diagnosticos"]}
    assert "VSN-040" in codes
    assert "VSN-005" in codes
    assert data["total"]["vDAS"] > 0
    assert data["total"]["vCreditoTransferivel"] > 0
    assert data["total"]["vCreditoTransferivel"] < data["total"]["vDAS"]


def test_simples_observabilidade_crt_incompativel_e_sublimite(client):
    # CRT=3 -> VSN-001
    resp_crt3 = client.post(
        "/v1/simples-nacional/observabilidade",
        json={
            "id": "sn-crt3",
            "CRT": 3,
            "tpRegimeIBSCBS": 1,
            "itens": [{"numero": 1, "ncm": "84713012", "valorOperacao": 1000.0}],
        },
    )
    assert resp_crt3.status_code == 200
    codes3 = {d["codigo"] for d in resp_crt3.json()["diagnosticos"]}
    assert "VSN-001" in codes3

    # CRT=2 (excesso sublimite) -> VSN-002 + por fora
    resp_crt2 = client.post(
        "/v1/simples-nacional/observabilidade",
        json={
            "id": "sn-crt2",
            "CRT": 2,
            "tpRegimeIBSCBS": 1,
            "itens": [{"numero": 1, "ncm": "84713012", "valorOperacao": 1000.0}],
        },
    )
    assert resp_crt2.status_code == 200
    d2 = resp_crt2.json()
    assert d2["regimeAplicado"] == "SUBLIMITE_EXCEDIDO_REGIME_REGULAR"
    assert "VSN-002" in {d["codigo"] for d in d2["diagnosticos"]}


def test_simples_nao_assistido_fator_r_anexo_iii_e_vsn_diagnostics(client):
    payload = {
        "id": "sn-na-001",
        "tpDoc": 91,
        "opSimpNac": 3,
        "regApIBSCBSSN": 1,
        "regApTribSN": 2,
        "aliquotasEfetivas": {
            "fatorR": 0.30,
            "impedimentoSublimite": False,
            "anexoIII": 9.5,
            "anexoV": 16.5,
        },
        "itens": [
            {"numero": 1, "valorOperacao": 10000.0, "anexo": "V", "nbs": "115021000"},
        ],
    }
    resp = client.post("/v1/simples-nacional/nao-assistido", json=payload)
    assert resp.status_code == 200
    data = resp.json()

    assert data["tpDoc"] == 91
    assert data["elegivelAnexoIII"] is True
    assert data["anexoAplicado"] == "III"
    assert data["aliquotaAplicada"] == 9.5
    assert data["tributos"]["vDAS"] == 950.0

    codes = {d["codigo"] for d in data["diagnosticos"]}
    assert "VSN-018" in codes
    assert "VSN-025" in codes
    assert "VSN-040" in codes


def test_simples_nao_assistido_impedimento_sublimite_e_tpdoc_alerta(client):
    payload = {
        "tpDoc": 55,  # triggers VSN-010
        "opSimpNac": 3,
        "regApIBSCBSSN": 2,
        "regApTribSN": 1,
        "aliquotasEfetivas": {
            "fatorR": 0.15,
            "impedimentoSublimite": True,
            "anexoV": 18.0,
        },
        "valorOperacao": 5000.0,
    }
    resp = client.post("/v1/simples-nacional/nao-assistido", json=payload)
    assert resp.status_code == 200
    data = resp.json()

    assert data["elegivelAnexoIII"] is False
    assert data["anexoAplicado"] == "V"
    assert data["impedimentoSublimite"] is True
    codes = {d["codigo"] for d in data["diagnosticos"]}
    assert {"VSN-010", "VSN-012", "VSN-015", "VSN-019"}.issubset(codes)


def test_comparar_regimes_side_by_side(client):
    payload = {
        "dhFatoGerador": "2033-06-15T10:00:00-03:00",
        "uf": "SP",
        "municipio": 3550308,
        "rbt12": 360000.0,
        "fatorR": 0.30,
        "anexo": "V",
        "itens": [
            {
                "numero": 1,
                "nbs": "115021000",
                "cst": "000",
                "cClassTrib": "000001",
                "baseCalculo": 10000.0,
            }
        ],
    }
    resp = client.post("/v1/comparar-regimes", json=payload)
    assert resp.status_code == 200
    data = resp.json()

    comp = data["comparativo"]
    assert comp["totalRegimeGeral"] == 2650.0  # 26.5% in 2033
    assert comp["totalSimplesDAS"] < comp["totalRegimeGeral"]
    assert comp["regimeMaisEconomico"] == "SIMPLES_DAS"
    assert comp["creditoB2BRegimeGeral"] > comp["creditoB2BSimplesDAS"]
    assert comp["economiaAbsoluta"] > 0

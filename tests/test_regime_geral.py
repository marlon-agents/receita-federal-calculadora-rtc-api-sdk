"""Tests for Regime Geral calculation rules (LC 214/2025 & NT 2026.005)."""

from __future__ import annotations


def test_regime_geral_cesta_basica_reducao_100(client):
    payload = {
        "id": "rg-cesta-001",
        "versao": "2026.005",
        "dhFatoGerador": "2026-06-15T10:00:00-03:00",
        "municipio": 3550308,
        "uf": "SP",
        "itens": [
            {
                "numero": 1,
                "ncm": "10063021",
                "cst": "200",
                "cClassTrib": "200003",
                "baseCalculo": 1000.00,
                "quantidade": 10,
                "unidade": "KG",
                "aliquotasNominais": {"cbs": 8.8, "ibsUf": 12.2, "ibsMun": 5.5},
            }
        ],
    }
    resp = client.post("/v1/regime-geral/calcular", json=payload)
    assert resp.status_code == 200
    assert resp.headers["X-RFB-Engine-Mode"] == "sandbox"

    data = resp.json()
    assert len(data["objetos"]) == 1
    obj = data["objetos"][0]
    assert obj["nObj"] == 1
    assert obj["estadoItem"] == "VALIDO"
    assert obj["erros"] == []

    tc = obj["tribCalc"]
    assert tc["reducaoAliquota"] == 100.0
    assert tc["gIBSCBS"]["gCBS"]["pAliqEfet"] == 0.0
    assert tc["gIBSCBS"]["gCBS"]["vCBS"] == 0.0
    assert tc["gIBSCBS"]["gIBSUF"]["vIBSUF"] == 0.0
    assert tc["gIBSCBS"]["gIBSMun"]["vIBSMun"] == 0.0
    assert len(tc["memoriaCalculo"]) >= 4
    assert data["total"]["vTotalTributos"] == 0.0
    assert data["total"]["itensValidos"] == 1


def test_regime_geral_educacao_saude_reducao_60(client):
    payload = {
        "id": "rg-edu-001",
        "versao": "2026.005",
        "dhFatoGerador": "2033-03-10T09:00:00-03:00",
        "municipio": 3550308,
        "uf": "SP",
        "itens": [
            {
                "numero": 1,
                "nbs": "122011200",
                "cst": "200",
                "cClassTrib": "200028",
                "baseCalculo": 1000.00,
                "aliquotasNominais": {"cbs": 8.8, "ibsUf": 12.2, "ibsMun": 5.5},
            }
        ],
    }
    resp = client.post("/v1/regime-geral/calcular", json=payload)
    assert resp.status_code == 200

    obj = resp.json()["objetos"][0]
    assert obj["estadoItem"] == "VALIDO"
    tc = obj["tribCalc"]
    assert tc["reducaoAliquota"] == 60.0
    # 8.8 * 0.4 = 3.52%, 12.2 * 0.4 = 4.88%, 5.5 * 0.4 = 2.20%
    assert tc["gIBSCBS"]["gCBS"]["pAliqEfet"] == 3.52
    assert tc["gIBSCBS"]["gCBS"]["vCBS"] == 35.20
    assert tc["gIBSCBS"]["gIBSUF"]["pAliqEfet"] == 4.88
    assert tc["gIBSCBS"]["gIBSUF"]["vIBSUF"] == 48.80
    assert tc["gIBSCBS"]["gIBSMun"]["pAliqEfet"] == 2.20
    assert tc["gIBSCBS"]["gIBSMun"]["vIBSMun"] == 22.00
    assert tc["gIBSCBS"]["vIBS"] == 70.80
    assert tc["gIBSCBS"]["vTotalIBSCBS"] == 106.00


def test_regime_geral_imposto_seletivo_compoe_base_ibs_cbs(client):
    payload = {
        "id": "rg-is-001",
        "versao": "2026.005",
        "dhFatoGerador": "2027-06-15T10:00:00-03:00",
        "municipio": 3550308,
        "uf": "SP",
        "itens": [
            {
                "numero": 1,
                "ncm": "22030000",
                "cst": "000",
                "cClassTrib": "000001",
                "baseCalculo": 1000.00,
                "quantidade": 100,
                "unidade": "L",
                "impostoSeletivo": {
                    "cst": "000",
                    "cClassTrib": "000001",
                    "baseCalculo": 1000.00,
                    "aliquotaAdValorem": 14.0,
                },
                "aliquotasNominais": {"cbs": 10.0, "ibsUf": 10.0, "ibsMun": 5.0},
            }
        ],
    }
    resp = client.post("/v1/regime-geral/calcular", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    tc = data["objetos"][0]["tribCalc"]

    # vIS = 14% of 1000 = 140.00
    assert tc["gIS"]["vBCIS"] == 1000.0
    assert tc["gIS"]["vIS"] == 140.0

    # LC 214/2025 Art. 12: CBS/IBS base = Base IS + vIS = 1140.00
    assert tc["vBC"] == 1140.0
    assert tc["gIBSCBS"]["vBC"] == 1140.0
    assert tc["gIBSCBS"]["gCBS"]["vCBS"] == 114.0
    assert tc["gIBSCBS"]["gIBSUF"]["vIBSUF"] == 114.0
    assert tc["gIBSCBS"]["gIBSMun"]["vIBSMun"] == 57.0
    assert data["total"]["vIS"] == 140.0
    assert data["total"]["vTotalTributos"] == 425.0
    assert any("Base IS" in line for line in tc["memoriaCalculo"])


def test_regime_geral_ncm_mismatch_emits_reg_011(client):
    payload = {
        "id": "rg-mismatch-001",
        "versao": "2026.005",
        "dhFatoGerador": "2026-06-15T10:00:00-03:00",
        "municipio": 3550308,
        "uf": "SP",
        "itens": [
            {
                "numero": 1,
                "ncm": "02013000",
                "cst": "200",
                "cClassTrib": "200035",
                "baseCalculo": 500.00,
            }
        ],
    }
    resp = client.post("/v1/regime-geral/calcular", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    obj = data["objetos"][0]

    assert obj["estadoItem"] == "INCONSISTENCIA_ENTRADA"
    assert obj["tribCalc"] is None
    assert len(obj["erros"]) == 1
    assert obj["erros"][0]["codigo"] == "REG-011"
    assert "200003" in obj["erros"][0]["mensagem"]
    assert data["total"]["itensComInconsistencia"] == 1
    assert data["total"]["itensValidos"] == 0


def test_regime_geral_observabilidade_mista(client):
    payload = {
        "id": "rg-obs-mix",
        "dhFatoGerador": "2026-06-15T10:00:00-03:00",
        "municipio": 3550308,
        "uf": "SP",
        "itens": [
            {"numero": 1, "ncm": "10063021", "cst": "200", "cClassTrib": "200003", "baseCalculo": 200.0},
            {"numero": 2, "ncm": "02013000", "cst": "200", "cClassTrib": "200035", "baseCalculo": 300.0},
        ],
    }
    resp = client.post("/v1/regime-geral/observabilidade", json=payload)
    assert resp.status_code == 200
    data = resp.json()

    obs = data["observabilidade"]
    assert obs["protocolo"].startswith("OBS-RG-")
    assert obs["itensProcessados"] == 2
    assert obs["itensValidos"] == 1
    assert obs["itensComInconsistencia"] == 1
    assert any("REG-011" in a for a in obs["alertas"])
    assert len(obs["memoriaConsolidada"]) >= 2

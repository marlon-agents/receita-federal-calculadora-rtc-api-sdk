"""Official LC 214/2025 & NT 2026.005 Dados Abertos catalogs and lookup helpers."""

from __future__ import annotations

from typing import Any

from rfb_rtc_gateway.schemas.rfb_contracts import DadosAbertosResponse

# ---------------------------------------------------------------------------
# NCM Catalog (Bens)
# ---------------------------------------------------------------------------

NCM_CATALOG: list[dict[str, Any]] = [
    {
        "codigo": "10063021",
        "descricao": "Arroz semibranqueado ou branqueado, polido ou brunido (parboilizado ou não)",
        "capitulo": "10",
        "cClassTribRecomendado": "200003",
        "cstRecomendado": "200",
        "reducaoAliquota": 100.0,
        "sujeitoIS": False,
        "aliquotaISPadrao": 0.0,
        "anexoLC214": "Anexo I - Cesta Básica Nacional de Alimentos",
        "fundamentacao": "LC 214/2025, Art. 125 e Anexo I",
    },
    {
        "codigo": "02013000",
        "descricao": "Carnes de animais da espécie bovina, frescas ou refrigeradas, desossadas",
        "capitulo": "02",
        "cClassTribRecomendado": "200003",
        "cstRecomendado": "200",
        "reducaoAliquota": 100.0,
        "sujeitoIS": False,
        "aliquotaISPadrao": 0.0,
        "anexoLC214": "Anexo I - Cesta Básica Nacional de Alimentos",
        "fundamentacao": "LC 214/2025, Art. 125 e Anexo I (item 16)",
    },
    {
        "codigo": "04012010",
        "descricao": "Leite fluido pasteurizado ou esterilizado (UHT), com teor de matérias gordas > 1% e <= 6%",
        "capitulo": "04",
        "cClassTribRecomendado": "200003",
        "cstRecomendado": "200",
        "reducaoAliquota": 100.0,
        "sujeitoIS": False,
        "aliquotaISPadrao": 0.0,
        "anexoLC214": "Anexo I - Cesta Básica Nacional de Alimentos",
        "fundamentacao": "LC 214/2025, Art. 125 e Anexo I",
    },
    {
        "codigo": "07133399",
        "descricao": "Feijão comum (Phaseolus vulgaris), seco, em grão",
        "capitulo": "07",
        "cClassTribRecomendado": "200003",
        "cstRecomendado": "200",
        "reducaoAliquota": 100.0,
        "sujeitoIS": False,
        "aliquotaISPadrao": 0.0,
        "anexoLC214": "Anexo I - Cesta Básica Nacional de Alimentos",
        "fundamentacao": "LC 214/2025, Art. 125 e Anexo I",
    },
    {
        "codigo": "07020000",
        "descricao": "Tomates frescos ou refrigerados",
        "capitulo": "07",
        "cClassTribRecomendado": "200035",
        "cstRecomendado": "200",
        "reducaoAliquota": 100.0,
        "sujeitoIS": False,
        "aliquotaISPadrao": 0.0,
        "anexoLC214": "Anexo XV - Produtos Hortícolas, Frutas e Ovos",
        "fundamentacao": "LC 214/2025, Art. 148 e Anexo XV",
    },
    {
        "codigo": "08039000",
        "descricao": "Bananas frescas ou secas (exceto bananas-da-terra)",
        "capitulo": "08",
        "cClassTribRecomendado": "200035",
        "cstRecomendado": "200",
        "reducaoAliquota": 100.0,
        "sujeitoIS": False,
        "aliquotaISPadrao": 0.0,
        "anexoLC214": "Anexo XV - Produtos Hortícolas, Frutas e Ovos",
        "fundamentacao": "LC 214/2025, Art. 148 e Anexo XV",
    },
    {
        "codigo": "04072100",
        "descricao": "Ovos frescos de aves da espécie Gallus domesticus",
        "capitulo": "04",
        "cClassTribRecomendado": "200035",
        "cstRecomendado": "200",
        "reducaoAliquota": 100.0,
        "sujeitoIS": False,
        "aliquotaISPadrao": 0.0,
        "anexoLC214": "Anexo XV - Produtos Hortícolas, Frutas e Ovos",
        "fundamentacao": "LC 214/2025, Art. 148 e Anexo XV",
    },
    {
        "codigo": "22030000",
        "descricao": "Cervejas de malte (bebida alcoólica sujeita ao Imposto Seletivo)",
        "capitulo": "22",
        "cClassTribRecomendado": "000001",
        "cstRecomendado": "000",
        "reducaoAliquota": 0.0,
        "sujeitoIS": True,
        "aliquotaISPadrao": 14.0,
        "anexoLC214": "Imposto Seletivo - Bebidas Alcoólicas",
        "fundamentacao": "LC 214/2025, Art. 409, inciso III e Art. 12 §1º inc. II",
    },
    {
        "codigo": "22021000",
        "descricao": "Águas minerais e gaseificadas adicionadas de açúcar (bebidas açucaradas)",
        "capitulo": "22",
        "cClassTribRecomendado": "000001",
        "cstRecomendado": "000",
        "reducaoAliquota": 0.0,
        "sujeitoIS": True,
        "aliquotaISPadrao": 8.0,
        "anexoLC214": "Imposto Seletivo - Bebidas Açucaradas",
        "fundamentacao": "LC 214/2025, Art. 409, inciso IV",
    },
    {
        "codigo": "24022000",
        "descricao": "Cigarros contendo tabaco (produto fumígeno sujeito ao Imposto Seletivo)",
        "capitulo": "24",
        "cClassTribRecomendado": "000001",
        "cstRecomendado": "000",
        "reducaoAliquota": 0.0,
        "sujeitoIS": True,
        "aliquotaISPadrao": 35.0,
        "anexoLC214": "Imposto Seletivo - Produtos Fumígenos",
        "fundamentacao": "LC 214/2025, Art. 409, inciso II",
    },
    {
        "codigo": "87032310",
        "descricao": "Automóveis de passageiros com motor a explosão de cilindrada > 1.500 cm³ e <= 3.000 cm³",
        "capitulo": "87",
        "cClassTribRecomendado": "000001",
        "cstRecomendado": "000",
        "reducaoAliquota": 0.0,
        "sujeitoIS": True,
        "aliquotaISPadrao": 6.5,
        "anexoLC214": "Imposto Seletivo - Veículos",
        "fundamentacao": "LC 214/2025, Art. 409, inciso I",
    },
    {
        "codigo": "30049099",
        "descricao": "Medicamentos de uso humano acondicionados para venda a retalho",
        "capitulo": "30",
        "cClassTribRecomendado": "200030",
        "cstRecomendado": "200",
        "reducaoAliquota": 60.0,
        "sujeitoIS": False,
        "aliquotaISPadrao": 0.0,
        "anexoLC214": "Anexo XIV - Medicamentos",
        "fundamentacao": "LC 214/2025, Art. 146 e Anexo XIV",
    },
    {
        "codigo": "90189099",
        "descricao": "Instrumentos e aparelhos para medicina, cirurgia e odontologia",
        "capitulo": "90",
        "cClassTribRecomendado": "200030",
        "cstRecomendado": "200",
        "reducaoAliquota": 60.0,
        "sujeitoIS": False,
        "aliquotaISPadrao": 0.0,
        "anexoLC214": "Anexo IV - Dispositivos Médicos",
        "fundamentacao": "LC 214/2025, Art. 132 e Anexo IV",
    },
    {
        "codigo": "84713012",
        "descricao": "Máquinas automáticas para processamento de dados portáteis (Notebooks)",
        "capitulo": "84",
        "cClassTribRecomendado": "000001",
        "cstRecomendado": "000",
        "reducaoAliquota": 0.0,
        "sujeitoIS": False,
        "aliquotaISPadrao": 0.0,
        "anexoLC214": "Tributação Integral",
        "fundamentacao": "LC 214/2025, Art. 4º",
    },
]

# ---------------------------------------------------------------------------
# NBS Catalog (Serviços)
# ---------------------------------------------------------------------------

NBS_CATALOG: list[dict[str, Any]] = [
    {
        "codigo": "122011200",
        "descricao": "Serviços de educação superior e ensino técnico/profissional",
        "cClassTribRecomendado": "200028",
        "cstRecomendado": "200",
        "reducaoAliquota": 60.0,
        "anexoLC214": "Anexo II - Serviços de Educação",
        "fundamentacao": "LC 214/2025, Art. 129 e Anexo II",
    },
    {
        "codigo": "123011100",
        "descricao": "Serviços hospitalares e de internação clínica",
        "cClassTribRecomendado": "200028",
        "cstRecomendado": "200",
        "reducaoAliquota": 60.0,
        "anexoLC214": "Anexo III - Serviços de Saúde",
        "fundamentacao": "LC 214/2025, Art. 130 e Anexo III",
    },
    {
        "codigo": "123012100",
        "descricao": "Serviços de consultas médicas ambulatoriais e odontológicas",
        "cClassTribRecomendado": "200028",
        "cstRecomendado": "200",
        "reducaoAliquota": 60.0,
        "anexoLC214": "Anexo III - Serviços de Saúde",
        "fundamentacao": "LC 214/2025, Art. 130 e Anexo III",
    },
    {
        "codigo": "115021000",
        "descricao": "Serviços de desenvolvimento, licenciamento e suporte de software (SaaS/TI)",
        "cClassTribRecomendado": "000001",
        "cstRecomendado": "000",
        "reducaoAliquota": 0.0,
        "anexoLC214": "Tributação Integral",
        "fundamentacao": "LC 214/2025, Art. 4º",
    },
    {
        "codigo": "114011100",
        "descricao": "Serviços de consultoria em gestão empresarial e auditoria",
        "cClassTribRecomendado": "000001",
        "cstRecomendado": "000",
        "reducaoAliquota": 0.0,
        "anexoLC214": "Tributação Integral",
        "fundamentacao": "LC 214/2025, Art. 4º",
    },
    {
        "codigo": "106011000",
        "descricao": "Serviços de transporte coletivo rodoviário e metroviário de passageiros",
        "cClassTribRecomendado": "200038",
        "cstRecomendado": "200",
        "reducaoAliquota": 60.0,
        "anexoLC214": "Transporte Coletivo de Passageiros",
        "fundamentacao": "LC 214/2025, Art. 142",
    },
]

# ---------------------------------------------------------------------------
# CST Catalog (NT 2026.005)
# ---------------------------------------------------------------------------

CST_CATALOG: list[dict[str, Any]] = [
    {"codigo": "000", "descricao": "Tributação integral", "exigeReducao": False, "incideIBSCBS": True},
    {"codigo": "010", "descricao": "Tributação com alíquotas uniformes", "exigeReducao": False, "incideIBSCBS": True},
    {"codigo": "200", "descricao": "Alíquota reduzida (30%, 60% ou 100%)", "exigeReducao": True, "incideIBSCBS": True},
    {"codigo": "220", "descricao": "Alíquota fixa (regimes específicos)", "exigeReducao": False, "incideIBSCBS": True},
    {"codigo": "400", "descricao": "Isenção", "exigeReducao": False, "incideIBSCBS": False},
    {"codigo": "410", "descricao": "Imunidade e não incidência", "exigeReducao": False, "incideIBSCBS": False},
    {"codigo": "510", "descricao": "Diferimento", "exigeReducao": False, "incideIBSCBS": True},
    {"codigo": "550", "descricao": "Suspensão", "exigeReducao": False, "incideIBSCBS": False},
    {"codigo": "620", "descricao": "Tributação monofásica", "exigeReducao": False, "incideIBSCBS": True},
    {"codigo": "800", "descricao": "Transferência de crédito", "exigeReducao": False, "incideIBSCBS": False},
    {"codigo": "810", "descricao": "Ajuste de IBS na Zona Franca de Manaus", "exigeReducao": False, "incideIBSCBS": True},
]

# ---------------------------------------------------------------------------
# cClassTrib Catalog (NT 2026.005 + LC 214/2025)
# ---------------------------------------------------------------------------

CCLASSTRIB_CATALOG: list[dict[str, Any]] = [
    {
        "codigo": "000001",
        "cst": "000",
        "descricao": "Situações tributadas integralmente pelo IBS e CBS",
        "reducaoAliquota": 0.0,
        "fundamentacao": "LC 214/2025, Art. 4º e Art. 14",
        "ncmPermitidos": [],
        "nbsPermitidos": [],
        "ncmIncompativeis": [],
    },
    {
        "codigo": "200003",
        "cst": "200",
        "descricao": "Cesta Básica Nacional de Alimentos — Redução de 100% nas alíquotas de IBS e CBS",
        "reducaoAliquota": 100.0,
        "fundamentacao": "LC 214/2025, Art. 125 e Anexo I",
        "ncmPermitidos": ["10063021", "02013000", "04012010", "07133399", "15079011"],
        "nbsPermitidos": [],
        "ncmIncompativeis": ["22030000", "24022000", "84713012", "87032310"],
    },
    {
        "codigo": "200028",
        "cst": "200",
        "descricao": "Serviços de Educação e Saúde — Redução de 60% nas alíquotas de IBS e CBS",
        "reducaoAliquota": 60.0,
        "fundamentacao": "LC 214/2025, Arts. 129 e 130, Anexos II e III",
        "ncmPermitidos": [],
        "nbsPermitidos": ["122011200", "123011100", "123012100"],
        "ncmIncompativeis": ["22030000", "24022000", "84713012"],
    },
    {
        "codigo": "200029",
        "cst": "200",
        "descricao": "Serviços de Saúde Humana — Redução de 60%",
        "reducaoAliquota": 60.0,
        "fundamentacao": "LC 214/2025, Art. 130 e Anexo III",
        "ncmPermitidos": [],
        "nbsPermitidos": ["123011100", "123012100"],
        "ncmIncompativeis": ["22030000", "24022000"],
    },
    {
        "codigo": "200030",
        "cst": "200",
        "descricao": "Dispositivos Médicos, Acessibilidade e Medicamentos — Redução de 60%",
        "reducaoAliquota": 60.0,
        "fundamentacao": "LC 214/2025, Arts. 132 e 146, Anexos IV e XIV",
        "ncmPermitidos": ["30049099", "90189099"],
        "nbsPermitidos": [],
        "ncmIncompativeis": ["22030000", "02013000"],
    },
    {
        "codigo": "200034",
        "cst": "200",
        "descricao": "Alimentos destinados ao consumo humano — Redução de 60%",
        "reducaoAliquota": 60.0,
        "fundamentacao": "LC 214/2025, Art. 135 e Anexo VII",
        "ncmPermitidos": [],
        "nbsPermitidos": [],
        "ncmIncompativeis": ["22030000", "24022000", "84713012"],
    },
    {
        "codigo": "200035",
        "cst": "200",
        "descricao": "Produtos hortícolas, frutas e ovos — Redução de 100% (Anexo XV)",
        "reducaoAliquota": 100.0,
        "fundamentacao": "LC 214/2025, Art. 148 e Anexo XV",
        "ncmPermitidos": ["07020000", "08039000", "04072100"],
        "nbsPermitidos": [],
        "ncmIncompativeis": ["02013000", "10063021", "22030000", "84713012"],
    },
    {
        "codigo": "200038",
        "cst": "200",
        "descricao": "Transporte coletivo de passageiros rodoviário, ferroviário e hidroviário — Redução de 60%",
        "reducaoAliquota": 60.0,
        "fundamentacao": "LC 214/2025, Art. 142",
        "ncmPermitidos": [],
        "nbsPermitidos": ["106011000"],
        "ncmIncompativeis": [],
    },
    {
        "codigo": "410001",
        "cst": "410",
        "descricao": "Exportação de bens e serviços — Imunidade constitucional",
        "reducaoAliquota": 100.0,
        "fundamentacao": "CF/88 Art. 156-A §1º III; LC 214/2025, Art. 79",
        "ncmPermitidos": [],
        "nbsPermitidos": [],
        "ncmIncompativeis": [],
    },
    {
        "codigo": "510001",
        "cst": "510",
        "descricao": "Diferimento em operações com insumos agropecuários",
        "reducaoAliquota": 0.0,
        "fundamentacao": "LC 214/2025, Art. 138",
        "ncmPermitidos": [],
        "nbsPermitidos": [],
        "ncmIncompativeis": [],
    },
    {
        "codigo": "620001",
        "cst": "620",
        "descricao": "Tributação monofásica sobre combustíveis",
        "reducaoAliquota": 0.0,
        "fundamentacao": "LC 214/2025, Art. 172",
        "ncmPermitidos": [],
        "nbsPermitidos": [],
        "ncmIncompativeis": [],
    },
]

# ---------------------------------------------------------------------------
# Alíquotas Catalog (Cronograma de Transição LC 214/2025 + UFs)
# ---------------------------------------------------------------------------

TRANSICAO_ALIQUOTAS: dict[int, dict[str, Any]] = {
    2026: {
        "ano": 2026,
        "fase": "Ano-teste (LC 214/2025, Art. 343)",
        "cbs": 0.90,
        "ibsUf": 0.10,
        "ibsMun": 0.00,
        "totalReferencia": 1.00,
        "extincaoPISCOFINS": False,
        "extincaoICMSISS": False,
    },
    2027: {
        "ano": 2027,
        "fase": "CBS plena + extinção PIS/COFINS + início IS",
        "cbs": 8.80,
        "ibsUf": 0.05,
        "ibsMun": 0.05,
        "totalReferencia": 8.90,
        "extincaoPISCOFINS": True,
        "extincaoICMSISS": False,
    },
    2028: {
        "ano": 2028,
        "fase": "CBS plena + IBS teste (0,1%)",
        "cbs": 8.80,
        "ibsUf": 0.05,
        "ibsMun": 0.05,
        "totalReferencia": 8.90,
        "extincaoPISCOFINS": True,
        "extincaoICMSISS": False,
    },
    2029: {
        "ano": 2029,
        "fase": "Transição gradual IBS (10% da alíquota de referência)",
        "cbs": 8.80,
        "ibsUf": 1.22,
        "ibsMun": 0.55,
        "totalReferencia": 10.57,
        "extincaoPISCOFINS": True,
        "extincaoICMSISS": False,
    },
    2030: {
        "ano": 2030,
        "fase": "Transição gradual IBS (20% da alíquota de referência)",
        "cbs": 8.80,
        "ibsUf": 2.44,
        "ibsMun": 1.10,
        "totalReferencia": 12.34,
        "extincaoPISCOFINS": True,
        "extincaoICMSISS": False,
    },
    2031: {
        "ano": 2031,
        "fase": "Transição gradual IBS (30% da alíquota de referência)",
        "cbs": 8.80,
        "ibsUf": 3.66,
        "ibsMun": 1.65,
        "totalReferencia": 14.11,
        "extincaoPISCOFINS": True,
        "extincaoICMSISS": False,
    },
    2032: {
        "ano": 2032,
        "fase": "Transição gradual IBS (40% da alíquota de referência)",
        "cbs": 8.80,
        "ibsUf": 4.88,
        "ibsMun": 2.20,
        "totalReferencia": 15.88,
        "extincaoPISCOFINS": True,
        "extincaoICMSISS": False,
    },
    2033: {
        "ano": 2033,
        "fase": "Vigência plena CBS + IBS (extinção integral de ICMS e ISS)",
        "cbs": 8.80,
        "ibsUf": 12.20,
        "ibsMun": 5.50,
        "totalReferencia": 26.50,
        "extincaoPISCOFINS": True,
        "extincaoICMSISS": True,
    },
}

UF_ALIQUOTAS_REFERENCIA: list[dict[str, Any]] = [
    {"uf": "SP", "municipioCapital": "3550308", "nomeCapital": "São Paulo", "ibsUfPlena": 12.20, "ibsMunPlena": 5.50, "cbsPlena": 8.80},
    {"uf": "RJ", "municipioCapital": "3304557", "nomeCapital": "Rio de Janeiro", "ibsUfPlena": 12.60, "ibsMunPlena": 5.50, "cbsPlena": 8.80},
    {"uf": "MG", "municipioCapital": "3106200", "nomeCapital": "Belo Horizonte", "ibsUfPlena": 12.20, "ibsMunPlena": 5.50, "cbsPlena": 8.80},
    {"uf": "RS", "municipioCapital": "4314902", "nomeCapital": "Porto Alegre", "ibsUfPlena": 12.10, "ibsMunPlena": 5.40, "cbsPlena": 8.80},
    {"uf": "PR", "municipioCapital": "4106902", "nomeCapital": "Curitiba", "ibsUfPlena": 12.00, "ibsMunPlena": 5.50, "cbsPlena": 8.80},
    {"uf": "SC", "municipioCapital": "4205407", "nomeCapital": "Florianópolis", "ibsUfPlena": 11.90, "ibsMunPlena": 5.30, "cbsPlena": 8.80},
    {"uf": "BA", "municipioCapital": "2927408", "nomeCapital": "Salvador", "ibsUfPlena": 12.40, "ibsMunPlena": 5.50, "cbsPlena": 8.80},
    {"uf": "DF", "municipioCapital": "5300108", "nomeCapital": "Brasília", "ibsUfPlena": 12.20, "ibsMunPlena": 5.50, "cbsPlena": 8.80},
    {"uf": "CE", "municipioCapital": "2304400", "nomeCapital": "Fortaleza", "ibsUfPlena": 12.40, "ibsMunPlena": 5.50, "cbsPlena": 8.80},
    {"uf": "PE", "municipioCapital": "2611606", "nomeCapital": "Recife", "ibsUfPlena": 12.40, "ibsMunPlena": 5.50, "cbsPlena": 8.80},
]

# ---------------------------------------------------------------------------
# Simples Nacional Anexos (LC 123/2006 + LC 214/2025)
# ---------------------------------------------------------------------------

ATIVIDADES_SIMPLES_CATALOG: list[dict[str, Any]] = [
    {
        "anexo": "I",
        "nome": "Comércio",
        "sujeitoFatorR": False,
        "sublimiteReceita": 3600000.00,
        "limiteReceita": 4800000.00,
        "aliquotaReferenciaFaixa2": 7.30,
        "percentualIBSCBSNoDAS": 0.34,
        "cnaesExemplo": ["4711-3/02", "4751-2/01", "4781-4/00"],
        "faixas": [
            {"faixa": 1, "rbt12Ate": 180000.0, "aliquotaNominal": 4.00, "parcelaDeduzir": 0.0},
            {"faixa": 2, "rbt12Ate": 360000.0, "aliquotaNominal": 7.30, "parcelaDeduzir": 5940.0},
            {"faixa": 3, "rbt12Ate": 720000.0, "aliquotaNominal": 9.50, "parcelaDeduzir": 13860.0},
            {"faixa": 4, "rbt12Ate": 1800000.0, "aliquotaNominal": 10.70, "parcelaDeduzir": 22500.0},
            {"faixa": 5, "rbt12Ate": 3600000.0, "aliquotaNominal": 14.30, "parcelaDeduzir": 87300.0},
            {"faixa": 6, "rbt12Ate": 4800000.0, "aliquotaNominal": 19.00, "parcelaDeduzir": 378000.0},
        ],
    },
    {
        "anexo": "II",
        "nome": "Indústria",
        "sujeitoFatorR": False,
        "sublimiteReceita": 3600000.00,
        "limiteReceita": 4800000.00,
        "aliquotaReferenciaFaixa2": 7.80,
        "percentualIBSCBSNoDAS": 0.32,
        "cnaesExemplo": ["1091-1/01", "2599-3/99", "3101-2/00"],
        "faixas": [
            {"faixa": 1, "rbt12Ate": 180000.0, "aliquotaNominal": 4.50, "parcelaDeduzir": 0.0},
            {"faixa": 2, "rbt12Ate": 360000.0, "aliquotaNominal": 7.80, "parcelaDeduzir": 5940.0},
            {"faixa": 3, "rbt12Ate": 720000.0, "aliquotaNominal": 10.00, "parcelaDeduzir": 13860.0},
            {"faixa": 4, "rbt12Ate": 1800000.0, "aliquotaNominal": 11.20, "parcelaDeduzir": 22500.0},
            {"faixa": 5, "rbt12Ate": 3600000.0, "aliquotaNominal": 14.70, "parcelaDeduzir": 85500.0},
            {"faixa": 6, "rbt12Ate": 4800000.0, "aliquotaNominal": 30.00, "parcelaDeduzir": 720000.0},
        ],
    },
    {
        "anexo": "III",
        "nome": "Serviços (instalação, reparos, agências e Fator R >= 28%)",
        "sujeitoFatorR": True,
        "sublimiteReceita": 3600000.00,
        "limiteReceita": 4800000.00,
        "aliquotaReferenciaFaixa2": 11.20,
        "percentualIBSCBSNoDAS": 0.335,
        "cnaesExemplo": ["6201-5/01", "6204-0/00", "8630-5/03"],
        "faixas": [
            {"faixa": 1, "rbt12Ate": 180000.0, "aliquotaNominal": 6.00, "parcelaDeduzir": 0.0},
            {"faixa": 2, "rbt12Ate": 360000.0, "aliquotaNominal": 11.20, "parcelaDeduzir": 9360.0},
            {"faixa": 3, "rbt12Ate": 720000.0, "aliquotaNominal": 13.50, "parcelaDeduzir": 17640.0},
            {"faixa": 4, "rbt12Ate": 1800000.0, "aliquotaNominal": 16.00, "parcelaDeduzir": 35640.0},
            {"faixa": 5, "rbt12Ate": 3600000.0, "aliquotaNominal": 21.00, "parcelaDeduzir": 125640.0},
            {"faixa": 6, "rbt12Ate": 4800000.0, "aliquotaNominal": 33.00, "parcelaDeduzir": 648000.0},
        ],
    },
    {
        "anexo": "IV",
        "nome": "Serviços (construção civil, vigilância, limpeza, advocacia)",
        "sujeitoFatorR": False,
        "sublimiteReceita": 3600000.00,
        "limiteReceita": 4800000.00,
        "aliquotaReferenciaFaixa2": 9.00,
        "percentualIBSCBSNoDAS": 0.40,
        "cnaesExemplo": ["4120-4/00", "6911-7/01", "8121-4/00"],
        "faixas": [
            {"faixa": 1, "rbt12Ate": 180000.0, "aliquotaNominal": 4.50, "parcelaDeduzir": 0.0},
            {"faixa": 2, "rbt12Ate": 360000.0, "aliquotaNominal": 9.00, "parcelaDeduzir": 8100.0},
            {"faixa": 3, "rbt12Ate": 720000.0, "aliquotaNominal": 10.20, "parcelaDeduzir": 12420.0},
            {"faixa": 4, "rbt12Ate": 1800000.0, "aliquotaNominal": 14.00, "parcelaDeduzir": 39780.0},
            {"faixa": 5, "rbt12Ate": 3600000.0, "aliquotaNominal": 22.00, "parcelaDeduzir": 183780.0},
            {"faixa": 6, "rbt12Ate": 4800000.0, "aliquotaNominal": 33.00, "parcelaDeduzir": 828000.0},
        ],
    },
    {
        "anexo": "V",
        "nome": "Serviços intelectuais (TI, engenharia, consultoria com Fator R < 28%)",
        "sujeitoFatorR": True,
        "sublimiteReceita": 3600000.00,
        "limiteReceita": 4800000.00,
        "aliquotaReferenciaFaixa2": 18.00,
        "percentualIBSCBSNoDAS": 0.25,
        "cnaesExemplo": ["6202-3/00", "7112-0/00", "7020-4/00"],
        "faixas": [
            {"faixa": 1, "rbt12Ate": 180000.0, "aliquotaNominal": 15.50, "parcelaDeduzir": 0.0},
            {"faixa": 2, "rbt12Ate": 360000.0, "aliquotaNominal": 18.00, "parcelaDeduzir": 4500.0},
            {"faixa": 3, "rbt12Ate": 720000.0, "aliquotaNominal": 19.50, "parcelaDeduzir": 9900.0},
            {"faixa": 4, "rbt12Ate": 1800000.0, "aliquotaNominal": 20.50, "parcelaDeduzir": 17100.0},
            {"faixa": 5, "rbt12Ate": 3600000.0, "aliquotaNominal": 23.00, "parcelaDeduzir": 62100.0},
            {"faixa": 6, "rbt12Ate": 4800000.0, "aliquotaNominal": 30.50, "parcelaDeduzir": 540000.0},
        ],
    },
]

# ---------------------------------------------------------------------------
# Fundamentações Legais (LC 214/2025, EC 132/2023, LC 123/2006, NT 2026.005)
# ---------------------------------------------------------------------------

FUNDAMENTACOES_CATALOG: list[dict[str, Any]] = [
    {
        "codigo": "FUND-001",
        "norma": "LC 214/2025",
        "dispositivo": "Art. 4º e Art. 14",
        "tema": "Incidência e tributação integral de IBS e CBS",
        "resumo": "Estabelece o fato gerador oneroso de operações com bens e serviços e aplicação das alíquotas de referência.",
    },
    {
        "codigo": "FUND-002",
        "norma": "LC 214/2025",
        "dispositivo": "Art. 12, §1º, inciso II",
        "tema": "Inclusão do Imposto Seletivo na base de cálculo do IBS e da CBS",
        "resumo": "O valor do Imposto Seletivo (vIS) integra a base de cálculo do IBS e da CBS (Base IBS/CBS = Base IS + vIS).",
    },
    {
        "codigo": "FUND-003",
        "norma": "LC 214/2025",
        "dispositivo": "Art. 12, §2º e Art. 343",
        "tema": "Exclusão de tributos antigos da base durante a transição (2026–2032)",
        "resumo": "Exclui PIS/COFINS em 2026 (extintos em 2027) e ICMS/FCP/ISS entre 2026 e 2032 (extintos em 2033).",
    },
    {
        "codigo": "FUND-004",
        "norma": "LC 214/2025",
        "dispositivo": "Art. 41, §§1º e 2º",
        "tema": "Opção do Simples Nacional pelo recolhimento de IBS/CBS no DAS ou por fora",
        "resumo": "Permite ao optante do Simples recolher IBS/CBS por fora no Regime Regular para transferir crédito integral B2B.",
    },
    {
        "codigo": "FUND-005",
        "norma": "LC 214/2025",
        "dispositivo": "Art. 125 e Anexo I",
        "tema": "Cesta Básica Nacional de Alimentos (redução de 100%)",
        "resumo": "Reduz a zero (redução de 100%) as alíquotas de IBS e CBS dos itens essenciais listados no Anexo I.",
    },
    {
        "codigo": "FUND-006",
        "norma": "LC 214/2025",
        "dispositivo": "Arts. 129 e 130, Anexos II e III",
        "tema": "Serviços de Educação e Saúde (redução de 60%)",
        "resumo": "Concede redução de 60% nas alíquotas de IBS e CBS para serviços educacionais e de saúde humana.",
    },
    {
        "codigo": "FUND-007",
        "norma": "LC 214/2025",
        "dispositivo": "Art. 148 e Anexo XV",
        "tema": "Produtos hortícolas, frutas e ovos (redução de 100%)",
        "resumo": "Alíquota zero para produtos hortícolas, frutas e ovos classificados no Anexo XV (cClassTrib 200035).",
    },
    {
        "codigo": "FUND-008",
        "norma": "LC 214/2025",
        "dispositivo": "Art. 409",
        "tema": "Imposto Seletivo sobre bens e serviços prejudiciais à saúde ou ao meio ambiente",
        "resumo": "Institui incidência do IS sobre bebidas alcoólicas, fumígenos, bebidas açucaradas, veículos e bens minerais.",
    },
    {
        "codigo": "FUND-009",
        "norma": "LC 123/2006",
        "dispositivo": "Art. 18, §5º-J",
        "tema": "Fator R (>= 28%) no Simples Nacional",
        "resumo": "Atividades do Anexo V com razão folha/receita >= 28% são tributadas pelas alíquotas menores do Anexo III.",
    },
    {
        "codigo": "FUND-010",
        "norma": "NT 2026.005",
        "dispositivo": "Grupos XML <IBSCBS> e <IS>",
        "tema": "Layout técnico NF-e / NFC-e / NFS-e da Reforma Tributária",
        "resumo": "Especifica os grupos XML oficiais, validações de schema e códigos de diagnóstico REG-* e VSN-*.",
    },
]

# ---------------------------------------------------------------------------
# Diagnostics & Error Codes Catalog (REG-*, VSN-001..VSN-040, XML-*)
# ---------------------------------------------------------------------------

ERROS_CATALOG: list[dict[str, Any]] = [
    {"codigo": "REG-001", "modulo": "regime-geral", "severidade": "ERRO", "descricao": "Item sem código NCM (bem) ou NBS (serviço) informado."},
    {"codigo": "REG-002", "modulo": "regime-geral", "severidade": "ERRO", "descricao": "Base de cálculo negativa informada no item."},
    {"codigo": "REG-005", "modulo": "regime-geral", "severidade": "ERRO", "descricao": "Prefixo do cClassTrib incompatível com o CST informado."},
    {"codigo": "REG-008", "modulo": "regime-geral", "severidade": "ERRO", "descricao": "Código CST ou cClassTrib não reconhecido na tabela NT 2026.005."},
    {"codigo": "REG-011", "modulo": "regime-geral", "severidade": "ERRO", "descricao": "Incompatibilidade entre NCM/NBS informado e o código cClassTrib selecionado (Anexos LC 214/2025)."},
    {"codigo": "REG-012", "modulo": "regime-geral", "severidade": "ERRO", "descricao": "UF ou código IBGE de município inválido."},
    {"codigo": "VSN-001", "modulo": "simples-nacional", "severidade": "ERRO", "descricao": "CRT=3 (Regime Normal) incompatível com o motor do Simples Nacional."},
    {"codigo": "VSN-002", "modulo": "simples-nacional", "severidade": "ALERTA", "descricao": "CRT=2 (Excesso de sublimite) requer apuração de IBS/CBS pelo Regime Regular (por fora)."},
    {"codigo": "VSN-003", "modulo": "simples-nacional", "severidade": "INFO", "descricao": "Contribuinte MEI (CRT=4 / opSimpNac=2): tratamento simplificado SIMEI sem destaque de IBS/CBS."},
    {"codigo": "VSN-005", "modulo": "simples-nacional", "severidade": "INFO", "descricao": "Operação com Ente Governamental (tpEnteGov): sujeita a regras específicas de compras públicas."},
    {"codigo": "VSN-008", "modulo": "simples-nacional", "severidade": "ERRO", "descricao": "opSimpNac=1 (Não optante) incompatível com o endpoint Simples Nacional Não-Assistido."},
    {"codigo": "VSN-010", "modulo": "simples-nacional", "severidade": "ALERTA", "descricao": "tpDoc diferente de 91 (NFS-e / Não-Assistido) recebido no módulo /nao-assistido."},
    {"codigo": "VSN-012", "modulo": "simples-nacional", "severidade": "INFO", "descricao": "Apuração de IBS/CBS por fora do DAS (Art. 41 §1º LC 214/2025): transferência integral de crédito B2B."},
    {"codigo": "VSN-015", "modulo": "simples-nacional", "severidade": "ALERTA", "descricao": "Impedimento de sublimite ativo (> R$ 3,6 milhões): IBS/CBS calculados no Regime Regular."},
    {"codigo": "VSN-018", "modulo": "simples-nacional", "severidade": "INFO", "descricao": "Fator R >= 28%: reenquadramento automático do Anexo V para o Anexo III (LC 123/2006)."},
    {"codigo": "VSN-019", "modulo": "simples-nacional", "severidade": "INFO", "descricao": "Fator R < 28%: mantida tributação pelo Anexo V."},
    {"codigo": "VSN-022", "modulo": "simples-nacional", "severidade": "INFO", "descricao": "Alíquota efetiva do anexo ausente em aliquotasEfetivas; utilizada alíquota de referência da tabela progressiva."},
    {"codigo": "VSN-025", "modulo": "simples-nacional", "severidade": "INFO", "descricao": "Regime de Caixa (regApTribSN=2): tributação vinculada ao recebimento financeiro."},
    {"codigo": "VSN-030", "modulo": "simples-nacional", "severidade": "INFO", "descricao": "Item sem NCM/NBS/CNAE informado; aplicado enquadramento padrão do anexo."},
    {"codigo": "VSN-035", "modulo": "simples-nacional", "severidade": "ERRO", "descricao": "Valor de operação negativo ou inválido no item do Simples Nacional."},
    {"codigo": "VSN-040", "modulo": "simples-nacional", "severidade": "INFO", "descricao": "Recolhimento unificado no DAS: crédito de IBS/CBS transferível limitado ao montante efetivamente pago no DAS (Art. 41 §2º LC 214/2025)."},
    {"codigo": "XML-001", "modulo": "xml", "severidade": "ERRO", "descricao": "XML malformado (erro de sintaxe lxml com linha e coluna)."},
    {"codigo": "XML-002", "modulo": "xml", "severidade": "ERRO", "descricao": "Grupo tributário obrigatório (<IBSCBS>, <IS> ou <infNFSe>) ausente no XML."},
    {"codigo": "XML-003", "modulo": "xml", "severidade": "ERRO", "descricao": "Elemento obrigatório ausente dentro de <IBSCBS> ou <gIBSCBS>."},
    {"codigo": "XML-004", "modulo": "xml", "severidade": "ERRO", "descricao": "Formato inválido de CST (3 dígitos) ou cClassTrib (6 dígitos)."},
    {"codigo": "XML-005", "modulo": "xml", "severidade": "ERRO", "descricao": "Valor numérico inválido ou negativo em tag monetária/alíquota."},
    {"codigo": "XML-006", "modulo": "xml", "severidade": "ERRO", "descricao": "Elemento obrigatório ausente dentro do grupo <IS>."},
]

# Fast indexed lookup dictionaries
NCM_BY_CODE: dict[str, dict[str, Any]] = {item["codigo"]: item for item in NCM_CATALOG}
NBS_BY_CODE: dict[str, dict[str, Any]] = {item["codigo"]: item for item in NBS_CATALOG}
CST_BY_CODE: dict[str, dict[str, Any]] = {item["codigo"]: item for item in CST_CATALOG}
CCLASSTRIB_BY_CODE: dict[str, dict[str, Any]] = {item["codigo"]: item for item in CCLASSTRIB_CATALOG}
UF_BY_CODE: dict[str, dict[str, Any]] = {item["uf"]: item for item in UF_ALIQUOTAS_REFERENCIA}
ANEXO_BY_CODE: dict[str, dict[str, Any]] = {item["anexo"]: item for item in ATIVIDADES_SIMPLES_CATALOG}

VALID_DADOS_ABERTOS_RESOURCES = frozenset(
    {
        "ncm",
        "nbs",
        "cst",
        "cclasstrib",
        "aliquotas",
        "atividades-simples",
        "fundamentacoes",
        "erros",
    }
)


def get_nominal_rates(ano: int, uf: str) -> tuple[float, float, float]:
    """Return nominal (cbs, ibsUf, ibsMun) percentage rates for a given year and UF."""
    clamped_year = max(2026, min(2033, ano))
    base = TRANSICAO_ALIQUOTAS[clamped_year]
    if clamped_year <= 2028:
        return base["cbs"], base["ibsUf"], base["ibsMun"]

    uf_info = UF_BY_CODE.get(uf.upper())
    if not uf_info:
        return base["cbs"], base["ibsUf"], base["ibsMun"]

    # Scale UF/Municipio reference rates linearly from 2029 (10%) .. 2032 (40%) .. 2033 (100%)
    factor_map = {2029: 0.10, 2030: 0.20, 2031: 0.30, 2032: 0.40, 2033: 1.00}
    factor = factor_map[clamped_year]
    return (
        round(uf_info["cbsPlena"], 4),
        round(uf_info["ibsUfPlena"] * factor, 4),
        round(uf_info["ibsMunPlena"] * factor, 4),
    )


def query_dados_abertos(recurso: str, params: dict[str, str | None] | None = None) -> DadosAbertosResponse:
    """Filter and return curated Dados Abertos tables."""
    params = params or {}
    q = (params.get("q") or "").strip().lower()
    codigo = (params.get("codigo") or "").strip().upper()

    if recurso == "ncm":
        items = list(NCM_CATALOG)
        if codigo:
            items = [i for i in items if i["codigo"] == codigo.replace(".", "")]
        if q:
            items = [
                i for i in items
                if q in i["codigo"].lower() or q in i["descricao"].lower() or q in i["anexoLC214"].lower()
            ]
    elif recurso == "nbs":
        items = list(NBS_CATALOG)
        if codigo:
            items = [i for i in items if i["codigo"] == codigo.replace(".", "")]
        if q:
            items = [
                i for i in items
                if q in i["codigo"].lower() or q in i["descricao"].lower() or q in i["anexoLC214"].lower()
            ]
    elif recurso == "cst":
        items = list(CST_CATALOG)
        if codigo:
            items = [i for i in items if i["codigo"] == codigo]
        if q:
            items = [i for i in items if q in i["codigo"].lower() or q in i["descricao"].lower()]
    elif recurso == "cclasstrib":
        items = list(CCLASSTRIB_CATALOG)
        cst_filter = (params.get("cst") or "").strip()
        if cst_filter:
            items = [i for i in items if i["cst"] == cst_filter]
        if codigo:
            items = [i for i in items if i["codigo"] == codigo]
        if q:
            items = [
                i for i in items
                if q in i["codigo"].lower() or q in i["descricao"].lower() or q in i["fundamentacao"].lower()
            ]
    elif recurso == "aliquotas":
        ano_filter = (params.get("ano") or "").strip()
        uf_filter = (params.get("uf") or "").strip().upper()
        transicao = list(TRANSICAO_ALIQUOTAS.values())
        if ano_filter.isdigit():
            transicao = [t for t in transicao if t["ano"] == int(ano_filter)]
        ufs = list(UF_ALIQUOTAS_REFERENCIA)
        if uf_filter:
            ufs = [u for u in ufs if u["uf"] == uf_filter]
        items = [
            {"tipo": "cronograma_transicao", **t} for t in transicao
        ] + [
            {"tipo": "referencia_uf", **u} for u in ufs
        ]
    elif recurso == "atividades-simples":
        anexo_filter = (params.get("anexo") or "").strip().upper()
        items = list(ATIVIDADES_SIMPLES_CATALOG)
        if anexo_filter:
            items = [i for i in items if i["anexo"] == anexo_filter]
        if q:
            items = [i for i in items if q in i["nome"].lower() or q in i["anexo"].lower()]
    elif recurso == "fundamentacoes":
        items = list(FUNDAMENTACOES_CATALOG)
        if codigo:
            items = [i for i in items if i["codigo"] == codigo]
        if q:
            items = [
                i for i in items
                if q in i["tema"].lower() or q in i["norma"].lower() or q in i["resumo"].lower() or q in i["dispositivo"].lower()
            ]
    elif recurso == "erros":
        prefixo = (params.get("prefixo") or "").strip().upper()
        items = list(ERROS_CATALOG)
        if codigo:
            items = [i for i in items if i["codigo"] == codigo]
        if prefixo:
            items = [i for i in items if i["codigo"].startswith(prefixo)]
        if q:
            items = [i for i in items if q in i["codigo"].lower() or q in i["descricao"].lower()]
    else:
        raise KeyError(f"Recurso de Dados Abertos desconhecido: {recurso}")

    return DadosAbertosResponse(recurso=recurso, total=len(items), itens=items)

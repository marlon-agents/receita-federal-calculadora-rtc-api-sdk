"""Exact Receita Federal Tax Reform (LC 214/2025 & NT 2026.005) Pydantic v2 contracts."""

from __future__ import annotations

from typing import Any, Literal
from uuid import uuid4

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator


class RFBBaseModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")


# ---------------------------------------------------------------------------
# Diagnostics & Shared Models
# ---------------------------------------------------------------------------


class DiagnosticoErro(RFBBaseModel):
    codigo: str = Field(..., description="Código de diagnóstico oficial (ex: REG-011, VSN-018, XML-001)")
    severidade: Literal["ERRO", "ALERTA", "INFO"] = Field(default="ERRO")
    mensagem: str
    campo: str | None = None
    fundamentacao: str | None = None


# ---------------------------------------------------------------------------
# 1. Regime Geral (calculadora-rtc-regime-regular)
# ---------------------------------------------------------------------------


class ImpostoSeletivoInput(RFBBaseModel):
    cst: str = Field(default="000", description="CST do Imposto Seletivo")
    cClassTrib: str = Field(default="000001", description="Código de classificação tributária do IS")
    baseCalculo: float | None = Field(default=None, ge=0, description="Base de cálculo do IS (padrão: base do item)")
    quantidade: float | None = Field(default=None, ge=0, description="Quantidade tributável ad rem")
    unidade: str | None = Field(default=None, description="Unidade tributável (ex: L, UN, KG)")
    aliquotaAdValorem: float | None = Field(default=None, ge=0, le=500, description="Alíquota ad valorem do IS (%)")
    aliquotaEspecifica: float | None = Field(default=None, ge=0, description="Alíquota específica ad rem (R$/unidade)")


class AliquotasNominaisInput(RFBBaseModel):
    cbs: float | None = Field(default=None, ge=0, le=100, description="Alíquota nominal da CBS (%)")
    ibsUf: float | None = Field(default=None, ge=0, le=100, description="Alíquota nominal do IBS Estadual (%)")
    ibsMun: float | None = Field(default=None, ge=0, le=100, description="Alíquota nominal do IBS Municipal (%)")


class RegimeGeralItem(RFBBaseModel):
    numero: int = Field(..., ge=1, description="Número sequencial do item (nObj)")
    ncm: str | None = Field(default=None, description="Código NCM de 8 dígitos (bens)")
    nbs: str | None = Field(default=None, description="Código NBS de 9 dígitos (serviços)")
    cst: str = Field(..., description="CST IBS/CBS de 3 dígitos (ex: 000, 200, 410)")
    cClassTrib: str = Field(..., description="Código cClassTrib de 6 dígitos (ex: 000001, 200003, 200028)")
    baseCalculo: float = Field(..., description="Valor base da operação")
    quantidade: float = Field(default=1.0, ge=0)
    unidade: str = Field(default="UN")
    impostoSeletivo: ImpostoSeletivoInput | None = None
    aliquotasNominais: AliquotasNominaisInput | None = None

    @field_validator("ncm", "nbs", mode="before")
    @classmethod
    def _clean_digits(cls, value: Any) -> str | None:
        if value is None:
            return None
        cleaned = str(value).strip().replace(".", "").replace("-", "")
        return cleaned or None


class RegimeGeralRequest(RFBBaseModel):
    id: str = Field(default_factory=lambda: f"rtc-{uuid4().hex[:12]}")
    versao: str = Field(default="2026.005")
    dhFatoGerador: str = Field(default="2026-06-15T10:00:00-03:00")
    municipio: int | str = Field(default=3550308, description="Código IBGE do município (7 dígitos)")
    uf: str = Field(default="SP", min_length=2, max_length=2)
    itens: list[RegimeGeralItem] = Field(..., min_length=1)

    @field_validator("uf")
    @classmethod
    def _upper_uf(cls, value: str) -> str:
        return value.strip().upper()


class GrupoIBSUF(RFBBaseModel):
    pIBSUF: float
    pRedAliq: float = 0.0
    pAliqEfet: float
    vIBSUF: float
    memoriaCalculo: str


class GrupoIBSMun(RFBBaseModel):
    pIBSMun: float
    pRedAliq: float = 0.0
    pAliqEfet: float
    vIBSMun: float
    memoriaCalculo: str


class GrupoCBS(RFBBaseModel):
    pCBS: float
    pRedAliq: float = 0.0
    pAliqEfet: float
    vCBS: float
    memoriaCalculo: str


class GrupoIBSCBS(RFBBaseModel):
    vBC: float
    gIBSUF: GrupoIBSUF
    gIBSMun: GrupoIBSMun
    gCBS: GrupoCBS
    vIBS: float
    vTotalIBSCBS: float


class GrupoIS(RFBBaseModel):
    CSTIS: str = "000"
    cClassTribIS: str = "000001"
    vBCIS: float
    pIS: float
    pISEspec: float = 0.0
    uTrib: str = "UN"
    qTrib: float = 1.0
    vIS: float
    memoriaCalculo: str


class TribCalc(RFBBaseModel):
    CST: str
    cClassTrib: str
    vBC: float
    gIBSCBS: GrupoIBSCBS
    gIS: GrupoIS | None = None
    reducaoAliquota: float = 0.0
    fundamentacaoLegal: str
    memoriaCalculo: list[str] = Field(default_factory=list)


class ObjetoTributario(RFBBaseModel):
    nObj: int
    estadoItem: Literal["VALIDO", "INCONSISTENCIA_ENTRADA", "ERRO_CALCULO", "ISENTO", "IMUNE"]
    tribCalc: TribCalc | None = None
    erros: list[DiagnosticoErro] = Field(default_factory=list)


class RegimeGeralTotal(RFBBaseModel):
    vBC: float = 0.0
    vCBS: float = 0.0
    vIBSUF: float = 0.0
    vIBSMun: float = 0.0
    vIBS: float = 0.0
    vIS: float = 0.0
    vTotalTributos: float = 0.0
    itensValidos: int = 0
    itensComInconsistencia: int = 0


class RegimeGeralResponse(RFBBaseModel):
    id: str
    versao: str
    dhFatoGerador: str
    municipio: str
    uf: str
    objetos: list[ObjetoTributario]
    total: RegimeGeralTotal


class ObservabilidadeMeta(RFBBaseModel):
    protocolo: str
    timestampProcessamento: str
    motor: str
    versaoRegras: str = "LC 214/2025 + NT 2026.005"
    itensProcessados: int
    itensValidos: int
    itensComInconsistencia: int
    alertas: list[str] = Field(default_factory=list)
    memoriaConsolidada: list[str] = Field(default_factory=list)


class RegimeGeralObservabilidadeResponse(RegimeGeralResponse):
    observabilidade: ObservabilidadeMeta


# ---------------------------------------------------------------------------
# 2. Simples Nacional (calculadora-rtc-simples-nacional)
# ---------------------------------------------------------------------------


class SimplesNacionalItem(RFBBaseModel):
    numero: int = Field(..., ge=1)
    ncm: str | None = None
    nbs: str | None = None
    cnae: str | None = None
    cfop: str | None = None
    cst: str = "000"
    cClassTrib: str = "000001"
    valorOperacao: float = Field(
        ...,
        validation_alias=AliasChoices("valorOperacao", "baseCalculo", "vOperacao"),
    )
    anexo: Literal["I", "II", "III", "IV", "V"] | None = None
    aliquotaEfetivaSN: float | None = Field(default=None, ge=0, le=100)


class SimplesNacionalObservabilidadeRequest(RFBBaseModel):
    id: str = Field(default_factory=lambda: f"sn-{uuid4().hex[:12]}")
    versao: str = Field(default="2026.005")
    data: str = Field(default="2026-06-15")
    tpDoc: int = Field(default=55, description="Tipo de documento: 55=NF-e, 65=NFC-e, 57=CT-e, 91=NFS-e")
    CRT: int = Field(default=1, ge=1, le=4, description="1=Simples Nacional, 2=Excesso sublimite, 3=Normal, 4=MEI")
    tpRegimeIBSCBS: int = Field(default=1, ge=1, le=2, description="1=No DAS, 2=Por fora (Regime Regular)")
    tpEnteGov: int | None = Field(default=None, ge=1, le=4, description="1=União, 2=Estado, 3=DF, 4=Município")
    rbt12: float = Field(default=360000.0, ge=0, description="Receita Bruta acumulada 12 meses")
    folha12: float | None = Field(default=None, ge=0, description="Folha salarial 12 meses (para Fator R)")
    anexo: Literal["I", "II", "III", "IV", "V"] = Field(default="III")
    itens: list[SimplesNacionalItem] = Field(..., min_length=1)


class SimplesObjetoResult(RFBBaseModel):
    nObj: int
    estadoItem: Literal["VALIDO", "ALERTA", "INCONSISTENCIA_ENTRADA"]
    anexoAplicado: str
    valorOperacao: float
    aliquotaEfetivaDAS: float
    vDAS: float
    vCBS: float
    vIBSUF: float
    vIBSMun: float
    vIBS: float
    vTotalTributos: float
    vCreditoTransferivel: float
    memoriaCalculo: list[str] = Field(default_factory=list)
    diagnosticos: list[DiagnosticoErro] = Field(default_factory=list)


class SimplesNacionalTotal(RFBBaseModel):
    vOperacao: float = 0.0
    vDAS: float = 0.0
    vCBS: float = 0.0
    vIBSUF: float = 0.0
    vIBSMun: float = 0.0
    vIBS: float = 0.0
    vTotalTributos: float = 0.0
    vCreditoTransferivel: float = 0.0


class SimplesNacionalObservabilidadeResponse(RFBBaseModel):
    id: str
    versao: str
    data: str
    tpDoc: int
    CRT: int
    tpRegimeIBSCBS: int
    tpEnteGov: int | None = None
    regimeAplicado: str
    aliquotaEfetivaDAS: float
    fatorR: float | None = None
    objetos: list[SimplesObjetoResult]
    total: SimplesNacionalTotal
    diagnosticos: list[DiagnosticoErro] = Field(default_factory=list)


class AliquotasEfetivasSN(RFBBaseModel):
    fatorR: float | None = Field(default=None, ge=0, description="Fator R (0.28 ou 28.0 para 28%)")
    impedimentoSublimite: bool = Field(default=False)
    anexoI: float | None = Field(default=None, ge=0, le=100)
    anexoII: float | None = Field(default=None, ge=0, le=100)
    anexoIII: float | None = Field(default=None, ge=0, le=100)
    anexoIV: float | None = Field(default=None, ge=0, le=100)
    anexoV: float | None = Field(default=None, ge=0, le=100)


class SimplesNaoAssistidoItem(RFBBaseModel):
    numero: int = Field(default=1, ge=1)
    valorOperacao: float = Field(
        ...,
        validation_alias=AliasChoices("valorOperacao", "baseCalculo", "vOperacao"),
    )
    anexo: Literal["I", "II", "III", "IV", "V"] = Field(default="V")
    ncm: str | None = None
    nbs: str | None = None
    cClassTrib: str = "000001"


class SimplesNacionalNaoAssistidoRequest(RFBBaseModel):
    id: str = Field(default_factory=lambda: f"sn-na-{uuid4().hex[:12]}")
    versao: str = Field(default="2026.005")
    data: str = Field(default="2026-06-15")
    tpDoc: int = Field(default=91, description="91 = NFS-e / Cálculo Não-Assistido")
    opSimpNac: int = Field(default=3, ge=1, le=3, description="1=Não optante, 2=MEI, 3=ME/EPP Simples Nacional")
    regApIBSCBSSN: int = Field(default=1, ge=1, le=2, description="1=Apuração no DAS, 2=Apuração pelo Regime Regular")
    regApTribSN: int = Field(default=1, ge=1, le=2, description="1=Competência, 2=Caixa")
    aliquotasEfetivas: AliquotasEfetivasSN = Field(default_factory=AliquotasEfetivasSN)
    valorOperacao: float | None = Field(default=None, ge=0)
    anexoPadrao: Literal["I", "II", "III", "IV", "V"] = Field(default="V")
    itens: list[SimplesNaoAssistidoItem] | None = None


class SimplesNaoAssistidoTributos(RFBBaseModel):
    vBase: float
    vDAS: float
    vCBS: float
    vIBSUF: float
    vIBSMun: float
    vIBS: float
    vTotalTributos: float
    vCreditoTransferivel: float


class SimplesNacionalNaoAssistidoResponse(RFBBaseModel):
    id: str
    versao: str
    data: str
    tpDoc: int
    opSimpNac: int
    regApIBSCBSSN: int
    regApTribSN: int
    fatorRNormalizado: float | None = None
    elegivelAnexoIII: bool = False
    impedimentoSublimite: bool = False
    anexoAplicado: str
    aliquotaAplicada: float
    tributos: SimplesNaoAssistidoTributos
    objetos: list[SimplesObjetoResult] = Field(default_factory=list)
    memoriaCalculo: list[str] = Field(default_factory=list)
    diagnosticos: list[DiagnosticoErro] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# 3. Comparador de Regimes
# ---------------------------------------------------------------------------


class CompararRegimesRequest(RFBBaseModel):
    id: str = Field(default_factory=lambda: f"cmp-{uuid4().hex[:12]}")
    dhFatoGerador: str = Field(default="2026-06-15T10:00:00-03:00")
    municipio: int | str = Field(default=3550308)
    uf: str = Field(default="SP", min_length=2, max_length=2)
    rbt12: float = Field(default=360000.0, ge=0)
    folha12: float | None = Field(default=None, ge=0)
    fatorR: float | None = Field(default=None, ge=0)
    anexo: Literal["I", "II", "III", "IV", "V"] = Field(default="III")
    impedimentoSublimite: bool = Field(default=False)
    aliquotaEfetivaDAS: float | None = Field(default=None, ge=0, le=100)
    itens: list[RegimeGeralItem] = Field(..., min_length=1)


class ComparativoResumo(RFBBaseModel):
    totalRegimeGeral: float
    totalSimplesDAS: float
    totalSimplesPorFora: float
    regimeMaisEconomico: Literal["REGIME_GERAL", "SIMPLES_DAS", "SIMPLES_POR_FORA"]
    economiaAbsoluta: float
    economiaPercentual: float
    creditoB2BRegimeGeral: float
    creditoB2BSimplesDAS: float
    creditoB2BSimplesPorFora: float
    recomendacao: str


class CompararRegimesResponse(RFBBaseModel):
    id: str
    regimeGeral: RegimeGeralResponse
    simplesNacionalDAS: SimplesNacionalObservabilidadeResponse
    simplesNacionalPorFora: SimplesNacionalObservabilidadeResponse
    comparativo: ComparativoResumo


# ---------------------------------------------------------------------------
# 4. Base de Cálculo Unificada (2026 - 2033+)
# ---------------------------------------------------------------------------


class BaseUnificadaRequest(RFBBaseModel):
    anoFatoGerador: int = Field(..., ge=2026, le=2100)
    tipoDocumento: Literal[55, 65] = Field(default=55, description="55=NF-e, 65=NFC-e")
    natureza: Literal["bem", "servico"] = Field(default="bem")
    vProd: float = Field(..., ge=0)
    vFrete: float = Field(default=0.0, ge=0)
    vSeg: float = Field(default=0.0, ge=0)
    vOutro: float = Field(default=0.0, ge=0)
    vDesc: float = Field(default=0.0, ge=0)
    vIS: float = Field(default=0.0, ge=0)
    vPIS: float = Field(default=0.0, ge=0)
    vCOFINS: float = Field(default=0.0, ge=0)
    vICMS: float = Field(default=0.0, ge=0)
    vFCP: float = Field(default=0.0, ge=0)


class BaseUnificadaDeducoes(RFBBaseModel):
    vPIS: float = 0.0
    vCOFINS: float = 0.0
    vICMS: float = 0.0
    vFCP: float = 0.0
    totalDeducoes: float = 0.0


class BaseUnificadaResponse(RFBBaseModel):
    anoFatoGerador: int
    tipoDocumento: int
    natureza: str
    valorBrutoOperacao: float
    baseRG: float
    baseIS: float
    baseSN: float
    deducoesAplicadas: BaseUnificadaDeducoes
    avisos: list[str] = Field(default_factory=list)
    memoriaCalculo: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# 5. XML Generate & Validate (NT 2026.005)
# ---------------------------------------------------------------------------


class XmlGenerateRequest(RFBBaseModel):
    tipo: Literal["nfe", "nfce", "nfse"] = Field(default="nfe")
    subtipo: Literal["grupo", "nota"] = Field(default="grupo")
    calculo: RegimeGeralResponse | None = None
    operacao: RegimeGeralRequest | None = None


class XmlGenerateResponse(RFBBaseModel):
    tipo: str
    subtipo: str
    valido: bool = True
    gruposGerados: list[str] = Field(default_factory=list)
    xml: str


class XmlValidateRequest(RFBBaseModel):
    xml: str
    tipo: Literal["nfe", "nfce", "nfse"] = Field(default="nfe")
    subtipo: Literal["grupo", "nota"] = Field(default="grupo")


class XmlValidationErrorItem(RFBBaseModel):
    codigo: str
    mensagem: str
    linha: int | None = None
    coluna: int | None = None


# ---------------------------------------------------------------------------
# 6. Health & Dados Abertos
# ---------------------------------------------------------------------------


class ServiceProbeStatus(RFBBaseModel):
    name: str
    url: str
    reachable: bool
    latencyMs: float | None = None
    detail: str | None = None


class HealthResponse(RFBBaseModel):
    status: Literal["ok", "degraded"]
    version: str
    configuredMode: Literal["auto", "live", "sandbox"]
    effectiveMode: Literal["live", "sandbox"]
    authEnabled: bool
    cacheSize: int
    cacheTtlSeconds: int
    services: list[ServiceProbeStatus]


class DadosAbertosResponse(RFBBaseModel):
    recurso: str
    total: int
    versaoTabela: str = "2026.005"
    fonte: str = "LC 214/2025 & NT 2026.005"
    itens: list[dict[str, Any]]

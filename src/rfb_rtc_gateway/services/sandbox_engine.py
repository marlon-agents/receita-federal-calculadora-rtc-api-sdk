"""Deterministic LC 214/2025 & NT 2026.005 Sandbox Calculation Engine.

Implements exact Receita Federal contracts for:
- Regime Geral (IBS, CBS, Imposto Seletivo, reduções -100%/-60%, REG-011)
- Simples Nacional (Observabilidade + Não-Assistido, Anexos I..V, Fator R, VSN-001..VSN-040)
- Comparador de Regimes (Regime Geral vs Simples DAS vs Simples por fora)
- Base de Cálculo Unificada (vigência 2026, 2027-2032 e 2033+)
- XML NT 2026.005 (<IBSCBS>/<IS>) & DANFSe PDF
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from uuid import uuid4

from rfb_rtc_gateway.schemas.rfb_contracts import (
    BaseUnificadaDeducoes,
    BaseUnificadaRequest,
    BaseUnificadaResponse,
    CompararRegimesRequest,
    CompararRegimesResponse,
    ComparativoResumo,
    DadosAbertosResponse,
    DiagnosticoErro,
    GrupoCBS,
    GrupoIBSCBS,
    GrupoIBSMun,
    GrupoIBSUF,
    GrupoIS,
    ObjetoTributario,
    ObservabilidadeMeta,
    RegimeGeralItem,
    RegimeGeralObservabilidadeResponse,
    RegimeGeralRequest,
    RegimeGeralResponse,
    RegimeGeralTotal,
    SimplesNacionalItem,
    SimplesNacionalNaoAssistidoRequest,
    SimplesNacionalNaoAssistidoResponse,
    SimplesNacionalObservabilidadeRequest,
    SimplesNacionalObservabilidadeResponse,
    SimplesNacionalTotal,
    SimplesNaoAssistidoItem,
    SimplesNaoAssistidoTributos,
    SimplesObjetoResult,
    TribCalc,
    XmlGenerateRequest,
    XmlGenerateResponse,
    XmlValidationErrorItem,
)
from rfb_rtc_gateway.services.dados_abertos import (
    ANEXO_BY_CODE,
    CCLASSTRIB_BY_CODE,
    CST_BY_CODE,
    NBS_BY_CODE,
    NCM_BY_CODE,
    get_nominal_rates,
    query_dados_abertos,
)
from rfb_rtc_gateway.services.danfse_pdf import generate_danfse_pdf
from rfb_rtc_gateway.services.xml_service import generate_xml, validate_xml


def _dec(val: float | int | str) -> Decimal:
    return Decimal(str(val))


def _r2(val: Decimal | float) -> float:
    return float(_dec(val).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _r4(val: Decimal | float) -> float:
    return float(_dec(val).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


def _extract_year(date_str: str) -> int:
    try:
        year = int(date_str.strip()[:4])
        if 2020 <= year <= 2100:
            return year
    except (ValueError, IndexError):
        pass
    return 2026


def _calc_effective_das_rate(anexo: str, rbt12: float) -> float:
    """Calculate progressive Simples Nacional effective rate from LC 123/2006 tables."""
    table = ANEXO_BY_CODE.get(anexo, ANEXO_BY_CODE["III"])
    faixas = table["faixas"]
    chosen = faixas[-1]
    for faixa in faixas:
        if rbt12 <= faixa["rbt12Ate"]:
            chosen = faixa
            break
    if rbt12 <= 0:
        return float(chosen["aliquotaNominal"])
    eff = ((_dec(rbt12) * _dec(chosen["aliquotaNominal"]) / Decimal("100")) - _dec(chosen["parcelaDeduzir"])) / _dec(rbt12) * Decimal("100")
    return _r4(max(Decimal("0"), eff))


class SandboxEngine:
    """Pure Python deterministic engine faithful to LC 214/2025 and NT 2026.005."""

    def calcular_regime_geral(self, req: RegimeGeralRequest) -> RegimeGeralResponse:
        ano = _extract_year(req.dhFatoGerador)
        default_cbs, default_ibs_uf, default_ibs_mun = get_nominal_rates(ano, req.uf)

        objetos: list[ObjetoTributario] = []
        tot_vbc = Decimal("0")
        tot_vcbs = Decimal("0")
        tot_vibs_uf = Decimal("0")
        tot_vibs_mun = Decimal("0")
        tot_vis = Decimal("0")
        valid_count = 0
        inconsistent_count = 0

        for item in req.itens:
            obj = self._calcular_item_regime_geral(
                item=item,
                ano=ano,
                default_cbs=default_cbs,
                default_ibs_uf=default_ibs_uf,
                default_ibs_mun=default_ibs_mun,
            )
            objetos.append(obj)
            if obj.estadoItem == "VALIDO" and obj.tribCalc is not None:
                valid_count += 1
                tot_vbc += _dec(obj.tribCalc.vBC)
                tot_vcbs += _dec(obj.tribCalc.gIBSCBS.gCBS.vCBS)
                tot_vibs_uf += _dec(obj.tribCalc.gIBSCBS.gIBSUF.vIBSUF)
                tot_vibs_mun += _dec(obj.tribCalc.gIBSCBS.gIBSMun.vIBSMun)
                if obj.tribCalc.gIS is not None:
                    tot_vis += _dec(obj.tribCalc.gIS.vIS)
            else:
                inconsistent_count += 1

        tot_vibs = tot_vibs_uf + tot_vibs_mun
        tot_geral = tot_vcbs + tot_vibs + tot_vis

        return RegimeGeralResponse(
            id=req.id,
            versao=req.versao,
            dhFatoGerador=req.dhFatoGerador,
            municipio=str(req.municipio),
            uf=req.uf,
            objetos=objetos,
            total=RegimeGeralTotal(
                vBC=_r2(tot_vbc),
                vCBS=_r2(tot_vcbs),
                vIBSUF=_r2(tot_vibs_uf),
                vIBSMun=_r2(tot_vibs_mun),
                vIBS=_r2(tot_vibs),
                vIS=_r2(tot_vis),
                vTotalTributos=_r2(tot_geral),
                itensValidos=valid_count,
                itensComInconsistencia=inconsistent_count,
            ),
        )

    def _calcular_item_regime_geral(
        self,
        item: RegimeGeralItem,
        ano: int,
        default_cbs: float,
        default_ibs_uf: float,
        default_ibs_mun: float,
    ) -> ObjetoTributario:
        erros: list[DiagnosticoErro] = []

        # Structural validations
        if item.baseCalculo < 0:
            erros.append(
                DiagnosticoErro(
                    codigo="REG-002",
                    severidade="ERRO",
                    mensagem=f"Base de cálculo negativa ({item.baseCalculo}) não permitida.",
                    campo="baseCalculo",
                    fundamentacao="NT 2026.005 - Regra REG-002",
                )
            )

        if not item.ncm and not item.nbs:
            erros.append(
                DiagnosticoErro(
                    codigo="REG-001",
                    severidade="ERRO",
                    mensagem="Item deve informar ao menos um código NCM (bem) ou NBS (serviço).",
                    campo="ncm",
                    fundamentacao="NT 2026.005 - Regra REG-001",
                )
            )

        cst_info = CST_BY_CODE.get(item.cst)
        cclass_info = CCLASSTRIB_BY_CODE.get(item.cClassTrib)

        if cst_info is None or cclass_info is None:
            erros.append(
                DiagnosticoErro(
                    codigo="REG-008",
                    severidade="ERRO",
                    mensagem=f"CST '{item.cst}' ou cClassTrib '{item.cClassTrib}' não reconhecido na tabela NT 2026.005.",
                    campo="cClassTrib",
                    fundamentacao="NT 2026.005 - Tabela CST/cClassTrib",
                )
            )
        else:
            expected_cst = cclass_info["cst"]
            if item.cst != expected_cst and not (item.cst == "010" and expected_cst == "000"):
                erros.append(
                    DiagnosticoErro(
                        codigo="REG-005",
                        severidade="ERRO",
                        mensagem=(
                            f"CST '{item.cst}' incompatível com cClassTrib '{item.cClassTrib}' "
                            f"(CST esperado: '{expected_cst}')."
                        ),
                        campo="cst",
                        fundamentacao="NT 2026.005 - Regra REG-005",
                    )
                )

            # REG-011: NCM/NBS vs cClassTrib compatibility check
            ncm_permitidos: list[str] = cclass_info.get("ncmPermitidos", [])
            nbs_permitidos: list[str] = cclass_info.get("nbsPermitidos", [])
            ncm_incompativeis: list[str] = cclass_info.get("ncmIncompativeis", [])

            if item.ncm:
                incompatible_ncm = item.ncm in ncm_incompativeis or (
                    bool(ncm_permitidos) and item.ncm not in ncm_permitidos
                )
                if incompatible_ncm:
                    ncm_meta = NCM_BY_CODE.get(item.ncm)
                    sugestao = (
                        f" (sugestão: cClassTrib '{ncm_meta['cClassTribRecomendado']}' - {ncm_meta['anexoLC214']})"
                        if ncm_meta
                        else ""
                    )
                    erros.append(
                        DiagnosticoErro(
                            codigo="REG-011",
                            severidade="ERRO",
                            mensagem=(
                                f"Incompatibilidade entre NCM '{item.ncm}' e cClassTrib '{item.cClassTrib}': "
                                f"o código NCM não está habilitado para '{cclass_info['descricao']}'{sugestao}."
                            ),
                            campo="cClassTrib",
                            fundamentacao="LC 214/2025 e NT 2026.005 - Regra REG-011",
                        )
                    )

            if item.nbs:
                # Goods-only cClassTrib used with service NBS
                if ncm_permitidos and not nbs_permitidos:
                    erros.append(
                        DiagnosticoErro(
                            codigo="REG-011",
                            severidade="ERRO",
                            mensagem=(
                                f"Incompatibilidade entre NBS '{item.nbs}' e cClassTrib '{item.cClassTrib}': "
                                f"esta classificação aplica-se exclusivamente a bens (NCM)."
                            ),
                            campo="cClassTrib",
                            fundamentacao="LC 214/2025 e NT 2026.005 - Regra REG-011",
                        )
                    )
                elif nbs_permitidos and item.nbs not in nbs_permitidos:
                    nbs_meta = NBS_BY_CODE.get(item.nbs)
                    sugestao = (
                        f" (sugestão: cClassTrib '{nbs_meta['cClassTribRecomendado']}')"
                        if nbs_meta
                        else ""
                    )
                    erros.append(
                        DiagnosticoErro(
                            codigo="REG-011",
                            severidade="ERRO",
                            mensagem=(
                                f"Incompatibilidade entre NBS '{item.nbs}' e cClassTrib '{item.cClassTrib}'{sugestao}."
                            ),
                            campo="cClassTrib",
                            fundamentacao="LC 214/2025 e NT 2026.005 - Regra REG-011",
                        )
                    )

        if erros:
            return ObjetoTributario(
                nObj=item.numero,
                estadoItem="INCONSISTENCIA_ENTRADA",
                tribCalc=None,
                erros=erros,
            )

        assert cclass_info is not None
        assert cst_info is not None

        memoria: list[str] = []
        ncm_meta = NCM_BY_CODE.get(item.ncm or "")
        nbs_meta = NBS_BY_CODE.get(item.nbs or "")

        # 1. Imposto Seletivo (IS) calculation
        g_is: GrupoIS | None = None
        v_is = Decimal("0")
        base_operacao = _dec(item.baseCalculo)

        applies_is = item.impostoSeletivo is not None or bool(ncm_meta and ncm_meta.get("sujeitoIS"))
        if applies_is:
            is_in = item.impostoSeletivo
            base_is = _dec(
                is_in.baseCalculo if (is_in and is_in.baseCalculo is not None) else item.baseCalculo
            )
            default_is_rate = float(ncm_meta["aliquotaISPadrao"]) if ncm_meta else 0.0
            p_is = _dec(
                is_in.aliquotaAdValorem if (is_in and is_in.aliquotaAdValorem is not None) else default_is_rate
            )
            p_is_espec = _dec(is_in.aliquotaEspecifica if (is_in and is_in.aliquotaEspecifica is not None) else 0.0)
            q_trib = _dec(is_in.quantidade if (is_in and is_in.quantidade is not None) else item.quantidade)
            u_trib = (is_in.unidade if (is_in and is_in.unidade) else item.unidade) or "UN"

            v_is_adval = base_is * p_is / Decimal("100")
            v_is_espec = q_trib * p_is_espec
            v_is = _dec(_r2(v_is_adval + v_is_espec))

            mem_is = (
                f"vIS = ({_r2(base_is):.2f} * {_r4(p_is):.4f}%) + ({float(q_trib):.2f} {u_trib} * {_r4(p_is_espec):.4f}) "
                f"= R$ {_r2(v_is):.2f}"
            )
            g_is = GrupoIS(
                CSTIS=is_in.cst if is_in else "000",
                cClassTribIS=is_in.cClassTrib if is_in else "000001",
                vBCIS=_r2(base_is),
                pIS=_r4(p_is),
                pISEspec=_r4(p_is_espec),
                uTrib=u_trib,
                qTrib=float(q_trib),
                vIS=_r2(v_is),
                memoriaCalculo=mem_is,
            )
            v_bc_ibscbs = _dec(_r2(base_is + v_is))
            memoria.append(
                f"Imposto Seletivo (NCM {item.ncm or '-'}): {mem_is}"
            )
            memoria.append(
                f"Composição Base IBS/CBS (LC 214/2025 Art. 12 §1º inc. II): Base IS ({_r2(base_is):.2f}) + vIS ({_r2(v_is):.2f}) = R$ {_r2(v_bc_ibscbs):.2f}"
            )
        else:
            v_bc_ibscbs = _dec(_r2(base_operacao))
            memoria.append(f"Base de cálculo IBS/CBS = R$ {_r2(v_bc_ibscbs):.2f}")

        # 2. Nominal rates (explicit overrides or LC 214/2025 year/UF defaults)
        aliq_in = item.aliquotasNominais
        p_cbs = _dec(aliq_in.cbs if (aliq_in and aliq_in.cbs is not None) else default_cbs)
        p_ibs_uf = _dec(aliq_in.ibsUf if (aliq_in and aliq_in.ibsUf is not None) else default_ibs_uf)
        p_ibs_mun = _dec(aliq_in.ibsMun if (aliq_in and aliq_in.ibsMun is not None) else default_ibs_mun)

        # 3. Reduction percentage
        p_red = _dec(cclass_info["reducaoAliquota"])
        if not cst_info["incideIBSCBS"]:
            p_red = Decimal("100")

        fator_efetivo = Decimal("1") - (p_red / Decimal("100"))
        p_efet_cbs = _dec(_r4(p_cbs * fator_efetivo))
        p_efet_ibs_uf = _dec(_r4(p_ibs_uf * fator_efetivo))
        p_efet_ibs_mun = _dec(_r4(p_ibs_mun * fator_efetivo))

        v_cbs = _dec(_r2(v_bc_ibscbs * p_efet_cbs / Decimal("100")))
        v_ibs_uf = _dec(_r2(v_bc_ibscbs * p_efet_ibs_uf / Decimal("100")))
        v_ibs_mun = _dec(_r2(v_bc_ibscbs * p_efet_ibs_mun / Decimal("100")))
        v_ibs = _dec(_r2(v_ibs_uf + v_ibs_mun))
        v_tot_ibscbs = _dec(_r2(v_cbs + v_ibs))

        mem_cbs = (
            f"pAliqEfet CBS = {_r4(p_cbs):.4f}% * (1 - {_r2(p_red):.2f}%) = {_r4(p_efet_cbs):.4f}%; "
            f"vCBS = {_r2(v_bc_ibscbs):.2f} * {_r4(p_efet_cbs):.4f}% = R$ {_r2(v_cbs):.2f}"
        )
        mem_uf = (
            f"pAliqEfet IBS UF = {_r4(p_ibs_uf):.4f}% * (1 - {_r2(p_red):.2f}%) = {_r4(p_efet_ibs_uf):.4f}%; "
            f"vIBSUF = {_r2(v_bc_ibscbs):.2f} * {_r4(p_efet_ibs_uf):.4f}% = R$ {_r2(v_ibs_uf):.2f}"
        )
        mem_mun = (
            f"pAliqEfet IBS Mun = {_r4(p_ibs_mun):.4f}% * (1 - {_r2(p_red):.2f}%) = {_r4(p_efet_ibs_mun):.4f}%; "
            f"vIBSMun = {_r2(v_bc_ibscbs):.2f} * {_r4(p_efet_ibs_mun):.4f}% = R$ {_r2(v_ibs_mun):.2f}"
        )

        memoria.append(
            f"Classificação CST {item.cst} / cClassTrib {item.cClassTrib} (ano {ano}): redução de {_r2(p_red):.2f}% — {cclass_info['descricao']}"
        )
        memoria.extend([mem_cbs, mem_uf, mem_mun])
        if nbs_meta:
            memoria.append(f"Serviço NBS {item.nbs}: {nbs_meta['descricao']}")

        trib_calc = TribCalc(
            CST=item.cst,
            cClassTrib=item.cClassTrib,
            vBC=_r2(v_bc_ibscbs),
            gIBSCBS=GrupoIBSCBS(
                vBC=_r2(v_bc_ibscbs),
                gIBSUF=GrupoIBSUF(
                    pIBSUF=_r4(p_ibs_uf),
                    pRedAliq=_r2(p_red),
                    pAliqEfet=_r4(p_efet_ibs_uf),
                    vIBSUF=_r2(v_ibs_uf),
                    memoriaCalculo=mem_uf,
                ),
                gIBSMun=GrupoIBSMun(
                    pIBSMun=_r4(p_ibs_mun),
                    pRedAliq=_r2(p_red),
                    pAliqEfet=_r4(p_efet_ibs_mun),
                    vIBSMun=_r2(v_ibs_mun),
                    memoriaCalculo=mem_mun,
                ),
                gCBS=GrupoCBS(
                    pCBS=_r4(p_cbs),
                    pRedAliq=_r2(p_red),
                    pAliqEfet=_r4(p_efet_cbs),
                    vCBS=_r2(v_cbs),
                    memoriaCalculo=mem_cbs,
                ),
                vIBS=_r2(v_ibs),
                vTotalIBSCBS=_r2(v_tot_ibscbs),
            ),
            gIS=g_is,
            reducaoAliquota=_r2(p_red),
            fundamentacaoLegal=cclass_info["fundamentacao"],
            memoriaCalculo=memoria,
        )

        return ObjetoTributario(
            nObj=item.numero,
            estadoItem="VALIDO",
            tribCalc=trib_calc,
            erros=[],
        )

    def observabilidade_regime_geral(
        self, req: RegimeGeralRequest
    ) -> RegimeGeralObservabilidadeResponse:
        calc = self.calcular_regime_geral(req)
        alertas: list[str] = []
        memoria_consolidada: list[str] = []
        for obj in calc.objetos:
            if obj.erros:
                for err in obj.erros:
                    alertas.append(f"Item {obj.nObj} [{err.codigo}]: {err.mensagem}")
            if obj.tribCalc:
                for line in obj.tribCalc.memoriaCalculo:
                    memoria_consolidada.append(f"Item {obj.nObj}: {line}")

        meta = ObservabilidadeMeta(
            protocolo=f"OBS-RG-{uuid4().hex[:10].upper()}",
            timestampProcessamento=datetime.now(timezone.utc).isoformat(),
            motor="sandbox",
            itensProcessados=len(calc.objetos),
            itensValidos=calc.total.itensValidos,
            itensComInconsistencia=calc.total.itensComInconsistencia,
            alertas=alertas,
            memoriaConsolidada=memoria_consolidada,
        )
        return RegimeGeralObservabilidadeResponse(
            **calc.model_dump(),
            observabilidade=meta,
        )

    # -----------------------------------------------------------------------
    # Simples Nacional - Observabilidade
    # -----------------------------------------------------------------------

    def observabilidade_simples_nacional(
        self, req: SimplesNacionalObservabilidadeRequest
    ) -> SimplesNacionalObservabilidadeResponse:
        ano = _extract_year(req.data)
        p_cbs, p_ibs_uf, p_ibs_mun = get_nominal_rates(ano, "SP")
        diagnosticos: list[DiagnosticoErro] = []

        # Fator R calculation
        fator_r: float | None = None
        anexo_base = req.anexo
        if req.folha12 is not None and req.rbt12 > 0:
            fator_r = _r4(_dec(req.folha12) / _dec(req.rbt12))
            if anexo_base == "V" and fator_r >= 0.28:
                anexo_base = "III"
                diagnosticos.append(
                    DiagnosticoErro(
                        codigo="VSN-018",
                        severidade="INFO",
                        mensagem=f"Fator R = {fator_r * 100:.2f}% (>= 28%): atividade reenquadrada do Anexo V para o Anexo III.",
                        campo="folha12",
                        fundamentacao="LC 123/2006, Art. 18 §5º-J",
                    )
                )
            elif anexo_base == "V":
                diagnosticos.append(
                    DiagnosticoErro(
                        codigo="VSN-019",
                        severidade="INFO",
                        mensagem=f"Fator R = {fator_r * 100:.2f}% (< 28%): mantida tributação no Anexo V.",
                        campo="folha12",
                        fundamentacao="LC 123/2006, Art. 18 §5º-M",
                    )
                )

        # CRT / Regime checks
        por_fora = req.tpRegimeIBSCBS == 2
        if req.CRT == 3:
            regime_aplicado = "REGIME_NORMAL_INCOMPATIVEL"
            diagnosticos.append(
                DiagnosticoErro(
                    codigo="VSN-001",
                    severidade="ERRO",
                    mensagem="CRT=3 (Regime Normal) não é elegível para apuração pelo Simples Nacional.",
                    campo="CRT",
                    fundamentacao="LC 123/2006 e NT 2026.005 - VSN-001",
                )
            )
        elif req.CRT == 2:
            por_fora = True
            regime_aplicado = "SUBLIMITE_EXCEDIDO_REGIME_REGULAR"
            diagnosticos.append(
                DiagnosticoErro(
                    codigo="VSN-002",
                    severidade="ALERTA",
                    mensagem="CRT=2 (Excesso de sublimite > R$ 3,6M): IBS/CBS apurados pelo Regime Regular (por fora do DAS).",
                    campo="CRT",
                    fundamentacao="LC 123/2006 Art. 19; LC 214/2025 Art. 41 - VSN-002",
                )
            )
        elif req.CRT == 4:
            regime_aplicado = "MEI_SIMEI"
            diagnosticos.append(
                DiagnosticoErro(
                    codigo="VSN-003",
                    severidade="INFO",
                    mensagem="CRT=4 (MEI): recolhimento fixo SIMEI com dispensa de destaque de IBS/CBS.",
                    campo="CRT",
                    fundamentacao="LC 123/2006 Art. 18-A - VSN-003",
                )
            )
        elif por_fora:
            regime_aplicado = "SIMPLES_NACIONAL_IBS_CBS_POR_FORA"
            diagnosticos.append(
                DiagnosticoErro(
                    codigo="VSN-012",
                    severidade="INFO",
                    mensagem="Opção de recolhimento de IBS/CBS por fora do DAS (tpRegimeIBSCBS=2): transferência integral de crédito B2B.",
                    campo="tpRegimeIBSCBS",
                    fundamentacao="LC 214/2025, Art. 41 §1º - VSN-012",
                )
            )
        else:
            regime_aplicado = "SIMPLES_NACIONAL_DAS"
            diagnosticos.append(
                DiagnosticoErro(
                    codigo="VSN-040",
                    severidade="INFO",
                    mensagem="Recolhimento unificado no DAS (tpRegimeIBSCBS=1): crédito de IBS/CBS transferível limitado à parcela paga no DAS.",
                    campo="tpRegimeIBSCBS",
                    fundamentacao="LC 214/2025, Art. 41 §2º - VSN-040",
                )
            )

        if req.tpEnteGov is not None:
            diagnosticos.append(
                DiagnosticoErro(
                    codigo="VSN-005",
                    severidade="INFO",
                    mensagem=f"Operação com Ente Governamental (tpEnteGov={req.tpEnteGov}): observar regras de compras governamentais (Art. 473 LC 214/2025).",
                    campo="tpEnteGov",
                    fundamentacao="LC 214/2025, Art. 473 - VSN-005",
                )
            )

        aliquota_das_global = _calc_effective_das_rate(anexo_base, req.rbt12)
        objetos: list[SimplesObjetoResult] = []
        tot_op = Decimal("0")
        tot_das = Decimal("0")
        tot_cbs = Decimal("0")
        tot_ibs_uf = Decimal("0")
        tot_ibs_mun = Decimal("0")
        tot_cred = Decimal("0")

        for item in req.itens:
            item_diags: list[DiagnosticoErro] = []
            if item.valorOperacao < 0:
                item_diags.append(
                    DiagnosticoErro(
                        codigo="VSN-035",
                        severidade="ERRO",
                        mensagem=f"Valor de operação negativo ({item.valorOperacao}) no item {item.numero}.",
                        campo="valorOperacao",
                        fundamentacao="NT 2026.005 - VSN-035",
                    )
                )
                objetos.append(
                    SimplesObjetoResult(
                        nObj=item.numero,
                        estadoItem="INCONSISTENCIA_ENTRADA",
                        anexoAplicado=item.anexo or anexo_base,
                        valorOperacao=item.valorOperacao,
                        aliquotaEfetivaDAS=0.0,
                        vDAS=0.0,
                        vCBS=0.0,
                        vIBSUF=0.0,
                        vIBSMun=0.0,
                        vIBS=0.0,
                        vTotalTributos=0.0,
                        vCreditoTransferivel=0.0,
                        diagnosticos=item_diags,
                    )
                )
                continue

            if not item.ncm and not item.nbs and not item.cnae:
                item_diags.append(
                    DiagnosticoErro(
                        codigo="VSN-030",
                        severidade="INFO",
                        mensagem="Item sem NCM, NBS ou CNAE; aplicado enquadramento padrão do anexo.",
                        campo="ncm",
                        fundamentacao="NT 2026.005 - VSN-030",
                    )
                )

            item_anexo = item.anexo or anexo_base
            if item_anexo == "V" and fator_r is not None and fator_r >= 0.28:
                item_anexo = "III"
            anexo_meta = ANEXO_BY_CODE[item_anexo]
            aliq_das = (
                item.aliquotaEfetivaSN
                if item.aliquotaEfetivaSN is not None
                else _calc_effective_das_rate(item_anexo, req.rbt12)
            )
            share_ibscbs = _dec(anexo_meta["percentualIBSCBSNoDAS"])
            v_op = _dec(item.valorOperacao)
            mem: list[str] = []

            if req.CRT == 4:
                v_das = Decimal("0")
                v_cbs = Decimal("0")
                v_ibs_uf = Decimal("0")
                v_ibs_mun = Decimal("0")
                v_cred = Decimal("0")
                mem.append("MEI (CRT=4): recolhimento fixo mensal no SIMEI; destaque de IBS/CBS dispensado.")
            elif req.CRT == 3:
                v_das = Decimal("0")
                v_cbs = _dec(_r2(v_op * _dec(p_cbs) / Decimal("100")))
                v_ibs_uf = _dec(_r2(v_op * _dec(p_ibs_uf) / Decimal("100")))
                v_ibs_mun = _dec(_r2(v_op * _dec(p_ibs_mun) / Decimal("100")))
                v_cred = v_cbs + v_ibs_uf + v_ibs_mun
                mem.append("CRT=3 (Regime Normal): cálculo informativo das alíquotas de referência CBS/IBS.")
            elif por_fora:
                # DAS excludes the IBS/CBS portion; CBS/IBS calculated externally at Regime Regular rates
                aliq_das_residual = _dec(aliq_das) * (Decimal("1") - share_ibscbs)
                v_das = _dec(_r2(v_op * aliq_das_residual / Decimal("100")))
                cclass_meta = CCLASSTRIB_BY_CODE.get(item.cClassTrib, {"reducaoAliquota": 0.0})
                fator_red = Decimal("1") - (_dec(cclass_meta["reducaoAliquota"]) / Decimal("100"))
                v_cbs = _dec(_r2(v_op * _dec(p_cbs) * fator_red / Decimal("100")))
                v_ibs_uf = _dec(_r2(v_op * _dec(p_ibs_uf) * fator_red / Decimal("100")))
                v_ibs_mun = _dec(_r2(v_op * _dec(p_ibs_mun) * fator_red / Decimal("100")))
                v_cred = v_cbs + v_ibs_uf + v_ibs_mun
                mem.append(
                    f"Anexo {item_anexo} por fora: DAS residual ({_r4(aliq_das_residual):.4f}%) = R$ {_r2(v_das):.2f}"
                )
                mem.append(
                    f"IBS/CBS por fora (ano {ano}, red. {cclass_meta['reducaoAliquota']}%): CBS R$ {_r2(v_cbs):.2f} + IBS R$ {_r2(v_ibs_uf + v_ibs_mun):.2f}"
                )
            else:
                v_das = _dec(_r2(v_op * _dec(aliq_das) / Decimal("100")))
                parcela_ibscbs = _dec(_r2(v_das * share_ibscbs))
                v_cbs = _dec(_r2(parcela_ibscbs * Decimal("0.55")))
                v_ibs_uf = _dec(_r2(parcela_ibscbs * Decimal("0.30")))
                v_ibs_mun = _dec(_r2(parcela_ibscbs - v_cbs - v_ibs_uf))
                v_cred = parcela_ibscbs
                mem.append(
                    f"Anexo {item_anexo} no DAS (alíquota efetiva {aliq_das:.4f}%): vDAS = R$ {_r2(v_das):.2f}"
                )
                mem.append(
                    f"Parcela IBS/CBS embutida no DAS ({float(share_ibscbs) * 100:.1f}%): R$ {_r2(parcela_ibscbs):.2f} (crédito transferível B2B)"
                )

            v_ibs = _dec(_r2(v_ibs_uf + v_ibs_mun))
            v_total_item = _dec(_r2(v_das + (v_cbs + v_ibs if por_fora or req.CRT == 3 else Decimal("0"))))

            tot_op += v_op
            tot_das += v_das
            tot_cbs += v_cbs
            tot_ibs_uf += v_ibs_uf
            tot_ibs_mun += v_ibs_mun
            tot_cred += v_cred

            objetos.append(
                SimplesObjetoResult(
                    nObj=item.numero,
                    estadoItem="ALERTA" if req.CRT in (2, 3) else "VALIDO",
                    anexoAplicado=item_anexo,
                    valorOperacao=_r2(v_op),
                    aliquotaEfetivaDAS=_r4(aliq_das),
                    vDAS=_r2(v_das),
                    vCBS=_r2(v_cbs),
                    vIBSUF=_r2(v_ibs_uf),
                    vIBSMun=_r2(v_ibs_mun),
                    vIBS=_r2(v_ibs),
                    vTotalTributos=_r2(v_total_item),
                    vCreditoTransferivel=_r2(v_cred),
                    memoriaCalculo=mem,
                    diagnosticos=item_diags,
                )
            )

        tot_ibs = _dec(_r2(tot_ibs_uf + tot_ibs_mun))
        tot_trib = _dec(_r2(tot_das + (tot_cbs + tot_ibs if por_fora or req.CRT == 3 else Decimal("0"))))

        return SimplesNacionalObservabilidadeResponse(
            id=req.id,
            versao=req.versao,
            data=req.data,
            tpDoc=req.tpDoc,
            CRT=req.CRT,
            tpRegimeIBSCBS=req.tpRegimeIBSCBS,
            tpEnteGov=req.tpEnteGov,
            regimeAplicado=regime_aplicado,
            aliquotaEfetivaDAS=aliquota_das_global,
            fatorR=fator_r,
            objetos=objetos,
            total=SimplesNacionalTotal(
                vOperacao=_r2(tot_op),
                vDAS=_r2(tot_das),
                vCBS=_r2(tot_cbs),
                vIBSUF=_r2(tot_ibs_uf),
                vIBSMun=_r2(tot_ibs_mun),
                vIBS=_r2(tot_ibs),
                vTotalTributos=_r2(tot_trib),
                vCreditoTransferivel=_r2(tot_cred),
            ),
            diagnosticos=diagnosticos,
        )

    # -----------------------------------------------------------------------
    # Simples Nacional - Cálculo Não-Assistido (tpDoc=91)
    # -----------------------------------------------------------------------

    def simples_nacional_nao_assistido(
        self, req: SimplesNacionalNaoAssistidoRequest
    ) -> SimplesNacionalNaoAssistidoResponse:
        ano = _extract_year(req.data)
        p_cbs, p_ibs_uf, p_ibs_mun = get_nominal_rates(ano, "SP")
        diagnosticos: list[DiagnosticoErro] = []
        memoria: list[str] = []

        if req.tpDoc != 91:
            diagnosticos.append(
                DiagnosticoErro(
                    codigo="VSN-010",
                    severidade="ALERTA",
                    mensagem=f"tpDoc={req.tpDoc} informado no módulo /nao-assistido (esperado tpDoc=91 para NFS-e Não-Assistido).",
                    campo="tpDoc",
                    fundamentacao="NT 2026.005 - VSN-010",
                )
            )

        if req.opSimpNac == 1:
            diagnosticos.append(
                DiagnosticoErro(
                    codigo="VSN-008",
                    severidade="ERRO",
                    mensagem="opSimpNac=1 (Não optante pelo Simples Nacional) incompatível com o cálculo não-assistido do Simples.",
                    campo="opSimpNac",
                    fundamentacao="LC 123/2006 - VSN-008",
                )
            )
        elif req.opSimpNac == 2:
            diagnosticos.append(
                DiagnosticoErro(
                    codigo="VSN-003",
                    severidade="INFO",
                    mensagem="opSimpNac=2 (MEI): tratamento simplificado SIMEI.",
                    campo="opSimpNac",
                    fundamentacao="LC 123/2006 Art. 18-A - VSN-003",
                )
            )

        if req.regApTribSN == 2:
            diagnosticos.append(
                DiagnosticoErro(
                    codigo="VSN-025",
                    severidade="INFO",
                    mensagem="Regime de Caixa (regApTribSN=2): reconhecimento tributário condicionado ao recebimento financeiro.",
                    campo="regApTribSN",
                    fundamentacao="LC 123/2006 Art. 18 §3º - VSN-025",
                )
            )

        ae = req.aliquotasEfetivas
        fator_r_norm: float | None = None
        if ae.fatorR is not None:
            fator_r_norm = _r4(ae.fatorR / 100.0 if ae.fatorR > 1.0 else ae.fatorR)

        elegivel_anexo_iii = fator_r_norm is not None and fator_r_norm >= 0.28

        # Build items list
        itens: list[SimplesNaoAssistidoItem] = list(req.itens or [])
        if not itens:
            itens = [
                SimplesNaoAssistidoItem(
                    numero=1,
                    valorOperacao=req.valorOperacao if req.valorOperacao is not None else 1000.0,
                    anexo=req.anexoPadrao,
                )
            ]

        anexo_inicial = itens[0].anexo
        anexo_aplicado = anexo_inicial
        if anexo_inicial == "V" and fator_r_norm is not None:
            if elegivel_anexo_iii:
                anexo_aplicado = "III"
                diagnosticos.append(
                    DiagnosticoErro(
                        codigo="VSN-018",
                        severidade="INFO",
                        mensagem=f"Fator R = {fator_r_norm * 100:.2f}% (>= 28%): reenquadramento automático do Anexo V para o Anexo III.",
                        campo="aliquotasEfetivas.fatorR",
                        fundamentacao="LC 123/2006 Art. 18 §5º-J - VSN-018",
                    )
                )
            else:
                diagnosticos.append(
                    DiagnosticoErro(
                        codigo="VSN-019",
                        severidade="INFO",
                        mensagem=f"Fator R = {fator_r_norm * 100:.2f}% (< 28%): mantida apuração pelo Anexo V.",
                        campo="aliquotasEfetivas.fatorR",
                        fundamentacao="LC 123/2006 Art. 18 §5º-M - VSN-019",
                    )
                )

        por_fora = req.regApIBSCBSSN == 2 or ae.impedimentoSublimite
        if ae.impedimentoSublimite:
            diagnosticos.append(
                DiagnosticoErro(
                    codigo="VSN-015",
                    severidade="ALERTA",
                    mensagem="impedimentoSublimite=true: contribuinte superou o sublimite de R$ 3,6 milhões; IBS/CBS apurados pelo Regime Regular.",
                    campo="aliquotasEfetivas.impedimentoSublimite",
                    fundamentacao="LC 123/2006 Art. 19; LC 214/2025 Art. 41 - VSN-015",
                )
            )
        if req.regApIBSCBSSN == 2:
            diagnosticos.append(
                DiagnosticoErro(
                    codigo="VSN-012",
                    severidade="INFO",
                    mensagem="regApIBSCBSSN=2 (Regime Regular por fora): transferência integral de crédito de IBS/CBS ao tomador.",
                    campo="regApIBSCBSSN",
                    fundamentacao="LC 214/2025 Art. 41 §1º - VSN-012",
                )
            )
        elif not ae.impedimentoSublimite and req.opSimpNac == 3:
            diagnosticos.append(
                DiagnosticoErro(
                    codigo="VSN-040",
                    severidade="INFO",
                    mensagem="regApIBSCBSSN=1 (Recolhimento no DAS): crédito transferível limitado à parcela efetiva de IBS/CBS no DAS.",
                    campo="regApIBSCBSSN",
                    fundamentacao="LC 214/2025 Art. 41 §2º - VSN-040",
                )
            )

        anexo_rate_map = {
            "I": ae.anexoI,
            "II": ae.anexoII,
            "III": ae.anexoIII,
            "IV": ae.anexoIV,
            "V": ae.anexoV,
        }

        fallback_warned = False
        objetos: list[SimplesObjetoResult] = []
        tot_base = Decimal("0")
        tot_das = Decimal("0")
        tot_cbs = Decimal("0")
        tot_ibs_uf = Decimal("0")
        tot_ibs_mun = Decimal("0")
        tot_cred = Decimal("0")
        last_rate = 0.0

        for it in itens:
            eff_anexo = "III" if (it.anexo == "V" and elegivel_anexo_iii) else it.anexo
            aliq_opt = anexo_rate_map.get(eff_anexo)
            if aliq_opt is None:
                aliq = float(ANEXO_BY_CODE[eff_anexo]["aliquotaReferenciaFaixa2"])
                if not fallback_warned:
                    fallback_warned = True
                    diagnosticos.append(
                        DiagnosticoErro(
                            codigo="VSN-022",
                            severidade="INFO",
                            mensagem=f"Alíquota efetiva do Anexo {eff_anexo} não fornecida em aliquotasEfetivas; aplicada referência {aliq:.2f}%.",
                            campo=f"aliquotasEfetivas.anexo{eff_anexo}",
                            fundamentacao="LC 123/2006 - VSN-022",
                        )
                    )
            else:
                aliq = float(aliq_opt)
            last_rate = aliq

            share_ibscbs = _dec(ANEXO_BY_CODE[eff_anexo]["percentualIBSCBSNoDAS"])
            v_op = _dec(it.valorOperacao)
            item_mem: list[str] = []

            if req.opSimpNac == 2:
                v_das = Decimal("0")
                v_cbs = Decimal("0")
                v_ibs_uf = Decimal("0")
                v_ibs_mun = Decimal("0")
                v_cred = Decimal("0")
                item_mem.append("MEI: isento de destaque IBS/CBS no documento não-assistido.")
            elif por_fora:
                aliq_das_res = _dec(aliq) * (Decimal("1") - share_ibscbs)
                v_das = _dec(_r2(v_op * aliq_das_res / Decimal("100")))
                cclass_meta = CCLASSTRIB_BY_CODE.get(it.cClassTrib, {"reducaoAliquota": 0.0})
                fator_red = Decimal("1") - (_dec(cclass_meta["reducaoAliquota"]) / Decimal("100"))
                v_cbs = _dec(_r2(v_op * _dec(p_cbs) * fator_red / Decimal("100")))
                v_ibs_uf = _dec(_r2(v_op * _dec(p_ibs_uf) * fator_red / Decimal("100")))
                v_ibs_mun = _dec(_r2(v_op * _dec(p_ibs_mun) * fator_red / Decimal("100")))
                v_cred = v_cbs + v_ibs_uf + v_ibs_mun
                item_mem.append(
                    f"Item {it.numero} (Anexo {eff_anexo} por fora): DAS residual R$ {_r2(v_das):.2f} + CBS R$ {_r2(v_cbs):.2f} + IBS R$ {_r2(v_ibs_uf + v_ibs_mun):.2f}"
                )
            else:
                v_das = _dec(_r2(v_op * _dec(aliq) / Decimal("100")))
                parcela = _dec(_r2(v_das * share_ibscbs))
                v_cbs = _dec(_r2(parcela * Decimal("0.55")))
                v_ibs_uf = _dec(_r2(parcela * Decimal("0.30")))
                v_ibs_mun = _dec(_r2(parcela - v_cbs - v_ibs_uf))
                v_cred = parcela
                item_mem.append(
                    f"Item {it.numero} (Anexo {eff_anexo} no DAS {aliq:.2f}%): vDAS = R$ {_r2(v_das):.2f}; crédito transferível = R$ {_r2(v_cred):.2f}"
                )

            v_ibs = _dec(_r2(v_ibs_uf + v_ibs_mun))
            v_tot_it = _dec(_r2(v_das + (v_cbs + v_ibs if por_fora else Decimal("0"))))

            tot_base += v_op
            tot_das += v_das
            tot_cbs += v_cbs
            tot_ibs_uf += v_ibs_uf
            tot_ibs_mun += v_ibs_mun
            tot_cred += v_cred
            memoria.extend(item_mem)

            objetos.append(
                SimplesObjetoResult(
                    nObj=it.numero,
                    estadoItem="ALERTA" if req.opSimpNac == 1 or ae.impedimentoSublimite else "VALIDO",
                    anexoAplicado=eff_anexo,
                    valorOperacao=_r2(v_op),
                    aliquotaEfetivaDAS=_r4(aliq),
                    vDAS=_r2(v_das),
                    vCBS=_r2(v_cbs),
                    vIBSUF=_r2(v_ibs_uf),
                    vIBSMun=_r2(v_ibs_mun),
                    vIBS=_r2(v_ibs),
                    vTotalTributos=_r2(v_tot_it),
                    vCreditoTransferivel=_r2(v_cred),
                    memoriaCalculo=item_mem,
                )
            )

        tot_ibs = _dec(_r2(tot_ibs_uf + tot_ibs_mun))
        tot_trib = _dec(_r2(tot_das + (tot_cbs + tot_ibs if por_fora else Decimal("0"))))

        return SimplesNacionalNaoAssistidoResponse(
            id=req.id,
            versao=req.versao,
            data=req.data,
            tpDoc=req.tpDoc,
            opSimpNac=req.opSimpNac,
            regApIBSCBSSN=req.regApIBSCBSSN,
            regApTribSN=req.regApTribSN,
            fatorRNormalizado=fator_r_norm,
            elegivelAnexoIII=elegivel_anexo_iii,
            impedimentoSublimite=ae.impedimentoSublimite,
            anexoAplicado=anexo_aplicado,
            aliquotaAplicada=_r4(last_rate),
            tributos=SimplesNaoAssistidoTributos(
                vBase=_r2(tot_base),
                vDAS=_r2(tot_das),
                vCBS=_r2(tot_cbs),
                vIBSUF=_r2(tot_ibs_uf),
                vIBSMun=_r2(tot_ibs_mun),
                vIBS=_r2(tot_ibs),
                vTotalTributos=_r2(tot_trib),
                vCreditoTransferivel=_r2(tot_cred),
            ),
            objetos=objetos,
            memoriaCalculo=memoria,
            diagnosticos=diagnosticos,
        )

    # -----------------------------------------------------------------------
    # Comparador de Regimes
    # -----------------------------------------------------------------------

    def comparar_regimes(self, req: CompararRegimesRequest) -> CompararRegimesResponse:
        rg_req = RegimeGeralRequest(
            id=f"{req.id}-rg",
            dhFatoGerador=req.dhFatoGerador,
            municipio=req.municipio,
            uf=req.uf,
            itens=req.itens,
        )
        rg_res = self.calcular_regime_geral(rg_req)

        folha12 = req.folha12
        if folha12 is None and req.fatorR is not None:
            ratio = req.fatorR / 100.0 if req.fatorR > 1.0 else req.fatorR
            folha12 = round(req.rbt12 * ratio, 2)

        sn_items = [
            SimplesNacionalItem(
                numero=it.numero,
                ncm=it.ncm,
                nbs=it.nbs,
                cst=it.cst,
                cClassTrib=it.cClassTrib,
                valorOperacao=it.baseCalculo,
                anexo=req.anexo,
                aliquotaEfetivaSN=req.aliquotaEfetivaDAS,
            )
            for it in req.itens
        ]

        sn_das_req = SimplesNacionalObservabilidadeRequest(
            id=f"{req.id}-sn-das",
            data=req.dhFatoGerador[:10],
            tpDoc=55,
            CRT=2 if req.impedimentoSublimite else 1,
            tpRegimeIBSCBS=1,
            rbt12=req.rbt12,
            folha12=folha12,
            anexo=req.anexo,
            itens=sn_items,
        )
        sn_das_res = self.observabilidade_simples_nacional(sn_das_req)

        sn_fora_req = SimplesNacionalObservabilidadeRequest(
            id=f"{req.id}-sn-fora",
            data=req.dhFatoGerador[:10],
            tpDoc=55,
            CRT=2 if req.impedimentoSublimite else 1,
            tpRegimeIBSCBS=2,
            rbt12=req.rbt12,
            folha12=folha12,
            anexo=req.anexo,
            itens=sn_items,
        )
        sn_fora_res = self.observabilidade_simples_nacional(sn_fora_req)

        totais = {
            "REGIME_GERAL": rg_res.total.vTotalTributos,
            "SIMPLES_DAS": sn_das_res.total.vTotalTributos,
            "SIMPLES_POR_FORA": sn_fora_res.total.vTotalTributos,
        }
        melhor = min(totais, key=lambda k: totais[k])
        pior_val = max(totais.values())
        melhor_val = totais[melhor]
        economia_abs = _r2(_dec(pior_val) - _dec(melhor_val))
        economia_pct = _r2((_dec(economia_abs) / _dec(pior_val) * Decimal("100")) if pior_val > 0 else Decimal("0"))

        cred_rg = _r2(_dec(rg_res.total.vCBS) + _dec(rg_res.total.vIBS))
        cred_das = sn_das_res.total.vCreditoTransferivel
        cred_fora = sn_fora_res.total.vCreditoTransferivel

        if melhor == "REGIME_GERAL":
            recomendacao = (
                f"Regime Geral apresentou a menor carga tributária direta (R$ {melhor_val:.2f}) "
                f"com transferência integral de créditos B2B (R$ {cred_rg:.2f})."
            )
        elif melhor == "SIMPLES_POR_FORA":
            recomendacao = (
                f"Simples Nacional com IBS/CBS por fora (Art. 41 §1º LC 214/2025) apresentou a melhor relação "
                f"custo-benefício (R$ {melhor_val:.2f}) mantendo crédito integral B2B (R$ {cred_fora:.2f})."
            )
        else:
            recomendacao = (
                f"Simples Nacional no DAS apresentou menor desembolso direto (R$ {melhor_val:.2f}), "
                f"porém limita o crédito B2B transferível a R$ {cred_das:.2f} (vs R$ {cred_rg:.2f} no Regime Geral)."
            )

        return CompararRegimesResponse(
            id=req.id,
            regimeGeral=rg_res,
            simplesNacionalDAS=sn_das_res,
            simplesNacionalPorFora=sn_fora_res,
            comparativo=ComparativoResumo(
                totalRegimeGeral=rg_res.total.vTotalTributos,
                totalSimplesDAS=sn_das_res.total.vTotalTributos,
                totalSimplesPorFora=sn_fora_res.total.vTotalTributos,
                regimeMaisEconomico=melhor,  # type: ignore[arg-type]
                economiaAbsoluta=economia_abs,
                economiaPercentual=economia_pct,
                creditoB2BRegimeGeral=cred_rg,
                creditoB2BSimplesDAS=cred_das,
                creditoB2BSimplesPorFora=cred_fora,
                recomendacao=recomendacao,
            ),
        )

    # -----------------------------------------------------------------------
    # Base de Cálculo Unificada (2026 - 2033+)
    # -----------------------------------------------------------------------

    def calcular_base_unificada(self, req: BaseUnificadaRequest) -> BaseUnificadaResponse:
        valor_bruto = max(
            Decimal("0"),
            _dec(req.vProd) + _dec(req.vFrete) + _dec(req.vSeg) + _dec(req.vOutro) - _dec(req.vDesc),
        )
        avisos: list[str] = []
        memoria: list[str] = [
            f"Valor bruto da operação = vProd ({req.vProd:.2f}) + vFrete ({req.vFrete:.2f}) "
            f"+ vSeg ({req.vSeg:.2f}) + vOutro ({req.vOutro:.2f}) - vDesc ({req.vDesc:.2f}) = R$ {_r2(valor_bruto):.2f}"
        ]

        ded_pis = Decimal("0")
        ded_cofins = Decimal("0")
        ded_icms = Decimal("0")
        ded_fcp = Decimal("0")

        if req.anoFatoGerador == 2026:
            ded_pis = _dec(req.vPIS)
            ded_cofins = _dec(req.vCOFINS)
            ded_icms = _dec(req.vICMS)
            ded_fcp = _dec(req.vFCP)
            memoria.append(
                f"Vigência 2026 (ano-teste LC 214/2025): dedução integral de PIS ({req.vPIS:.2f}), "
                f"COFINS ({req.vCOFINS:.2f}), ICMS ({req.vICMS:.2f}) e FCP ({req.vFCP:.2f})."
            )
        elif 2027 <= req.anoFatoGerador <= 2032:
            ded_icms = _dec(req.vICMS)
            ded_fcp = _dec(req.vFCP)
            if req.vPIS > 0 or req.vCOFINS > 0:
                avisos.append(
                    f"Ano {req.anoFatoGerador}: PIS (R$ {req.vPIS:.2f}) e COFINS (R$ {req.vCOFINS:.2f}) "
                    "foram ignorados na dedução pois foram extintos em 2027 com a entrada plena da CBS (EC 132/2023 e LC 214/2025)."
                )
            else:
                avisos.append(
                    f"Ano {req.anoFatoGerador}: PIS/COFINS extintos a partir de 2027; apenas ICMS e FCP permanecem dedutíveis durante a transição."
                )
            memoria.append(
                f"Vigência {req.anoFatoGerador} (transição 2027–2032): PIS/COFINS ignorados; "
                f"dedução aplicada apenas para ICMS ({req.vICMS:.2f}) e FCP ({req.vFCP:.2f})."
            )
        else:
            # 2033+
            if req.vPIS > 0 or req.vCOFINS > 0:
                avisos.append(
                    f"Ano {req.anoFatoGerador}: PIS (R$ {req.vPIS:.2f}) e COFINS (R$ {req.vCOFINS:.2f}) "
                    "foram ignorados (extintos em 2027)."
                )
            if req.vICMS > 0 or req.vFCP > 0:
                avisos.append(
                    f"Ano {req.anoFatoGerador}: ICMS (R$ {req.vICMS:.2f}) e FCP (R$ {req.vFCP:.2f}) "
                    "foram ignorados pois foram extintos a partir de 2033 com a vigência plena do IBS (EC 132/2023)."
                )
            if not avisos:
                avisos.append(
                    f"Ano {req.anoFatoGerador}: vigência plena de IBS e CBS — nenhuma dedução de tributos legados (PIS/COFINS/ICMS/FCP) se aplica."
                )
            memoria.append(
                f"Vigência {req.anoFatoGerador} (2033+ pleno): PIS, COFINS, ICMS e FCP ignorados (deduções = R$ 0,00)."
            )

        if req.natureza == "servico" and (req.vFrete > 0 or req.vICMS > 0):
            avisos.append(
                "Operação com natureza='servico' contendo vFrete ou vICMS: verifique se há incidência mista de mercadorias."
            )
        if req.tipoDocumento == 65 and req.natureza == "servico":
            avisos.append(
                "Documento tipoDocumento=65 (NFC-e) normalmente acoberta operações de varejo com bens; para serviços puros utilize NFS-e."
            )

        total_ded = ded_pis + ded_cofins + ded_icms + ded_fcp
        base_is = max(Decimal("0"), valor_bruto - total_ded)
        base_rg = max(Decimal("0"), base_is + _dec(req.vIS))
        base_sn = valor_bruto

        memoria.append(f"Base IS = max(0, {_r2(valor_bruto):.2f} - {_r2(total_ded):.2f}) = R$ {_r2(base_is):.2f}")
        memoria.append(
            f"Base Regime Geral (IBS/CBS) = Base IS ({_r2(base_is):.2f}) + vIS ({req.vIS:.2f}) = R$ {_r2(base_rg):.2f}"
        )
        memoria.append(f"Base Simples Nacional (Receita Bruta LC 123/2006) = R$ {_r2(base_sn):.2f}")

        return BaseUnificadaResponse(
            anoFatoGerador=req.anoFatoGerador,
            tipoDocumento=req.tipoDocumento,
            natureza=req.natureza,
            valorBrutoOperacao=_r2(valor_bruto),
            baseRG=_r2(base_rg),
            baseIS=_r2(base_is),
            baseSN=_r2(base_sn),
            deducoesAplicadas=BaseUnificadaDeducoes(
                vPIS=_r2(ded_pis),
                vCOFINS=_r2(ded_cofins),
                vICMS=_r2(ded_icms),
                vFCP=_r2(ded_fcp),
                totalDeducoes=_r2(total_ded),
            ),
            avisos=avisos,
            memoriaCalculo=memoria,
        )

    # -----------------------------------------------------------------------
    # XML, DANFSe PDF & Dados Abertos
    # -----------------------------------------------------------------------

    def gerar_xml(self, req: XmlGenerateRequest) -> XmlGenerateResponse:
        if req.calculo is not None:
            calculo = req.calculo
        elif req.operacao is not None:
            calculo = self.calcular_regime_geral(req.operacao)
        else:
            # Generate from a minimal valid default operation
            calculo = self.calcular_regime_geral(
                RegimeGeralRequest(
                    itens=[
                        RegimeGeralItem(
                            numero=1,
                            ncm="84713012",
                            cst="000",
                            cClassTrib="000001",
                            baseCalculo=1000.0,
                        )
                    ]
                )
            )
        return generate_xml(calculo=calculo, tipo=req.tipo, subtipo=req.subtipo)

    def validar_xml(
        self, xml_content: str, tipo: str = "nfe", subtipo: str = "grupo"
    ) -> list[XmlValidationErrorItem]:
        return validate_xml(xml_content=xml_content, tipo=tipo, subtipo=subtipo)

    def gerar_danfse_pdf(
        self, xml_content: str, stc: int = 0, canhoto: bool = False
    ) -> bytes:
        return generate_danfse_pdf(xml_content=xml_content, stc=stc, canhoto=canhoto)

    def dados_abertos(
        self, recurso: str, params: dict[str, str | None] | None = None
    ) -> DadosAbertosResponse:
        return query_dados_abertos(recurso=recurso, params=params)

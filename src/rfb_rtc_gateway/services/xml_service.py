"""NT 2026.005 XML generator and lxml structural/syntax validator for <IBSCBS> and <IS> groups."""

from __future__ import annotations

import re

from lxml import etree

from rfb_rtc_gateway.schemas.rfb_contracts import (
    RegimeGeralResponse,
    XmlGenerateResponse,
    XmlValidationErrorItem,
)

_CST_RE = re.compile(r"^\d{3}$")
_CCLASSTRIB_RE = re.compile(r"^\d{6}$")


def _fmt(value: float, decimals: int = 2) -> str:
    return f"{value:.{decimals}f}"


def _local_name(tag: str) -> str:
    if isinstance(tag, str) and "}" in tag:
        return tag.split("}", 1)[1]
    return str(tag)


def _find_child(parent: etree._Element, name: str) -> etree._Element | None:
    for child in parent:
        if isinstance(child.tag, str) and _local_name(child.tag) == name:
            return child
    return None


def _iter_by_name(root: etree._Element, name: str) -> list[etree._Element]:
    return [
        el for el in root.iter()
        if isinstance(el.tag, str) and _local_name(el.tag) == name
    ]


def generate_xml(
    calculo: RegimeGeralResponse,
    tipo: str = "nfe",
    subtipo: str = "grupo",
) -> XmlGenerateResponse:
    """Build NT 2026.005 compliant XML containing <IBSCBS> and <IS> groups."""
    grupos_gerados: list[str] = []

    if subtipo == "nota" and tipo in ("nfe", "nfce"):
        root = etree.Element("NFe", xmlns="http://www.portalfiscal.inf.br/nfe")
        inf = etree.SubElement(root, "infNFe", Id=f"NFe{calculo.id}", versao="4.00")
        ide = etree.SubElement(inf, "ide")
        etree.SubElement(ide, "mod").text = "55" if tipo == "nfe" else "65"
        etree.SubElement(ide, "dhEmi").text = calculo.dhFatoGerador
        etree.SubElement(ide, "cMunFG").text = str(calculo.municipio)
        etree.SubElement(ide, "UF").text = calculo.uf
        container = inf
    elif subtipo == "nota" and tipo == "nfse":
        root = etree.Element("NFSe", xmlns="http://www.sped.fazenda.gov.br/nfse", versao="1.00")
        inf = etree.SubElement(root, "infNFSe", Id=f"NFS{calculo.id}")
        etree.SubElement(inf, "nNFSe").text = "1001"
        etree.SubElement(inf, "dhProc").text = calculo.dhFatoGerador
        container = inf
    else:
        root = etree.Element(
            "RTCGrupoTributario",
            versao=calculo.versao,
            tipo=tipo,
            id=calculo.id,
        )
        container = root

    for obj in calculo.objetos:
        if obj.tribCalc is None:
            continue
        tc = obj.tribCalc
        if subtipo == "nota" and tipo in ("nfe", "nfce"):
            det = etree.SubElement(container, "det", nItem=str(obj.nObj))
            imposto = etree.SubElement(det, "imposto")
        else:
            imposto = etree.SubElement(container, "item", nObj=str(obj.nObj))

        # <IBSCBS> group
        ibscbs = etree.SubElement(imposto, "IBSCBS")
        etree.SubElement(ibscbs, "CST").text = tc.CST
        etree.SubElement(ibscbs, "cClassTrib").text = tc.cClassTrib

        g_ibscbs = etree.SubElement(ibscbs, "gIBSCBS")
        etree.SubElement(g_ibscbs, "vBC").text = _fmt(tc.gIBSCBS.vBC, 2)

        g_uf = etree.SubElement(g_ibscbs, "gIBSUF")
        etree.SubElement(g_uf, "pIBSUF").text = _fmt(tc.gIBSCBS.gIBSUF.pIBSUF, 4)
        if tc.gIBSCBS.gIBSUF.pRedAliq > 0:
            g_red_uf = etree.SubElement(g_uf, "gRed")
            etree.SubElement(g_red_uf, "pRedAliq").text = _fmt(tc.gIBSCBS.gIBSUF.pRedAliq, 2)
            etree.SubElement(g_red_uf, "pAliqEfet").text = _fmt(tc.gIBSCBS.gIBSUF.pAliqEfet, 4)
        etree.SubElement(g_uf, "vIBSUF").text = _fmt(tc.gIBSCBS.gIBSUF.vIBSUF, 2)

        g_mun = etree.SubElement(g_ibscbs, "gIBSMun")
        etree.SubElement(g_mun, "pIBSMun").text = _fmt(tc.gIBSCBS.gIBSMun.pIBSMun, 4)
        if tc.gIBSCBS.gIBSMun.pRedAliq > 0:
            g_red_mun = etree.SubElement(g_mun, "gRed")
            etree.SubElement(g_red_mun, "pRedAliq").text = _fmt(tc.gIBSCBS.gIBSMun.pRedAliq, 2)
            etree.SubElement(g_red_mun, "pAliqEfet").text = _fmt(tc.gIBSCBS.gIBSMun.pAliqEfet, 4)
        etree.SubElement(g_mun, "vIBSMun").text = _fmt(tc.gIBSCBS.gIBSMun.vIBSMun, 2)

        g_cbs = etree.SubElement(g_ibscbs, "gCBS")
        etree.SubElement(g_cbs, "pCBS").text = _fmt(tc.gIBSCBS.gCBS.pCBS, 4)
        if tc.gIBSCBS.gCBS.pRedAliq > 0:
            g_red_cbs = etree.SubElement(g_cbs, "gRed")
            etree.SubElement(g_red_cbs, "pRedAliq").text = _fmt(tc.gIBSCBS.gCBS.pRedAliq, 2)
            etree.SubElement(g_red_cbs, "pAliqEfet").text = _fmt(tc.gIBSCBS.gCBS.pAliqEfet, 4)
        etree.SubElement(g_cbs, "vCBS").text = _fmt(tc.gIBSCBS.gCBS.vCBS, 2)

        if "IBSCBS" not in grupos_gerados:
            grupos_gerados.append("IBSCBS")

        # <IS> group when Imposto Seletivo applies
        if tc.gIS is not None:
            g_is = etree.SubElement(imposto, "IS")
            etree.SubElement(g_is, "CSTIS").text = tc.gIS.CSTIS
            etree.SubElement(g_is, "cClassTribIS").text = tc.gIS.cClassTribIS
            etree.SubElement(g_is, "vBCIS").text = _fmt(tc.gIS.vBCIS, 2)
            etree.SubElement(g_is, "pIS").text = _fmt(tc.gIS.pIS, 4)
            if tc.gIS.pISEspec > 0:
                etree.SubElement(g_is, "pISEspec").text = _fmt(tc.gIS.pISEspec, 4)
                etree.SubElement(g_is, "uTrib").text = tc.gIS.uTrib
                etree.SubElement(g_is, "qTrib").text = _fmt(tc.gIS.qTrib, 4)
            etree.SubElement(g_is, "vIS").text = _fmt(tc.gIS.vIS, 2)
            if "IS" not in grupos_gerados:
                grupos_gerados.append("IS")

    if subtipo == "nota" and tipo in ("nfe", "nfce"):
        total = etree.SubElement(container, "total")
        ibs_tot = etree.SubElement(total, "IBSCBSTot")
        etree.SubElement(ibs_tot, "vBCIBSCBS").text = _fmt(calculo.total.vBC, 2)
        etree.SubElement(ibs_tot, "vCBS").text = _fmt(calculo.total.vCBS, 2)
        etree.SubElement(ibs_tot, "vIBS").text = _fmt(calculo.total.vIBS, 2)
        if calculo.total.vIS > 0:
            is_tot = etree.SubElement(total, "ISTot")
            etree.SubElement(is_tot, "vIS").text = _fmt(calculo.total.vIS, 2)

    xml_str = etree.tostring(
        root,
        pretty_print=True,
        xml_declaration=True,
        encoding="UTF-8",
    ).decode("utf-8")

    return XmlGenerateResponse(
        tipo=tipo,
        subtipo=subtipo,
        valido=True,
        gruposGerados=grupos_gerados,
        xml=xml_str,
    )


def _check_non_negative_decimal(
    el: etree._Element | None,
    parent: etree._Element,
    tag_name: str,
    errors: list[XmlValidationErrorItem],
    code_missing: str = "XML-003",
) -> None:
    if el is None or not (el.text or "").strip():
        errors.append(
            XmlValidationErrorItem(
                codigo=code_missing,
                mensagem=f"Tag obrigatória <{tag_name}> ausente em <{_local_name(parent.tag)}>.",
                linha=parent.sourceline or 1,
                coluna=1,
            )
        )
        return
    raw = (el.text or "").strip()
    try:
        val = float(raw)
        if val < 0:
            errors.append(
                XmlValidationErrorItem(
                    codigo="XML-005",
                    mensagem=f"Valor negativo '{raw}' não permitido em <{tag_name}>.",
                    linha=el.sourceline or parent.sourceline or 1,
                    coluna=1,
                )
            )
    except ValueError:
        errors.append(
            XmlValidationErrorItem(
                codigo="XML-005",
                mensagem=f"Valor numérico inválido '{raw}' em <{tag_name}>.",
                linha=el.sourceline or parent.sourceline or 1,
                coluna=1,
            )
        )


def validate_xml(
    xml_content: str,
    tipo: str = "nfe",
    subtipo: str = "grupo",
) -> list[XmlValidationErrorItem]:
    """Validate XML syntax and NT 2026.005 <IBSCBS>/<IS> groups using lxml.

    Returns an empty list if valid, or a list of errors with line and column numbers.
    """
    if not xml_content or not xml_content.strip():
        return [
            XmlValidationErrorItem(
                codigo="XML-001",
                mensagem="Conteúdo XML vazio.",
                linha=1,
                coluna=1,
            )
        ]

    parser = etree.XMLParser(resolve_entities=False, no_network=True, recover=False)
    try:
        root = etree.fromstring(xml_content.encode("utf-8"), parser=parser)
    except etree.XMLSyntaxError as exc:
        line = exc.lineno if exc.lineno is not None else 1
        col = exc.position[1] if exc.position and len(exc.position) > 1 else 1
        return [
            XmlValidationErrorItem(
                codigo="XML-001",
                mensagem=f"Erro de sintaxe XML: {exc.msg}",
                linha=line,
                coluna=col,
            )
        ]

    errors: list[XmlValidationErrorItem] = []

    ibscbs_nodes = _iter_by_name(root, "IBSCBS")
    is_nodes = _iter_by_name(root, "IS")
    nfse_nodes = _iter_by_name(root, "infNFSe")

    if not ibscbs_nodes and not is_nodes and not (tipo == "nfse" and nfse_nodes):
        errors.append(
            XmlValidationErrorItem(
                codigo="XML-002",
                mensagem="Nenhum grupo tributário NT 2026.005 (<IBSCBS> ou <IS>) encontrado no documento XML.",
                linha=root.sourceline or 1,
                coluna=1,
            )
        )
        return errors

    for node in ibscbs_nodes:
        cst_el = _find_child(node, "CST")
        cclass_el = _find_child(node, "cClassTrib")
        if cst_el is None or not (cst_el.text or "").strip():
            errors.append(
                XmlValidationErrorItem(
                    codigo="XML-003",
                    mensagem="Tag obrigatória <CST> ausente em <IBSCBS>.",
                    linha=node.sourceline or 1,
                    coluna=1,
                )
            )
        elif not _CST_RE.match((cst_el.text or "").strip()):
            errors.append(
                XmlValidationErrorItem(
                    codigo="XML-004",
                    mensagem=f"CST inválido '{(cst_el.text or '').strip()}': deve conter exatamente 3 dígitos.",
                    linha=cst_el.sourceline or node.sourceline or 1,
                    coluna=1,
                )
            )

        if cclass_el is None or not (cclass_el.text or "").strip():
            errors.append(
                XmlValidationErrorItem(
                    codigo="XML-003",
                    mensagem="Tag obrigatória <cClassTrib> ausente em <IBSCBS>.",
                    linha=node.sourceline or 1,
                    coluna=1,
                )
            )
        elif not _CCLASSTRIB_RE.match((cclass_el.text or "").strip()):
            errors.append(
                XmlValidationErrorItem(
                    codigo="XML-004",
                    mensagem=f"cClassTrib inválido '{(cclass_el.text or '').strip()}': deve conter exatamente 6 dígitos.",
                    linha=cclass_el.sourceline or node.sourceline or 1,
                    coluna=1,
                )
            )

        g_ibscbs = _find_child(node, "gIBSCBS")
        if g_ibscbs is None:
            errors.append(
                XmlValidationErrorItem(
                    codigo="XML-003",
                    mensagem="Grupo obrigatório <gIBSCBS> ausente em <IBSCBS>.",
                    linha=node.sourceline or 1,
                    coluna=1,
                )
            )
            continue

        _check_non_negative_decimal(_find_child(g_ibscbs, "vBC"), g_ibscbs, "vBC", errors)

        g_uf = _find_child(g_ibscbs, "gIBSUF")
        if g_uf is None:
            errors.append(
                XmlValidationErrorItem(
                    codigo="XML-003",
                    mensagem="Grupo obrigatório <gIBSUF> ausente em <gIBSCBS>.",
                    linha=g_ibscbs.sourceline or 1,
                    coluna=1,
                )
            )
        else:
            _check_non_negative_decimal(_find_child(g_uf, "pIBSUF"), g_uf, "pIBSUF", errors)
            _check_non_negative_decimal(_find_child(g_uf, "vIBSUF"), g_uf, "vIBSUF", errors)

        g_mun = _find_child(g_ibscbs, "gIBSMun")
        if g_mun is None:
            errors.append(
                XmlValidationErrorItem(
                    codigo="XML-003",
                    mensagem="Grupo obrigatório <gIBSMun> ausente em <gIBSCBS>.",
                    linha=g_ibscbs.sourceline or 1,
                    coluna=1,
                )
            )
        else:
            _check_non_negative_decimal(_find_child(g_mun, "pIBSMun"), g_mun, "pIBSMun", errors)
            _check_non_negative_decimal(_find_child(g_mun, "vIBSMun"), g_mun, "vIBSMun", errors)

        g_cbs = _find_child(g_ibscbs, "gCBS")
        if g_cbs is None:
            errors.append(
                XmlValidationErrorItem(
                    codigo="XML-003",
                    mensagem="Grupo obrigatório <gCBS> ausente em <gIBSCBS>.",
                    linha=g_ibscbs.sourceline or 1,
                    coluna=1,
                )
            )
        else:
            _check_non_negative_decimal(_find_child(g_cbs, "pCBS"), g_cbs, "pCBS", errors)
            _check_non_negative_decimal(_find_child(g_cbs, "vCBS"), g_cbs, "vCBS", errors)

    for is_node in is_nodes:
        cst_is = _find_child(is_node, "CSTIS")
        cclass_is = _find_child(is_node, "cClassTribIS")
        if cst_is is None or not (cst_is.text or "").strip():
            errors.append(
                XmlValidationErrorItem(
                    codigo="XML-006",
                    mensagem="Tag obrigatória <CSTIS> ausente em <IS>.",
                    linha=is_node.sourceline or 1,
                    coluna=1,
                )
            )
        elif not _CST_RE.match((cst_is.text or "").strip()):
            errors.append(
                XmlValidationErrorItem(
                    codigo="XML-004",
                    mensagem=f"CSTIS inválido '{(cst_is.text or '').strip()}': deve conter 3 dígitos.",
                    linha=cst_is.sourceline or is_node.sourceline or 1,
                    coluna=1,
                )
            )

        if cclass_is is None or not (cclass_is.text or "").strip():
            errors.append(
                XmlValidationErrorItem(
                    codigo="XML-006",
                    mensagem="Tag obrigatória <cClassTribIS> ausente em <IS>.",
                    linha=is_node.sourceline or 1,
                    coluna=1,
                )
            )
        elif not _CCLASSTRIB_RE.match((cclass_is.text or "").strip()):
            errors.append(
                XmlValidationErrorItem(
                    codigo="XML-004",
                    mensagem=f"cClassTribIS inválido '{(cclass_is.text or '').strip()}': deve conter 6 dígitos.",
                    linha=cclass_is.sourceline or is_node.sourceline or 1,
                    coluna=1,
                )
            )

        _check_non_negative_decimal(_find_child(is_node, "vBCIS"), is_node, "vBCIS", errors, code_missing="XML-006")
        _check_non_negative_decimal(_find_child(is_node, "pIS"), is_node, "pIS", errors, code_missing="XML-006")
        _check_non_negative_decimal(_find_child(is_node, "vIS"), is_node, "vIS", errors, code_missing="XML-006")

    return errors

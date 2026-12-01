"""DANFSe PDF generator (Padrão Nacional NFS-e + IBS/CBS) using lxml and fpdf2."""

from __future__ import annotations

from dataclasses import dataclass

from fpdf import FPDF
from lxml import etree


class DanfseXmlError(ValueError):
    """Raised when the provided NFS-e XML is malformed."""

    def __init__(self, message: str, line: int = 1, column: int = 1) -> None:
        super().__init__(message)
        self.line = line
        self.column = column


@dataclass
class NfseDocumentData:
    numero: str
    chave_acesso: str
    data_emissao: str
    competencia: str
    municipio_emissor: str
    prestador_nome: str
    prestador_doc: str
    prestador_im: str
    prestador_endereco: str
    tomador_nome: str
    tomador_doc: str
    tomador_endereco: str
    codigo_tributacao: str
    codigo_nbs: str
    descricao_servico: str
    valor_servico: str
    valor_desconto: str
    base_iss: str
    aliquota_iss: str
    valor_iss: str
    valor_liquido: str
    ibscbs_cst: str | None
    ibscbs_cclasstrib: str | None
    ibscbs_vbc: str | None
    ibscbs_vcbs: str | None
    ibscbs_vibsuf: str | None
    ibscbs_vibsmun: str | None


def _pdf_safe(text: str | None) -> str:
    """Convert arbitrary Unicode text into Latin-1 safe string for core Helvetica fonts."""
    if not text:
        return ""
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "*",
        "\u00a0": " ",
    }
    out = str(text)
    for src, dst in replacements.items():
        out = out.replace(src, dst)
    return out.encode("latin-1", errors="replace").decode("latin-1")


def _xpath_text(root: etree._Element, paths: list[str], default: str = "") -> str:
    for path in paths:
        res = root.xpath(path)
        if res:
            if isinstance(res[0], etree._Element):
                txt = (res[0].text or "").strip()
            else:
                txt = str(res[0]).strip()
            if txt:
                return txt
    return default


def _fmt_brl(raw: str) -> str:
    try:
        val = float(raw.replace(",", "."))
        formatted = f"{val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return f"R$ {formatted}"
    except ValueError:
        return raw or "R$ 0,00"


def parse_nfse_xml(xml_content: str) -> NfseDocumentData:
    """Parse Padrão Nacional NFS-e XML (namespace-agnostic) into structured fields."""
    if not xml_content or not xml_content.strip():
        raise DanfseXmlError("Conteúdo XML da NFS-e está vazio.", line=1, column=1)

    parser = etree.XMLParser(resolve_entities=False, no_network=True, recover=False)
    try:
        root = etree.fromstring(xml_content.encode("utf-8"), parser=parser)
    except etree.XMLSyntaxError as exc:
        line = exc.lineno if exc.lineno is not None else 1
        col = exc.position[1] if exc.position and len(exc.position) > 1 else 1
        raise DanfseXmlError(f"XML NFS-e malformado: {exc.msg}", line=line, column=col) from exc

    numero = _xpath_text(
        root,
        [".//*[local-name()='nNFSe']", ".//*[local-name()='Numero']", ".//*[local-name()='nDPS']"],
        default="000001",
    )
    chave = _xpath_text(
        root,
        [".//*[local-name()='infNFSe']/@Id", ".//*[local-name()='chNFSe']", ".//*[local-name()='CodigoVerificacao']"],
        default="NFS355030820260000000000000000000000000000000001",
    )
    data_emissao = _xpath_text(
        root,
        [".//*[local-name()='dhProc']", ".//*[local-name()='dhEmi']", ".//*[local-name()='DataEmissao']"],
        default="2026-06-15T10:00:00-03:00",
    )
    competencia = _xpath_text(
        root,
        [".//*[local-name()='dCompet']", ".//*[local-name()='Competencia']"],
        default=data_emissao[:10],
    )
    municipio_emissor = _xpath_text(
        root,
        [".//*[local-name()='xLocEmi']", ".//*[local-name()='cLocEmi']", ".//*[local-name()='xMun']"],
        default="São Paulo - SP",
    )

    prestador_nome = _xpath_text(
        root,
        [
            ".//*[local-name()='emit']/*[local-name()='xNome']",
            ".//*[local-name()='prest']/*[local-name()='xNome']",
            ".//*[local-name()='PrestadorServico']//*[local-name()='RazaoSocial']",
        ],
        default="EMPRESA PRESTADORA DE SERVICOS LTDA",
    )
    prestador_doc = _xpath_text(
        root,
        [
            ".//*[local-name()='emit']/*[local-name()='CNPJ']",
            ".//*[local-name()='prest']/*[local-name()='CNPJ']",
            ".//*[local-name()='PrestadorServico']//*[local-name()='Cnpj']",
        ],
        default="12.345.678/0001-90",
    )
    prestador_im = _xpath_text(
        root,
        [
            ".//*[local-name()='emit']/*[local-name()='IM']",
            ".//*[local-name()='prest']/*[local-name()='IM']",
            ".//*[local-name()='PrestadorServico']//*[local-name()='InscricaoMunicipal']",
        ],
        default="ISENTO",
    )
    prestador_logr = _xpath_text(
        root,
        [".//*[local-name()='emit']//*[local-name()='xLgr']", ".//*[local-name()='prest']//*[local-name()='xLgr']"],
        default="Av. Paulista, 1000",
    )
    prestador_uf = _xpath_text(
        root,
        [".//*[local-name()='emit']//*[local-name()='UF']", ".//*[local-name()='prest']//*[local-name()='UF']"],
        default="SP",
    )
    prestador_endereco = f"{prestador_logr} - {municipio_emissor}/{prestador_uf}"

    tomador_nome = _xpath_text(
        root,
        [
            ".//*[local-name()='toma']/*[local-name()='xNome']",
            ".//*[local-name()='TomadorServico']//*[local-name()='RazaoSocial']",
        ],
        default="TOMADOR DE SERVICOS S.A.",
    )
    tomador_doc = _xpath_text(
        root,
        [
            ".//*[local-name()='toma']/*[local-name()='CNPJ']",
            ".//*[local-name()='toma']/*[local-name()='CPF']",
            ".//*[local-name()='TomadorServico']//*[local-name()='Cnpj']",
            ".//*[local-name()='TomadorServico']//*[local-name()='Cpf']",
        ],
        default="98.765.432/0001-10",
    )
    tomador_logr = _xpath_text(
        root,
        [".//*[local-name()='toma']//*[local-name()='xLgr']"],
        default="Rua Funchal, 500 - São Paulo/SP",
    )

    codigo_tributacao = _xpath_text(
        root,
        [".//*[local-name()='cTribNac']", ".//*[local-name()='ItemListaServico']"],
        default="01.07.01",
    )
    codigo_nbs = _xpath_text(
        root,
        [".//*[local-name()='cNBS']", ".//*[local-name()='NBS']"],
        default="115021000",
    )
    descricao_servico = _xpath_text(
        root,
        [".//*[local-name()='xDescServ']", ".//*[local-name()='Discriminacao']"],
        default="Prestação de serviços técnicos especializados de tecnologia e consultoria fiscal.",
    )

    valor_servico = _xpath_text(
        root,
        [".//*[local-name()='vServ']", ".//*[local-name()='ValorServicos']"],
        default="1000.00",
    )
    valor_desconto = _xpath_text(
        root,
        [".//*[local-name()='vDescIncond']", ".//*[local-name()='DescontoIncondicionado']"],
        default="0.00",
    )
    base_iss = _xpath_text(
        root,
        [".//*[local-name()='valores']/*[local-name()='vBC']", ".//*[local-name()='BaseCalculo']"],
        default=valor_servico,
    )
    aliquota_iss = _xpath_text(
        root,
        [".//*[local-name()='pAliqAplic']", ".//*[local-name()='Aliquota']"],
        default="2.00",
    )
    valor_iss = _xpath_text(
        root,
        [".//*[local-name()='vISSQN']", ".//*[local-name()='ValorIss']"],
        default="20.00",
    )
    valor_liquido = _xpath_text(
        root,
        [".//*[local-name()='vLiq']", ".//*[local-name()='ValorLiquidoNfse']"],
        default=valor_servico,
    )

    ibscbs_cst = _xpath_text(root, [".//*[local-name()='IBSCBS']/*[local-name()='CST']"], default="") or None
    ibscbs_cclasstrib = _xpath_text(root, [".//*[local-name()='IBSCBS']/*[local-name()='cClassTrib']"], default="") or None
    ibscbs_vbc = _xpath_text(root, [".//*[local-name()='gIBSCBS']/*[local-name()='vBC']"], default="") or None
    ibscbs_vcbs = _xpath_text(root, [".//*[local-name()='gCBS']/*[local-name()='vCBS']"], default="") or None
    ibscbs_vibsuf = _xpath_text(root, [".//*[local-name()='gIBSUF']/*[local-name()='vIBSUF']"], default="") or None
    ibscbs_vibsmun = _xpath_text(root, [".//*[local-name()='gIBSMun']/*[local-name()='vIBSMun']"], default="") or None

    return NfseDocumentData(
        numero=numero,
        chave_acesso=chave,
        data_emissao=data_emissao,
        competencia=competencia,
        municipio_emissor=municipio_emissor,
        prestador_nome=prestador_nome,
        prestador_doc=prestador_doc,
        prestador_im=prestador_im,
        prestador_endereco=prestador_endereco,
        tomador_nome=tomador_nome,
        tomador_doc=tomador_doc,
        tomador_endereco=tomador_logr,
        codigo_tributacao=codigo_tributacao,
        codigo_nbs=codigo_nbs,
        descricao_servico=descricao_servico,
        valor_servico=valor_servico,
        valor_desconto=valor_desconto,
        base_iss=base_iss,
        aliquota_iss=aliquota_iss,
        valor_iss=valor_iss,
        valor_liquido=valor_liquido,
        ibscbs_cst=ibscbs_cst,
        ibscbs_cclasstrib=ibscbs_cclasstrib,
        ibscbs_vbc=ibscbs_vbc,
        ibscbs_vcbs=ibscbs_vcbs,
        ibscbs_vibsuf=ibscbs_vibsuf,
        ibscbs_vibsmun=ibscbs_vibsmun,
    )


def generate_danfse_pdf(xml_content: str, stc: int = 0, canhoto: bool = False) -> bytes:
    """Render a real DANFSe PDF document from NFS-e XML.

    Args:
        xml_content: NFS-e XML payload.
        stc: Document status code: 0=Normal, 1=Cancelada (watermark), 2=Substituída (watermark).
        canhoto: Whether to render the tear-off receipt header.
    """
    data = parse_nfse_xml(xml_content)

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()
    pdf.set_draw_color(60, 72, 88)

    # Optional tear-off receipt (canhoto)
    if canhoto:
        pdf.set_fill_color(245, 247, 250)
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(
            0,
            6,
            _pdf_safe(
                f"CANHOTO DE RECEBIMENTO DA NFS-e N. {data.numero}  |  VALOR LIQUIDO: {_fmt_brl(data.valor_liquido)}"
            ),
            border="LTR",
            new_x="LMARGIN",
            new_y="NEXT",
            fill=True,
        )
        pdf.set_font("Helvetica", "", 7.5)
        pdf.cell(
            130,
            7,
            _pdf_safe(f"RECEBEMOS DE {data.prestador_nome[:48]} OS SERVICOS CONSTANTES DESTA NFS-e."),
            border="LB",
        )
        pdf.cell(30, 7, "DATA: ____/____/______", border="B")
        pdf.cell(0, 7, "ASSINATURA: ______________", border="RB", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)
        y_dash = pdf.get_y()
        pdf.set_dash_pattern(dash=2, gap=2)
        pdf.line(10, y_dash, 200, y_dash)
        pdf.set_dash_pattern()
        pdf.ln(3)

    # Official DANFSe Header
    pdf.set_fill_color(19, 41, 75)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(
        0,
        9,
        _pdf_safe("DANFSe - DOCUMENTO AUXILIAR DA NFS-e (PADRAO NACIONAL)"),
        border=1,
        new_x="LMARGIN",
        new_y="NEXT",
        align="C",
        fill=True,
    )
    pdf.set_font("Helvetica", "", 8)
    status_label = {0: "AUTORIZADA", 1: "CANCELADA", 2: "SUBSTITUIDA"}.get(stc, "AUTORIZADA")
    pdf.cell(
        0,
        6,
        _pdf_safe(f"Reforma Tributaria LC 214/2025 & NT 2026.005  |  Situacao: {status_label}"),
        border="LRB",
        new_x="LMARGIN",
        new_y="NEXT",
        align="C",
        fill=True,
    )
    pdf.set_text_color(20, 20, 20)
    pdf.ln(2)

    # Identification block
    pdf.set_fill_color(238, 242, 247)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.cell(40, 6, "NUMERO DA NFS-e", border=1, fill=True)
    pdf.cell(50, 6, "DATA / HORA EMISSAO", border=1, fill=True)
    pdf.cell(35, 6, "COMPETENCIA", border=1, fill=True)
    pdf.cell(0, 6, "MUNICIPIO EMISSOR", border=1, fill=True, new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 8.5)
    pdf.cell(40, 7, _pdf_safe(data.numero), border=1)
    pdf.cell(50, 7, _pdf_safe(data.data_emissao[:19]), border=1)
    pdf.cell(35, 7, _pdf_safe(data.competencia), border=1)
    pdf.cell(0, 7, _pdf_safe(data.municipio_emissor[:32]), border=1, new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(0, 6, _pdf_safe(f"CHAVE DE ACESSO: {data.chave_acesso}"), border=1, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # Prestador de Serviços
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 6, "PRESTADOR DE SERVICOS", border=1, fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 8.5)
    pdf.cell(125, 6, _pdf_safe(f"Razao Social: {data.prestador_nome}"), border="LR")
    pdf.cell(0, 6, _pdf_safe(f"CNPJ/CPF: {data.prestador_doc}"), border="R", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(125, 6, _pdf_safe(f"Endereco: {data.prestador_endereco}"), border="LRB")
    pdf.cell(0, 6, _pdf_safe(f"Insc. Municipal: {data.prestador_im}"), border="RB", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # Tomador de Serviços
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 6, "TOMADOR DE SERVICOS", border=1, fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 8.5)
    pdf.cell(125, 6, _pdf_safe(f"Nome / Razao Social: {data.tomador_nome}"), border="LR")
    pdf.cell(0, 6, _pdf_safe(f"CNPJ/CPF: {data.tomador_doc}"), border="R", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, _pdf_safe(f"Endereco: {data.tomador_endereco}"), border="LRB", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # Discriminação do Serviço
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 6, "DISCRIMINACAO DO SERVICO E CLASSIFICACAO FISCAL", border=1, fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 8.5)
    pdf.cell(95, 6, _pdf_safe(f"Codigo Tributacao Nacional (cTribNac): {data.codigo_tributacao}"), border=1)
    pdf.cell(0, 6, _pdf_safe(f"Codigo NBS: {data.codigo_nbs}"), border=1, new_x="LMARGIN", new_y="NEXT")
    pdf.multi_cell(0, 5.5, _pdf_safe(data.descricao_servico), border=1)
    pdf.ln(3)

    # Valores e ISSQN
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 6, "VALORES DA OPERACAO E ISSQN", border=1, fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(38, 6, "VALOR SERVICO", border=1)
    pdf.cell(38, 6, "DESCONTO", border=1)
    pdf.cell(38, 6, "BASE ISSQN", border=1)
    pdf.cell(38, 6, "ALIQ. / ISSQN", border=1)
    pdf.cell(0, 6, "VALOR LIQUIDO", border=1, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 8.5)
    pdf.cell(38, 7, _pdf_safe(_fmt_brl(data.valor_servico)), border=1)
    pdf.cell(38, 7, _pdf_safe(_fmt_brl(data.valor_desconto)), border=1)
    pdf.cell(38, 7, _pdf_safe(_fmt_brl(data.base_iss)), border=1)
    pdf.cell(38, 7, _pdf_safe(f"{data.aliquota_iss}% / {_fmt_brl(data.valor_iss)}"), border=1)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.cell(0, 7, _pdf_safe(_fmt_brl(data.valor_liquido)), border=1, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # IBS / CBS Block (Reforma Tributária LC 214/2025)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 6, "TRIBUTOS DA REFORMA TRIBUTARIA - IBS / CBS (LC 214/2025)", border=1, fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 8.5)
    if data.ibscbs_cst or data.ibscbs_vbc:
        pdf.cell(35, 7, _pdf_safe(f"CST: {data.ibscbs_cst or '-'}"), border=1)
        pdf.cell(45, 7, _pdf_safe(f"cClassTrib: {data.ibscbs_cclasstrib or '-'}"), border=1)
        pdf.cell(36, 7, _pdf_safe(f"vBC: {_fmt_brl(data.ibscbs_vbc or '0')}"), border=1)
        pdf.cell(37, 7, _pdf_safe(f"vCBS: {_fmt_brl(data.ibscbs_vcbs or '0')}"), border=1)
        pdf.cell(
            0,
            7,
            _pdf_safe(f"IBS UF/Mun: {_fmt_brl(data.ibscbs_vibsuf or '0')} / {_fmt_brl(data.ibscbs_vibsmun or '0')}"),
            border=1,
            new_x="LMARGIN",
            new_y="NEXT",
        )
    else:
        pdf.cell(
            0,
            7,
            _pdf_safe("Grupo <IBSCBS> nao destacado no XML da NFS-e (emissao padrao ou optante DAS)."),
            border=1,
            new_x="LMARGIN",
            new_y="NEXT",
        )

    pdf.ln(6)
    pdf.set_font("Helvetica", "I", 7.5)
    pdf.set_text_color(90, 98, 110)
    pdf.cell(
        0,
        5,
        _pdf_safe("Documento gerado pela API Gateway Unificada da Calculadora RTC (modo Sandbox deterministico compativel com calculadora-rtc-gerador-danfse)."),
        align="C",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    # Watermark for stc=1 (Cancelada) or stc=2 (Substituída)
    if stc in (1, 2):
        watermark_text = "NFS-e CANCELADA" if stc == 1 else "NFS-e SUBSTITUIDA"
        if stc == 1:
            pdf.set_text_color(210, 45, 45)
        else:
            pdf.set_text_color(215, 125, 20)
        pdf.set_font("Helvetica", "B", 46)
        with pdf.rotation(angle=35, x=105, y=148):
            pdf.set_xy(15, 138)
            pdf.cell(180, 20, _pdf_safe(watermark_text), align="C")

    raw_bytes = pdf.output()
    return bytes(raw_bytes)

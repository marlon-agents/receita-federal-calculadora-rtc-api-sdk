"""Typer CLI (`rfb-rtc`) for the RFB RTC Unified API Gateway & Sandbox Engine."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

import typer
import uvicorn
from rich.console import Console
from rich.table import Table

from rfb_rtc_gateway.schemas.rfb_contracts import (
    AliquotasNominaisInput,
    BaseUnificadaRequest,
    CompararRegimesRequest,
    RegimeGeralItem,
    RegimeGeralRequest,
)
from rfb_rtc_gateway.services.sandbox_engine import SandboxEngine
from rfb_rtc_sdk.client import RfbRtcClient, RfbRtcError, RfbRtcValidationError

app = typer.Typer(
    name="rfb-rtc",
    help="CLI oficial da API Gateway Unificada — Calculadora RTC da Receita Federal (LC 214/2025 e NT 2026.005).",
    no_args_is_help=True,
)
console = Console()


@app.command("serve")
def serve(
    host: str = typer.Option("0.0.0.0", "--host", help="Endereço de escuta do servidor FastAPI"),
    port: int = typer.Option(8000, "--port", help="Porta HTTP"),
    mode: str = typer.Option("auto", "--mode", help="Modo do motor: auto | live | sandbox"),
    reload: bool = typer.Option(False, "--reload", help="Ativar recarregamento automático em desenvolvimento"),
) -> None:
    """Inicia o servidor FastAPI da API Gateway Unificada da Calculadora RTC."""
    os.environ["RFB_MODE"] = mode
    console.print(f"[bold cyan]API Gateway RTC (RFB)[/bold cyan] iniciando em http://{host}:{port} (RFB_MODE={mode})")
    uvicorn.run("rfb_rtc_gateway.app:app", host=host, port=port, reload=reload)


@app.command("health")
def health(
    url: str = typer.Option("http://localhost:8000", "--url", envvar="RFB_GATEWAY_URL"),
    api_key: Optional[str] = typer.Option(None, "--api-key", envvar="GATEWAY_API_KEY"),
    as_json: bool = typer.Option(False, "--json", help="Imprimir JSON bruto"),
) -> None:
    """Verifica a saúde do Gateway e a conectividade com os 3 serviços oficiais da RFB."""
    try:
        with RfbRtcClient(base_url=url, api_key=api_key) as client:
            res = client.health()
    except Exception as exc:
        console.print(f"[bold red]Erro ao consultar /health:[/bold red] {exc}")
        raise typer.Exit(code=1) from exc

    if as_json:
        typer.echo(res.model_dump_json(indent=2))
        return

    console.print(
        f"[bold green]Status:[/bold green] {res.status} | "
        f"[bold]Configurado:[/bold] {res.configuredMode} | "
        f"[bold]Efetivo:[/bold] {res.effectiveMode}"
    )
    if res.services:
        table = Table(title="Serviços Oficiais RFB")
        table.add_column("Serviço", style="cyan")
        table.add_column("URL")
        table.add_column("Online")
        table.add_column("Latência (ms)")
        for svc in res.services:
            table.add_row(
                svc.name,
                svc.url,
                "[green]SIM[/green]" if svc.reachable else "[yellow]NÃO (sandbox)[/yellow]",
                str(svc.latencyMs or "-"),
            )
        console.print(table)


@app.command("calcular")
def calcular(
    ncm: Optional[str] = typer.Option(None, "--ncm", help="Código NCM de 8 dígitos (ex: 10063021, 22030000)"),
    nbs: Optional[str] = typer.Option(None, "--nbs", help="Código NBS de 9 dígitos (ex: 122011200)"),
    cst: str = typer.Option("000", "--cst", help="CST IBS/CBS (ex: 000, 200)"),
    cclasstrib: str = typer.Option("000001", "--cclasstrib", help="Código cClassTrib (ex: 000001, 200003, 200028)"),
    base: float = typer.Option(1000.0, "--base", help="Base de cálculo em R$"),
    uf: str = typer.Option("SP", "--uf", help="Sigla da UF"),
    municipio: int = typer.Option(3550308, "--municipio", help="Código IBGE do município"),
    ano: int = typer.Option(2026, "--ano", help="Ano do fato gerador (2026..2033)"),
    cbs: Optional[float] = typer.Option(None, "--cbs", help="Override alíquota nominal CBS (%)"),
    ibs_uf: Optional[float] = typer.Option(None, "--ibs-uf", help="Override alíquota nominal IBS UF (%)"),
    ibs_mun: Optional[float] = typer.Option(None, "--ibs-mun", help="Override alíquota nominal IBS Mun (%)"),
    file: Optional[Path] = typer.Option(None, "--file", help="Arquivo JSON no formato RegimeGeralRequest"),
    local: bool = typer.Option(True, "--local/--remote", help="Executar localmente no Sandbox ou via Gateway HTTP"),
    url: str = typer.Option("http://localhost:8000", "--url", envvar="RFB_GATEWAY_URL"),
    api_key: Optional[str] = typer.Option(None, "--api-key", envvar="GATEWAY_API_KEY"),
    as_json: bool = typer.Option(False, "--json", help="Imprimir resposta JSON"),
) -> None:
    """Calcula IBS, CBS e Imposto Seletivo (Regime Geral - LC 214/2025)."""
    if file is not None:
        raw = json.loads(file.read_text(encoding="utf-8"))
        req = RegimeGeralRequest.model_validate(raw)
    else:
        aliq = (
            AliquotasNominaisInput(cbs=cbs, ibsUf=ibs_uf, ibsMun=ibs_mun)
            if any(v is not None for v in (cbs, ibs_uf, ibs_mun))
            else None
        )
        req = RegimeGeralRequest(
            dhFatoGerador=f"{ano}-06-15T10:00:00-03:00",
            municipio=municipio,
            uf=uf,
            itens=[
                RegimeGeralItem(
                    numero=1,
                    ncm=ncm or ("84713012" if not nbs else None),
                    nbs=nbs,
                    cst=cst,
                    cClassTrib=cclasstrib,
                    baseCalculo=base,
                    aliquotasNominais=aliq,
                )
            ],
        )

    if local:
        res = SandboxEngine().calcular_regime_geral(req)
    else:
        with RfbRtcClient(base_url=url, api_key=api_key) as client:
            res = client.calcular_regime_geral(req)

    if as_json:
        typer.echo(res.model_dump_json(indent=2))
        return

    table = Table(title=f"Regime Geral LC 214/2025 ({res.uf} | {res.dhFatoGerador[:4]})")
    table.add_column("Item")
    table.add_column("Estado")
    table.add_column("vBC (R$)", justify="right")
    table.add_column("vIS (R$)", justify="right")
    table.add_column("vCBS (R$)", justify="right")
    table.add_column("vIBS (R$)", justify="right")
    table.add_column("Detalhes")

    for obj in res.objetos:
        if obj.tribCalc:
            tc = obj.tribCalc
            table.add_row(
                str(obj.nObj),
                f"[green]{obj.estadoItem}[/green]",
                f"{tc.vBC:.2f}",
                f"{tc.gIS.vIS:.2f}" if tc.gIS else "0.00",
                f"{tc.gIBSCBS.gCBS.vCBS:.2f}",
                f"{tc.gIBSCBS.vIBS:.2f}",
                f"Red. {tc.reducaoAliquota:.0f}% | {tc.CST}/{tc.cClassTrib}",
            )
        else:
            err_txt = "; ".join(f"{e.codigo}: {e.mensagem}" for e in obj.erros)
            table.add_row(str(obj.nObj), f"[red]{obj.estadoItem}[/red]", "-", "-", "-", "-", err_txt)

    console.print(table)
    console.print(
        f"[bold]Total Tributos:[/bold] R$ {res.total.vTotalTributos:.2f} "
        f"(CBS: R$ {res.total.vCBS:.2f} | IBS: R$ {res.total.vIBS:.2f} | IS: R$ {res.total.vIS:.2f})"
    )


@app.command("comparar")
def comparar(
    base: float = typer.Option(10000.0, "--base", help="Valor da operação em R$"),
    ncm: Optional[str] = typer.Option(None, "--ncm"),
    nbs: Optional[str] = typer.Option("115021000", "--nbs"),
    anexo: str = typer.Option("V", "--anexo", help="Anexo Simples Nacional (I..V)"),
    fator_r: Optional[float] = typer.Option(0.28, "--fator-r", help="Fator R (ex: 0.28)"),
    rbt12: float = typer.Option(360000.0, "--rbt12", help="Receita bruta 12 meses"),
    ano: int = typer.Option(2026, "--ano"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Compara Regime Geral vs Simples Nacional (DAS e IBS/CBS por fora)."""
    req = CompararRegimesRequest(
        dhFatoGerador=f"{ano}-06-15T10:00:00-03:00",
        rbt12=rbt12,
        fatorR=fator_r,
        anexo=anexo,  # type: ignore[arg-type]
        itens=[
            RegimeGeralItem(
                numero=1,
                ncm=ncm,
                nbs=None if ncm else nbs,
                cst="000",
                cClassTrib="000001",
                baseCalculo=base,
            )
        ],
    )
    res = SandboxEngine().comparar_regimes(req)
    if as_json:
        typer.echo(res.model_dump_json(indent=2))
        return

    c = res.comparativo
    console.print(f"[bold cyan]Mais econômico:[/bold cyan] {c.regimeMaisEconomico}")
    console.print(
        f"Regime Geral: R$ {c.totalRegimeGeral:.2f} | "
        f"Simples DAS: R$ {c.totalSimplesDAS:.2f} | "
        f"Simples Por Fora: R$ {c.totalSimplesPorFora:.2f}"
    )
    console.print(f"[dim]{c.recomendacao}[/dim]")


@app.command("base-unificada")
def base_unificada(
    ano: int = typer.Option(2026, "--ano", help="Ano do fato gerador (2026..2033+)"),
    vprod: float = typer.Option(1000.0, "--vprod"),
    vfrete: float = typer.Option(0.0, "--vfrete"),
    vdesc: float = typer.Option(0.0, "--vdesc"),
    vis: float = typer.Option(0.0, "--vis"),
    vpis: float = typer.Option(16.5, "--vpis"),
    vcofins: float = typer.Option(76.0, "--vcofins"),
    vicms: float = typer.Option(180.0, "--vicms"),
    vfcp: float = typer.Option(20.0, "--vfcp"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Calcula a Base de Cálculo Unificada (baseRG, baseIS, baseSN) conforme vigência 2026-2033+."""
    req = BaseUnificadaRequest(
        anoFatoGerador=ano,
        vProd=vprod,
        vFrete=vfrete,
        vDesc=vdesc,
        vIS=vis,
        vPIS=vpis,
        vCOFINS=vcofins,
        vICMS=vicms,
        vFCP=vfcp,
    )
    res = SandboxEngine().calcular_base_unificada(req)
    if as_json:
        typer.echo(res.model_dump_json(indent=2))
        return

    console.print(
        f"[bold]Ano {res.anoFatoGerador}:[/bold] "
        f"baseRG=R$ {res.baseRG:.2f} | baseIS=R$ {res.baseIS:.2f} | baseSN=R$ {res.baseSN:.2f}"
    )
    for aviso in res.avisos:
        console.print(f"[yellow]Aviso:[/yellow] {aviso}")


@app.command("xml-validate")
def xml_validate(
    xml_file: Path = typer.Argument(..., exists=True, readable=True, help="Arquivo XML NT 2026.005"),
    tipo: str = typer.Option("nfe", "--tipo", help="nfe | nfce | nfse"),
    subtipo: str = typer.Option("grupo", "--subtipo", help="grupo | nota"),
    local: bool = typer.Option(True, "--local/--remote"),
    url: str = typer.Option("http://localhost:8000", "--url", envvar="RFB_GATEWAY_URL"),
    api_key: Optional[str] = typer.Option(None, "--api-key", envvar="GATEWAY_API_KEY"),
) -> None:
    """Valida um arquivo XML contendo grupos <IBSCBS> e <IS> (NT 2026.005)."""
    content = xml_file.read_text(encoding="utf-8")
    if local:
        errors = SandboxEngine().validar_xml(content, tipo=tipo, subtipo=subtipo)
        if not errors:
            console.print("[bold green]XML válido (true).[/bold green]")
            return
        for err in errors:
            console.print(f"[red][{err.codigo}] L{err.linha}:C{err.coluna} — {err.mensagem}[/red]")
        raise typer.Exit(code=1)

    try:
        with RfbRtcClient(base_url=url, api_key=api_key) as client:
            client.validar_xml(content, tipo=tipo, subtipo=subtipo)
        console.print("[bold green]XML válido (true).[/bold green]")
    except RfbRtcValidationError as exc:
        for err in exc.erros:
            console.print(f"[red][{err.codigo}] L{err.linha}:C{err.coluna} — {err.mensagem}[/red]")
        raise typer.Exit(code=1) from exc
    except RfbRtcError as exc:
        console.print(f"[bold red]Erro:[/bold red] {exc}")
        raise typer.Exit(code=1) from exc


@app.command("danfse")
def danfse(
    xml_file: Path = typer.Argument(..., exists=True, readable=True, help="Arquivo XML da NFS-e"),
    output: Path = typer.Option(Path("danfse.pdf"), "--output", "-o", help="Caminho do PDF de saída"),
    stc: int = typer.Option(0, "--stc", min=0, max=2, help="0=Normal, 1=Cancelada, 2=Substituída"),
    canhoto: bool = typer.Option(False, "--canhoto", help="Incluir canhoto destacável"),
) -> None:
    """Gera o PDF DANFSe a partir de um arquivo XML NFS-e Padrão Nacional."""
    content = xml_file.read_text(encoding="utf-8")
    pdf_bytes = SandboxEngine().gerar_danfse_pdf(content, stc=stc, canhoto=canhoto)
    output.write_bytes(pdf_bytes)
    console.print(f"[bold green]DANFSe gerado com sucesso:[/bold green] {output} ({len(pdf_bytes)} bytes)")


@app.command("dados-abertos")
def dados_abertos(
    recurso: str = typer.Argument(..., help="ncm|nbs|cst|cclasstrib|aliquotas|atividades-simples|fundamentacoes|erros"),
    q: Optional[str] = typer.Option(None, "--q", help="Filtro textual"),
    codigo: Optional[str] = typer.Option(None, "--codigo", help="Filtro por código exato"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Consulta as tabelas oficiais de Dados Abertos LC 214/2025 & NT 2026.005."""
    res = SandboxEngine().dados_abertos(recurso, params={"q": q, "codigo": codigo})
    if as_json:
        typer.echo(res.model_dump_json(indent=2))
        return

    console.print(f"[bold cyan]Dados Abertos ({res.recurso})[/bold cyan] — {res.total} registro(s)")
    for item in res.itens[:20]:
        key = item.get("codigo") or item.get("anexo") or item.get("uf") or item.get("ano") or "-"
        desc = item.get("descricao") or item.get("nome") or item.get("tema") or item.get("fase") or ""
        console.print(f"  [bold]{key}[/bold]: {desc}")


if __name__ == "__main__":
    app()

# API Gateway Unificada, SDK Python/TypeScript e CLI — Calculadora RTC da Receita Federal (Reforma Tributária LC 214/2025)

**Gateway FastAPI, SDK Python (`rfb_rtc_sdk`), SDK TypeScript (`@rfb-rtc/sdk`) e CLI (`rfb-rtc`) compatíveis com a Calculadora RTC da Receita Federal do Brasil: CBS, IBS, Imposto Seletivo (IS), Simples Nacional, Base Unificada, XML (NT 2026.005) e DANFSe PDF.**

[![Landing Page](https://img.shields.io/badge/Landing%20Page-GitHub%20Pages-0ea5e9?style=for-the-badge)](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-api-sdk/)
[![CI](https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-api-sdk/actions/workflows/ci.yml/badge.svg)](https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-api-sdk/actions/workflows/ci.yml)
[![Compatível Receita Federal](https://img.shields.io/badge/Receita%20Federal-Compat%C3%ADvel%20RTC-10b981?style=for-the-badge)](https://github.com/ReceitaFederal)
[![Reforma Tributária](https://img.shields.io/badge/LC%20214%2F2025-NT%202026.005-f59e0b?style=for-the-badge)](#cobertura-tributária-lc-2142025-e-nt-2026005)
[![Licença: MIT](https://img.shields.io/badge/Licen%C3%A7a-MIT-22c55e?style=for-the-badge)](LICENSE)

## Prévia

[![Prévia da landing page](docs/3-landing.png)](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-api-sdk/)

> **Projeto open source independente (MIT), sem vínculo com a Receita Federal.** Usa as calculadoras abertas da Receita e não substitui consultoria tributária.

> **Página de Apresentação Interativa (GitHub Pages):** [https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-api-sdk/](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-api-sdk/)

**API Gateway unificada de produção em FastAPI + SDK Python (`rfb_rtc_sdk`) + SDK TypeScript (`@rfb-rtc/sdk`) + CLI (`rfb-rtc`) + orquestração Docker Compose** integrando os **3 repositórios oficiais de código aberto da Reforma Tributária da Receita Federal do Brasil** (LC 214/2025 e NT 2026.005):

1. **`calculadora-rtc-regime-regular`** (`http://localhost:8080/api/calculadora`) — IBS, CBS, Imposto Seletivo, Base Unificada, XML NT 2026.005 e Dados Abertos.
2. **`calculadora-rtc-simples-nacional`** (`http://localhost:8082/api`) — Observabilidade Simples Nacional, Cálculo Não-Assistido (`tpDoc=91`), Fator R, Sublimite e diagnósticos `VSN-001`..`VSN-040`.
3. **`calculadora-rtc-gerador-danfse`** (`http://localhost:8081`) — Geração de DANFSe em PDF a partir do XML Padrão Nacional NFS-e com marca d'água (`stc=0|1|2`) e canhoto destacável.

---

## Ecossistema Completo — Suíte Receita Federal (4 Repositórios)

Esta suíte de código aberto estende os projetos oficiais publicados em [github.com/ReceitaFederal](https://github.com/ReceitaFederal) com quatro soluções complementares e 100% em Português do Brasil:

| Projeto | Função Principal | Repositório GitHub | Landing Page (GitHub Pages) |
| :--- | :--- | :--- | :--- |
| **API Gateway & SDKs** *(este repositório)* | API Gateway Unificada (FastAPI), SDK Python/TypeScript e CLI `rfb-rtc` | [receita-federal-calculadora-rtc-api-sdk](https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-api-sdk) | [Acessar Página](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-api-sdk/) |
| **Copiloto Fiscal IA & MCP** | Servidor MCP com 10 ferramentas determinísticas e Copiloto sem alucinação | [receita-federal-calculadora-rtc-copiloto-mcp](https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-copiloto-mcp) | [Acessar Página](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-copiloto-mcp/) |
| **Auditor Fiscal em Lote** | Auditoria de XML/ZIP/CSV/Excel, curva 2026–2033 e relatórios HTML/PDF/CSV | [receita-federal-calculadora-rtc-auditor-lote](https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-auditor-lote) | [Acessar Página](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-auditor-lote/) |
| **Simulador Web Full-Stack** | Comparador Regime Geral vs Simples, Base Unificada, Dados Abertos, XML e DANFSe | [receita-federal-calculadora-rtc-simulador-web](https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-simulador-web) | [Acessar Página](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-simulador-web/) |

---

## Arquitetura & Motor Híbrido (`RFB_MODE=auto|live|sandbox`)

```mermaid
flowchart LR
    Clients["ERP / SDK Python / SDK TypeScript / CLI rfb-rtc"] -->|HTTP + X-API-Key| GW["API Gateway FastAPI (:8000)"]
    GW --> Router["HybridRouterService + TTLCache"]
    Router -->|"RFB_MODE=live ou auto"| Live["RFBLiveClient (httpx Async + Retries)"]
    Router -->|"Fallback ou RFB_MODE=sandbox"| Sandbox["SandboxEngine (LC 214/2025 + lxml + fpdf2)"]
    Live --> RG["calculadora-rtc-regime-regular (:8080)"]
    Live --> SN["calculadora-rtc-simples-nacional (:8082)"]
    Live --> DF["calculadora-rtc-gerador-danfse (:8081)"]
```

| Modo (`RFB_MODE`) | Comportamento | Header de Resposta |
| :--- | :--- | :--- |
| **`auto`** *(padrão)* | Tenta chamar os 3 serviços oficiais da RFB com retries e propagação de headers (`X-Request-ID`, `X-Correlation-ID`); se indisponíveis, executa automaticamente o motor determinístico Sandbox LC 214/2025. | `X-RFB-Engine-Mode: live` ou `sandbox` |
| **`live`** | Exige os serviços oficiais da RFB em execução; retorna `HTTP 503` se indisponíveis. | `X-RFB-Engine-Mode: live` |
| **`sandbox`** | Executa 100% localmente sem Java 25, Go 1.27 ou Docker, preservando fielmente todos os contratos RFB. | `X-RFB-Engine-Mode: sandbox` |

> **Observação:** Também é possível sobrescrever o modo por requisição via header `X-RFB-Mode: auto|live|sandbox`. Os 8 endpoints de Dados Abertos utilizam `cachetools.TTLCache` com sinalização `X-RFB-Cache: HIT|MISS`.

---

## Cobertura Tributária (LC 214/2025 e NT 2026.005)

- **Regime Geral (`/v1/regime-geral/calcular` e `/observabilidade`)**:
  - **Cesta Básica Nacional** (`NCM 10063021`, `cClassTrib 200003`, `CST 200`): redução de **-100%** (alíquota efetiva zero) com `memoriaCalculo`.
  - **Educação e Saúde** (`NBS 122011200`, `cClassTrib 200028`, `CST 200`): redução de **-60%** nas alíquotas nominais de CBS, IBS UF e IBS Mun.
  - **Imposto Seletivo** (`NCM 22030000`, `cClassTrib 000001`): calcula `vIS` (ad valorem + ad rem) e aplica **LC 214/2025 Art. 12 §1º inc. II** — `Base CBS/IBS = Base IS + vIS`.
  - **Validação de Inconsistência NCM x cClassTrib** (`NCM 02013000` com `cClassTrib 200035`): retorna `estadoItem: "INCONSISTENCIA_ENTRADA"` com diagnóstico oficial **`REG-011`** e sugestão corretiva (`200003`).
- **Simples Nacional (`/v1/simples-nacional/observabilidade` e `/nao-assistido`)**:
  - Suporte completo a `CRT` (`1..4`), `tpRegimeIBSCBS` (`1=DAS`, `2=Por fora`), `tpEnteGov`, `tpDoc=91`, `opSimpNac`, `regApIBSCBSSN`, `regApTribSN` e `aliquotasEfetivas` (`fatorR`, `impedimentoSublimite`, `anexoI..V`).
  - Reenquadramento automático pelo **Fator R >= 28%** (Anexo V → Anexo III), tratamento de sublimite R$ 3,6M e diagnósticos **`VSN-001`..`VSN-040`**.
- **Comparador de Regimes (`/v1/comparar-regimes`)**:
  - Compara lado a lado **Regime Geral**, **Simples Nacional no DAS** e **Simples Nacional com IBS/CBS por fora**, calculando economia e crédito B2B transferível.
- **Base de Cálculo Unificada (`/v1/base-calculo/unificada`)**:
  - **`2026`**: deduz `vPIS`, `vCOFINS`, `vICMS` e `vFCP`.
  - **`2027–2032`**: ignora `vPIS`/`vCOFINS` (extintos) com `avisos` explícitos; mantém dedução de `vICMS`/`vFCP`.
  - **`2033+`**: ignora `vPIS`/`vCOFINS`/`vICMS`/`vFCP` com `avisos` de vigência plena.
  - Retorna `baseRG` (`baseIS + vIS`), `baseIS` e `baseSN`.
- **Estúdio XML NT 2026.005 (`/v1/xml/generate` e `/v1/xml/validate`)**:
  - Geração e validação estrutural/sintática via `lxml` para grupos `<IBSCBS>` e `<IS>`; `/v1/xml/validate` retorna `true` (HTTP 200) ou HTTP 422 com `linha` e `coluna` exatas.
- **Gerador DANFSe PDF (`/v1/danfse/pdf?stc=0|1|2&canhoto=true|false`)**:
  - Recebe XML NFS-e (`application/xml`) e gera bytes `%PDF-` reais via `fpdf2`, com marca d'água diagonal para `stc=1` (*CANCELADA*) e `stc=2` (*SUBSTITUÍDA*) e canhoto destacável opcional.
- **Dados Abertos (`/v1/dados-abertos/{recurso}`)**:
  - `ncm`, `nbs`, `cst`, `cclasstrib`, `aliquotas`, `atividades-simples`, `fundamentacoes` e `erros`.

---

## Endpoints da API Gateway

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/health` | Status da Gateway, modo efetivo (`live`/`sandbox`), cache e probes dos 3 serviços RFB |
| `POST` | `/v1/regime-geral/calcular` | Cálculo determinístico IBS, CBS e IS (Regime Geral) |
| `POST` | `/v1/regime-geral/observabilidade` | Cálculo Regime Geral com protocolo, alertas e memória consolidada |
| `POST` | `/v1/simples-nacional/observabilidade` | Apuração e diagnósticos `VSN-*` do Simples Nacional |
| `POST` | `/v1/simples-nacional/nao-assistido` | Cálculo Não-Assistido (`tpDoc=91`), Fator R e sublimite |
| `POST` | `/v1/comparar-regimes` | Comparativo Regime Geral vs Simples DAS vs Simples Por Fora |
| `POST` | `/v1/base-calculo/unificada` | Base unificada (`baseRG`, `baseIS`, `baseSN`) com regras de transição 2026–2033+ |
| `POST` | `/v1/xml/generate` | Gera XML NT 2026.005 com grupos `<IBSCBS>` e `<IS>` |
| `POST` | `/v1/xml/validate` | Valida XML NT 2026.005 (retorna `true` ou HTTP 422 com linha/coluna) |
| `POST` | `/v1/danfse/pdf` | Converte XML NFS-e em PDF DANFSe real (`?stc=0|1|2&canhoto=true|false`) |
| `GET` | `/v1/dados-abertos/{recurso}` | Consulta tabelada com `TTLCache` (`ncm`, `nbs`, `cst`, `cclasstrib`, `aliquotas`, `atividades-simples`, `fundamentacoes`, `erros`) |

> **Autenticação Opcional:** defina `GATEWAY_API_KEY=sua-chave` no ambiente para exigir o header `X-API-Key` em todas as rotas `/v1/*` (`/health` permanece aberto para probes).

---

## Instalação Rápida (Local)

### 0. Clonar o Repositório

```bash
git clone https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-api-sdk.git
cd receita-federal-calculadora-rtc-api-sdk
```

### 1. Gateway, SDK Python e CLI (`uv` + Python 3.10+)

```powershell
uv venv .venv
uv pip install --python .venv\Scripts\python.exe -e ".[dev]"

# Iniciar a API Gateway (http://localhost:8000/docs)
.venv\Scripts\rfb-rtc serve --mode auto --port 8000

# Rodar a suíte de testes Python (29 testes) e lint Ruff
.venv\Scripts\pytest -v
.venv\Scripts\ruff check src tests
```

### 2. SDK TypeScript (`packages/ts-sdk`)

```powershell
cd packages/ts-sdk
npm install
npm run build
npm test
```

### 3. Docker Compose (API Gateway + 3 Serviços Oficiais RFB)

```bash
# Subir apenas a API Gateway em modo auto/sandbox
docker compose up --build

# Subir API Gateway + os 3 containers oficiais da Receita Federal
RFB_MODE=auto docker compose --profile rfb-official up --build
```

---

## Exemplos de Uso

### SDK Python (`rfb_rtc_sdk`)

```python
from rfb_rtc_sdk import RfbRtcClient

with RfbRtcClient(base_url="http://localhost:8000", api_key=None) as client:
    res = client.calcular_regime_geral(
        {
            "id": "nfe-2026-001",
            "dhFatoGerador": "2026-06-15T10:00:00-03:00",
            "municipio": 3550308,
            "uf": "SP",
            "itens": [
                {
                    "numero": 1,
                    "ncm": "22030000",
                    "cst": "000",
                    "cClassTrib": "000001",
                    "baseCalculo": 1000.00,
                    "aliquotasNominais": {"cbs": 8.8, "ibsUf": 12.2, "ibsMun": 5.5},
                }
            ],
        }
    )
    print("Motor utilizado:", client.last_engine_mode)
    print("IS:", res.total.vIS, "| Base CBS/IBS:", res.total.vBC, "| Total:", res.total.vTotalTributos)
```

### SDK TypeScript (`@rfb-rtc/sdk`)

```ts
import { RfbRtcClient } from "@rfb-rtc/sdk";

const client = new RfbRtcClient({
  baseUrl: "http://localhost:8000",
  apiKey: process.env.GATEWAY_API_KEY,
});

const base = await client.calcularBaseUnificada({
  anoFatoGerador: 2027,
  tipoDocumento: 55,
  natureza: "bem",
  vProd: 1000,
  vPIS: 16.5,
  vCOFINS: 76.0,
  vICMS: 180.0,
  vFCP: 20.0,
  vIS: 100.0,
});

console.log({ baseRG: base.baseRG, baseIS: base.baseIS, avisos: base.avisos });
```

### CLI (`rfb-rtc`)

```powershell
# Calcular item da Cesta Básica (-100%)
rfb-rtc calcular --ncm 10063021 --cst 200 --cclasstrib 200003 --base 1000

# Calcular Base Unificada para 2027 (PIS/COFINS extintos com aviso)
rfb-rtc base-unificada --ano 2027 --vprod 1000 --vpis 16.5 --vcofins 76 --vicms 180 --vfcp 20

# Consultar tabela de erros oficiais REG-* e VSN-*
rfb-rtc dados-abertos erros

# Gerar DANFSe PDF com marca d'água de cancelamento e canhoto
rfb-rtc danfse nota-nfse.xml --output danfse.pdf --stc 1 --canhoto
```

---

## Palavras-chave & Compatibilidade Oficial

Este repositório preserva total compatibilidade com os contratos públicos dos projetos oficiais da **Receita Federal do Brasil** ([github.com/ReceitaFederal](https://github.com/ReceitaFederal)):

- `ReceitaFederal/calculadora-rtc-regime-regular` — Cálculo de CBS, IBS e Imposto Seletivo (Regime Geral)
- `ReceitaFederal/calculadora-rtc-simples-nacional` — Observabilidade e cálculo não-assistido do Simples Nacional (`VSN-001`..`VSN-040`)
- `ReceitaFederal/calculadora-rtc-gerador-danfse` — Geração de DANFSe em PDF a partir do XML NFS-e Padrão Nacional

**Termos cobertos:** Receita Federal, Calculadora RTC, Reforma Tributária, LC 214/2025, NT 2026.005, CBS, IBS, Imposto Seletivo (IS), Simples Nacional, DANFSe, NF-e, NFC-e, NFS-e, API Gateway, FastAPI, SDK Python, SDK TypeScript, CLI.

## Contribuição, Segurança & Licença

- Consulte [CONTRIBUTING.md](CONTRIBUTING.md) para contribuir com melhorias, novos endpoints ou testes.
- Consulte [SECURITY.md](SECURITY.md) para reportar vulnerabilidades de segurança.
- Distribuído sob a licença **MIT** — consulte o arquivo [LICENSE](LICENSE).

# Guia de Contribuição

Obrigado pelo interesse em contribuir com a **API Gateway, SDKs Python/TypeScript e CLI da Calculadora RTC — Receita Federal** (`receita-federal-calculadora-rtc-api-sdk`).

## Como Contribuir

1. Faça um *fork* deste repositório e crie uma *branch* a partir da `main`:
   ```bash
   git checkout -b feat/sua-melhoria
   ```
2. Configure o ambiente local e valide todas as suítes de testes antes de enviar o *Pull Request*:
   - **Gateway FastAPI, SDK Python e CLI (Python 3.10+):**
     ```bash
     uv venv .venv
     uv pip install --python .venv/bin/python -e ".[dev]"
     .venv/bin/ruff check src tests
     .venv/bin/pytest -v
     ```
     *(No Windows PowerShell, utilize `.venv\Scripts\python.exe`, `.venv\Scripts\ruff` e `.venv\Scripts\pytest`.)*
   - **SDK TypeScript (`packages/ts-sdk`, Node.js 18+):**
     ```bash
     cd packages/ts-sdk
     npm ci
     npm run build
     npm test
     ```
3. Mantenha documentação, mensagens da CLI, comentários voltados ao usuário e guias **100% em Português do Brasil (PT-BR)**.
4. Ao alterar regras de cálculo tributário, valide a compatibilidade com os contratos da **LC 214/2025** e **NT 2026.005** e inclua testes cobrindo os cenários no `SandboxEngine` e nos clientes SDK.

## Padrão de Commits

- `feat(...)`: novo endpoint, método de SDK, comando CLI ou regra fiscal
- `fix(...)`: correção de contrato, cálculo, validação XML ou geração DANFSe PDF
- `docs(...)`: documentação, exemplos e página de apresentação (`docs/`)
- `test(...)`: ampliação de cobertura Pytest ou `node --test`
- `ci(...)`: melhorias na integração contínua

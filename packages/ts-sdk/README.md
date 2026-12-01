# `@rfb-rtc/sdk`

SDK TypeScript sem dependências de execução (baseado em `fetch` nativo) para a **API Gateway Unificada da Calculadora RTC da Receita Federal** (Reforma Tributária LC 214/2025 e NT 2026.005).

## Compilação e Testes

```bash
npm install
npm run build
npm test
```

## Uso Rápido

```ts
import { RfbRtcClient } from "@rfb-rtc/sdk";

const client = new RfbRtcClient({ baseUrl: "http://localhost:8000" });
const health = await client.health();
console.log(health.effectiveMode);
```

# `@rfb-rtc/sdk`

TypeScript SDK sem dependências de runtime (baseado em `fetch` nativo) para o **RFB RTC Unified API Gateway** (Reforma Tributária LC 214/2025 & NT 2026.005).

## Build e Testes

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

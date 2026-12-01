# Política de Segurança

## Versões Suportadas

| Versão | Suporte de Segurança |
| :--- | :--- |
| `1.x` (`main`) | Ativo |

## Como Reportar uma Vulnerabilidade

Se você identificar uma vulnerabilidade de segurança — como falhas na validação `X-API-Key`, processamento XML (`lxml`/XXE), geração de PDF DANFSe ou propagação de cabeçalhos HTTP na API Gateway — **não abra uma issue pública**.

1. Utilize a aba **Security → Report a vulnerability** (*Private Vulnerability Reporting*) neste repositório no GitHub ou contate o mantenedor em [@marlonferreira1800-hue](https://github.com/marlonferreira1800-hue).
2. Descreva o cenário de reprodução, cabeçalhos/payloads mínimos e impacto estimado.
3. Confirmaremos o recebimento em até **48 horas** para coordenação da correção.

## Recomendações para Produção

- Defina `GATEWAY_API_KEY` com uma chave forte sempre que expor a API Gateway em rede externa.
- Publique o serviço atrás de TLS (HTTPS) com *rate limiting* e logs de auditoria por `X-Request-ID`.
- Nunca versione arquivos `.env` com credenciais reais.

## Aviso Legal Tributário

Este software é um projeto independente de código aberto compatível com os contratos públicos da Calculadora RTC da Receita Federal (**LC 214/2025** e **NT 2026.005**), sem vínculo institucional oficial com a RFB.

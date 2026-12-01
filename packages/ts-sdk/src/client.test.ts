import assert from "node:assert/strict";
import http from "node:http";
import test from "node:test";
import {
  RfbRtcAuthError,
  RfbRtcClient,
  RfbRtcValidationError,
} from "./index.js";

test("calcularRegimeGeral envia payload correto, X-API-Key e captura X-RFB-Engine-Mode", async () => {
  let capturedUrl = "";
  let capturedKey = "";
  let capturedBody = "";

  const mockFetch: typeof fetch = async (input, init) => {
    capturedUrl = String(input);
    const headers = init?.headers as Record<string, string>;
    capturedKey = headers["X-API-Key"] ?? "";
    capturedBody = String(init?.body ?? "");
    return new Response(
      JSON.stringify({
        id: "op-ts-1",
        versao: "2026.005",
        dhFatoGerador: "2026-06-15T10:00:00-03:00",
        municipio: "3550308",
        uf: "SP",
        objetos: [
          {
            nObj: 1,
            estadoItem: "VALIDO",
            tribCalc: {
              CST: "200",
              cClassTrib: "200003",
              vBC: 1000,
              reducaoAliquota: 100,
              fundamentacaoLegal: "LC 214/2025, Art. 125 e Anexo I",
              memoriaCalculo: ["Cesta Básica -100%"],
              gIBSCBS: {
                vBC: 1000,
                gIBSUF: { pIBSUF: 0.1, pRedAliq: 100, pAliqEfet: 0, vIBSUF: 0, memoriaCalculo: "" },
                gIBSMun: { pIBSMun: 0, pRedAliq: 100, pAliqEfet: 0, vIBSMun: 0, memoriaCalculo: "" },
                gCBS: { pCBS: 0.9, pRedAliq: 100, pAliqEfet: 0, vCBS: 0, memoriaCalculo: "" },
                vIBS: 0,
                vTotalIBSCBS: 0,
              },
            },
            erros: [],
          },
        ],
        total: {
          vBC: 1000,
          vCBS: 0,
          vIBSUF: 0,
          vIBSMun: 0,
          vIBS: 0,
          vIS: 0,
          vTotalTributos: 0,
          itensValidos: 1,
          itensComInconsistencia: 0,
        },
      }),
      {
        status: 200,
        headers: {
          "Content-Type": "application/json",
          "X-RFB-Engine-Mode": "sandbox",
        },
      },
    );
  };

  const client = new RfbRtcClient({
    baseUrl: "http://gateway.local:8000",
    apiKey: "secret-key-123",
    fetchImpl: mockFetch,
  });

  const res = await client.calcularRegimeGeral({
    id: "op-ts-1",
    uf: "SP",
    municipio: 3550308,
    itens: [
      {
        numero: 1,
        ncm: "10063021",
        cst: "200",
        cClassTrib: "200003",
        baseCalculo: 1000,
      },
    ],
  });

  assert.equal(capturedUrl, "http://gateway.local:8000/v1/regime-geral/calcular");
  assert.equal(capturedKey, "secret-key-123");
  assert.ok(capturedBody.includes("10063021"));
  assert.equal(client.lastEngineMode, "sandbox");
  assert.equal(res.total.vTotalTributos, 0);
  assert.equal(res.objetos[0].estadoItem, "VALIDO");
});

test("validarXml retorna true em XML válido e lança RfbRtcValidationError com linha/coluna em HTTP 422", async () => {
  const okClient = new RfbRtcClient({
    fetchImpl: async () =>
      new Response("true", {
        status: 200,
        headers: { "Content-Type": "application/json", "X-RFB-Engine-Mode": "sandbox" },
      }),
  });
  const ok = await okClient.validarXml("<RTCGrupoTributario/>");
  assert.equal(ok, true);

  const errClient = new RfbRtcClient({
    fetchImpl: async () =>
      new Response(
        JSON.stringify({
          valido: false,
          erros: [
            { codigo: "XML-001", mensagem: "Tag não fechada", linha: 4, coluna: 12 },
          ],
        }),
        {
          status: 422,
          headers: { "Content-Type": "application/json", "X-RFB-Engine-Mode": "sandbox" },
        },
      ),
  });

  await assert.rejects(
    async () => errClient.validarXml("<IBSCBS><broken>"),
    (err: unknown) => {
      assert.ok(err instanceof RfbRtcValidationError);
      assert.equal(err.statusCode, 422);
      assert.equal(err.erros[0].linha, 4);
      assert.equal(err.erros[0].coluna, 12);
      return true;
    },
  );
});

test("gerarDanfsePdf envia query params stc/canhoto e retorna bytes %PDF-", async () => {
  let capturedUrl = "";
  const client = new RfbRtcClient({
    baseUrl: "http://localhost:8000",
    fetchImpl: async (input) => {
      capturedUrl = String(input);
      const pdfBytes = new TextEncoder().encode("%PDF-1.4\n%mock-danfse");
      return new Response(pdfBytes, {
        status: 200,
        headers: { "Content-Type": "application/pdf", "X-RFB-Engine-Mode": "live" },
      });
    },
  });

  const bytes = await client.gerarDanfsePdf("<NFSe><infNFSe/></NFSe>", {
    stc: 1,
    canhoto: true,
  });

  assert.equal(capturedUrl, "http://localhost:8000/v1/danfse/pdf?stc=1&canhoto=true");
  assert.equal(client.lastEngineMode, "live");
  assert.equal(new TextDecoder().decode(bytes.slice(0, 5)), "%PDF-");
});

test("HTTP 401 lança RfbRtcAuthError", async () => {
  const client = new RfbRtcClient({
    fetchImpl: async () =>
      new Response(JSON.stringify({ detail: "API key inválida" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      }),
  });

  await assert.rejects(
    async () => client.dadosAbertos("ncm"),
    (err: unknown) => {
      assert.ok(err instanceof RfbRtcAuthError);
      assert.equal(err.statusCode, 401);
      return true;
    },
  );
});

test("integração HTTP real com servidor local para health, base unificada e dados abertos", async () => {
  const server = http.createServer((req, res) => {
    if (req.url === "/health") {
      res.writeHead(200, {
        "Content-Type": "application/json",
        "X-RFB-Engine-Mode": "sandbox",
      });
      res.end(
        JSON.stringify({
          status: "ok",
          version: "0.1.0",
          configuredMode: "auto",
          effectiveMode: "sandbox",
          authEnabled: false,
          cacheSize: 1,
          cacheTtlSeconds: 300,
          services: [],
        }),
      );
      return;
    }
    if (req.url?.startsWith("/v1/dados-abertos/ncm")) {
      res.writeHead(200, {
        "Content-Type": "application/json",
        "X-RFB-Engine-Mode": "sandbox",
      });
      res.end(
        JSON.stringify({
          recurso: "ncm",
          total: 1,
          versaoTabela: "2026.005",
          fonte: "LC 214/2025",
          itens: [{ codigo: "10063021", descricao: "Arroz" }],
        }),
      );
      return;
    }
    res.writeHead(404);
    res.end();
  });

  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  const address = server.address();
  assert.ok(address && typeof address === "object");

  try {
    const client = new RfbRtcClient({ baseUrl: `http://127.0.0.1:${address.port}` });
    const health = await client.health();
    assert.equal(health.status, "ok");
    assert.equal(health.effectiveMode, "sandbox");

    const ncm = await client.dadosAbertos("ncm", { codigo: "10063021" });
    assert.equal(ncm.total, 1);
    assert.equal(ncm.recurso, "ncm");
  } finally {
    await new Promise<void>((resolve, reject) =>
      server.close((err) => (err ? reject(err) : resolve())),
    );
  }
});

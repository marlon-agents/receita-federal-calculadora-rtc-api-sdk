import { RfbRtcAuthError, RfbRtcError, RfbRtcValidationError } from "./errors.js";
import type {
  BaseUnificadaRequest,
  BaseUnificadaResponse,
  CompararRegimesRequest,
  CompararRegimesResponse,
  ConfiguredEngineMode,
  DadosAbertosRecurso,
  DadosAbertosResponse,
  DanfseOptions,
  EngineMode,
  HealthResponse,
  RegimeGeralObservabilidadeResponse,
  RegimeGeralRequest,
  RegimeGeralResponse,
  SimplesNacionalNaoAssistidoRequest,
  SimplesNacionalNaoAssistidoResponse,
  SimplesNacionalObservabilidadeRequest,
  SimplesNacionalObservabilidadeResponse,
  XmlGenerateRequest,
  XmlGenerateResponse,
  XmlValidationErrorItem,
} from "./types.js";

export interface RfbRtcClientOptions {
  baseUrl?: string;
  apiKey?: string;
  engineMode?: ConfiguredEngineMode;
  timeoutMs?: number;
  fetchImpl?: typeof fetch;
}

export class RfbRtcClient {
  public readonly baseUrl: string;
  private readonly apiKey?: string;
  private readonly engineMode?: ConfiguredEngineMode;
  private readonly timeoutMs: number;
  private readonly fetchImpl: typeof fetch;
  public lastEngineMode: EngineMode | null = null;

  constructor(options: RfbRtcClientOptions = {}) {
    this.baseUrl = (options.baseUrl ?? "http://localhost:8000").replace(/\/+$/, "");
    this.apiKey = options.apiKey;
    this.engineMode = options.engineMode;
    this.timeoutMs = options.timeoutMs ?? 15_000;
    this.fetchImpl = options.fetchImpl ?? globalThis.fetch;
  }

  private buildUrl(path: string, params?: Record<string, string | number | boolean | undefined>): string {
    const url = new URL(`${this.baseUrl}${path}`);
    if (params) {
      for (const [k, v] of Object.entries(params)) {
        if (v !== undefined && v !== null && v !== "") {
          url.searchParams.set(k, String(v));
        }
      }
    }
    return url.toString();
  }

  private buildHeaders(extra?: Record<string, string>): Record<string, string> {
    const headers: Record<string, string> = {};
    if (this.apiKey) {
      headers["X-API-Key"] = this.apiKey;
    }
    if (this.engineMode) {
      headers["X-RFB-Mode"] = this.engineMode;
    }
    if (extra) {
      Object.assign(headers, extra);
    }
    return headers;
  }

  private async request(
    method: string,
    path: string,
    options: {
      json?: unknown;
      body?: string;
      params?: Record<string, string | number | boolean | undefined>;
      headers?: Record<string, string>;
    } = {},
  ): Promise<Response> {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), this.timeoutMs);

    try {
      const headers = this.buildHeaders(options.headers);
      let body: string | undefined = options.body;
      if (options.json !== undefined) {
        headers["Content-Type"] = "application/json";
        body = JSON.stringify(options.json);
      }

      const response = await this.fetchImpl(this.buildUrl(path, options.params), {
        method,
        headers,
        body,
        signal: controller.signal,
      });

      const modeHeader = response.headers.get("X-RFB-Engine-Mode");
      if (modeHeader === "live" || modeHeader === "sandbox") {
        this.lastEngineMode = modeHeader;
      }

      if (!response.ok) {
        await this.throwForStatus(response);
      }
      return response;
    } finally {
      clearTimeout(timer);
    }
  }

  private async throwForStatus(response: Response): Promise<never> {
    let payload: unknown;
    const text = await response.text();
    try {
      payload = text ? JSON.parse(text) : null;
    } catch {
      payload = text;
    }

    if (response.status === 401 || response.status === 403) {
      const detail =
        typeof payload === "object" && payload !== null && "detail" in payload
          ? String((payload as Record<string, unknown>).detail)
          : "Falha de autenticação no Gateway RFB.";
      throw new RfbRtcAuthError(detail, response.status, payload);
    }

    if (response.status === 422) {
      const erros: XmlValidationErrorItem[] =
        typeof payload === "object" &&
        payload !== null &&
        "erros" in payload &&
        Array.isArray((payload as Record<string, unknown>).erros)
          ? ((payload as Record<string, unknown>).erros as XmlValidationErrorItem[])
          : [];
      throw new RfbRtcValidationError(
        erros.length > 0
          ? `Falha na validação (HTTP 422): ${erros.length} erro(s).`
          : `Falha na validação (HTTP 422).`,
        erros,
        payload,
      );
    }

    throw new RfbRtcError(`Erro HTTP ${response.status} do Gateway RFB`, response.status, payload);
  }

  async health(): Promise<HealthResponse> {
    const res = await this.request("GET", "/health");
    return (await res.json()) as HealthResponse;
  }

  async calcularRegimeGeral(payload: RegimeGeralRequest): Promise<RegimeGeralResponse> {
    const res = await this.request("POST", "/v1/regime-geral/calcular", { json: payload });
    return (await res.json()) as RegimeGeralResponse;
  }

  async observabilidadeRegimeGeral(
    payload: RegimeGeralRequest,
  ): Promise<RegimeGeralObservabilidadeResponse> {
    const res = await this.request("POST", "/v1/regime-geral/observabilidade", { json: payload });
    return (await res.json()) as RegimeGeralObservabilidadeResponse;
  }

  async observabilidadeSimplesNacional(
    payload: SimplesNacionalObservabilidadeRequest,
  ): Promise<SimplesNacionalObservabilidadeResponse> {
    const res = await this.request("POST", "/v1/simples-nacional/observabilidade", {
      json: payload,
    });
    return (await res.json()) as SimplesNacionalObservabilidadeResponse;
  }

  async simplesNacionalNaoAssistido(
    payload: SimplesNacionalNaoAssistidoRequest,
  ): Promise<SimplesNacionalNaoAssistidoResponse> {
    const res = await this.request("POST", "/v1/simples-nacional/nao-assistido", {
      json: payload,
    });
    return (await res.json()) as SimplesNacionalNaoAssistidoResponse;
  }

  async compararRegimes(payload: CompararRegimesRequest): Promise<CompararRegimesResponse> {
    const res = await this.request("POST", "/v1/comparar-regimes", { json: payload });
    return (await res.json()) as CompararRegimesResponse;
  }

  async calcularBaseUnificada(payload: BaseUnificadaRequest): Promise<BaseUnificadaResponse> {
    const res = await this.request("POST", "/v1/base-calculo/unificada", { json: payload });
    return (await res.json()) as BaseUnificadaResponse;
  }

  async gerarXml(payload: XmlGenerateRequest): Promise<XmlGenerateResponse> {
    const res = await this.request("POST", "/v1/xml/generate", { json: payload });
    return (await res.json()) as XmlGenerateResponse;
  }

  async validarXml(
    xmlContent: string,
    tipo: "nfe" | "nfce" | "nfse" = "nfe",
    subtipo: "grupo" | "nota" = "grupo",
  ): Promise<boolean> {
    const res = await this.request("POST", "/v1/xml/validate", {
      body: xmlContent,
      params: { tipo, subtipo },
      headers: { "Content-Type": "application/xml" },
    });
    return Boolean(await res.json());
  }

  async gerarDanfsePdf(xmlContent: string, options: DanfseOptions = {}): Promise<Uint8Array> {
    const res = await this.request("POST", "/v1/danfse/pdf", {
      body: xmlContent,
      params: {
        stc: options.stc ?? 0,
        canhoto: options.canhoto ?? false,
      },
      headers: {
        "Content-Type": "application/xml",
        Accept: "application/pdf",
      },
    });
    const buffer = await res.arrayBuffer();
    return new Uint8Array(buffer);
  }

  async dadosAbertos<T = Record<string, unknown>>(
    recurso: DadosAbertosRecurso,
    params?: Record<string, string | number | undefined>,
  ): Promise<DadosAbertosResponse<T>> {
    const res = await this.request("GET", `/v1/dados-abertos/${recurso}`, { params });
    return (await res.json()) as DadosAbertosResponse<T>;
  }
}

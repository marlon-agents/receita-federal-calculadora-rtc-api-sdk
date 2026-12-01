/**
 * TypeScript contracts for Receita Federal Tax Reform (LC 214/2025 & NT 2026.005).
 */

export type EngineMode = "live" | "sandbox";
export type ConfiguredEngineMode = "auto" | "live" | "sandbox";
export type SimplesAnexo = "I" | "II" | "III" | "IV" | "V";
export type DadosAbertosRecurso =
  | "ncm"
  | "nbs"
  | "cst"
  | "cclasstrib"
  | "aliquotas"
  | "atividades-simples"
  | "fundamentacoes"
  | "erros";

export interface DiagnosticoErro {
  codigo: string;
  severidade: "ERRO" | "ALERTA" | "INFO";
  mensagem: string;
  campo?: string | null;
  fundamentacao?: string | null;
}

export interface ImpostoSeletivoInput {
  cst?: string;
  cClassTrib?: string;
  baseCalculo?: number | null;
  quantidade?: number | null;
  unidade?: string | null;
  aliquotaAdValorem?: number | null;
  aliquotaEspecifica?: number | null;
}

export interface AliquotasNominaisInput {
  cbs?: number | null;
  ibsUf?: number | null;
  ibsMun?: number | null;
}

export interface RegimeGeralItem {
  numero: number;
  ncm?: string | null;
  nbs?: string | null;
  cst: string;
  cClassTrib: string;
  baseCalculo: number;
  quantidade?: number;
  unidade?: string;
  impostoSeletivo?: ImpostoSeletivoInput | null;
  aliquotasNominais?: AliquotasNominaisInput | null;
}

export interface RegimeGeralRequest {
  id?: string;
  versao?: string;
  dhFatoGerador?: string;
  municipio?: number | string;
  uf?: string;
  itens: RegimeGeralItem[];
}

export interface GrupoIBSUF {
  pIBSUF: number;
  pRedAliq: number;
  pAliqEfet: number;
  vIBSUF: number;
  memoriaCalculo: string;
}

export interface GrupoIBSMun {
  pIBSMun: number;
  pRedAliq: number;
  pAliqEfet: number;
  vIBSMun: number;
  memoriaCalculo: string;
}

export interface GrupoCBS {
  pCBS: number;
  pRedAliq: number;
  pAliqEfet: number;
  vCBS: number;
  memoriaCalculo: string;
}

export interface GrupoIBSCBS {
  vBC: number;
  gIBSUF: GrupoIBSUF;
  gIBSMun: GrupoIBSMun;
  gCBS: GrupoCBS;
  vIBS: number;
  vTotalIBSCBS: number;
}

export interface GrupoIS {
  CSTIS: string;
  cClassTribIS: string;
  vBCIS: number;
  pIS: number;
  pISEspec: number;
  uTrib: string;
  qTrib: number;
  vIS: number;
  memoriaCalculo: string;
}

export interface TribCalc {
  CST: string;
  cClassTrib: string;
  vBC: number;
  gIBSCBS: GrupoIBSCBS;
  gIS?: GrupoIS | null;
  reducaoAliquota: number;
  fundamentacaoLegal: string;
  memoriaCalculo: string[];
}

export interface ObjetoTributario {
  nObj: number;
  estadoItem: "VALIDO" | "INCONSISTENCIA_ENTRADA" | "ERRO_CALCULO" | "ISENTO" | "IMUNE";
  tribCalc?: TribCalc | null;
  erros: DiagnosticoErro[];
}

export interface RegimeGeralTotal {
  vBC: number;
  vCBS: number;
  vIBSUF: number;
  vIBSMun: number;
  vIBS: number;
  vIS: number;
  vTotalTributos: number;
  itensValidos: number;
  itensComInconsistencia: number;
}

export interface RegimeGeralResponse {
  id: string;
  versao: string;
  dhFatoGerador: string;
  municipio: string;
  uf: string;
  objetos: ObjetoTributario[];
  total: RegimeGeralTotal;
}

export interface ObservabilidadeMeta {
  protocolo: string;
  timestampProcessamento: string;
  motor: string;
  versaoRegras: string;
  itensProcessados: number;
  itensValidos: number;
  itensComInconsistencia: number;
  alertas: string[];
  memoriaConsolidada: string[];
}

export interface RegimeGeralObservabilidadeResponse extends RegimeGeralResponse {
  observabilidade: ObservabilidadeMeta;
}

export interface SimplesNacionalItem {
  numero: number;
  ncm?: string | null;
  nbs?: string | null;
  cnae?: string | null;
  cfop?: string | null;
  cst?: string;
  cClassTrib?: string;
  valorOperacao: number;
  anexo?: SimplesAnexo | null;
  aliquotaEfetivaSN?: number | null;
}

export interface SimplesNacionalObservabilidadeRequest {
  id?: string;
  versao?: string;
  data?: string;
  tpDoc?: number;
  CRT?: number;
  tpRegimeIBSCBS?: number;
  tpEnteGov?: number | null;
  rbt12?: number;
  folha12?: number | null;
  anexo?: SimplesAnexo;
  itens: SimplesNacionalItem[];
}

export interface SimplesObjetoResult {
  nObj: number;
  estadoItem: "VALIDO" | "ALERTA" | "INCONSISTENCIA_ENTRADA";
  anexoAplicado: string;
  valorOperacao: number;
  aliquotaEfetivaDAS: number;
  vDAS: number;
  vCBS: number;
  vIBSUF: number;
  vIBSMun: number;
  vIBS: number;
  vTotalTributos: number;
  vCreditoTransferivel: number;
  memoriaCalculo: string[];
  diagnosticos: DiagnosticoErro[];
}

export interface SimplesNacionalTotal {
  vOperacao: number;
  vDAS: number;
  vCBS: number;
  vIBSUF: number;
  vIBSMun: number;
  vIBS: number;
  vTotalTributos: number;
  vCreditoTransferivel: number;
}

export interface SimplesNacionalObservabilidadeResponse {
  id: string;
  versao: string;
  data: string;
  tpDoc: number;
  CRT: number;
  tpRegimeIBSCBS: number;
  tpEnteGov?: number | null;
  regimeAplicado: string;
  aliquotaEfetivaDAS: number;
  fatorR?: number | null;
  objetos: SimplesObjetoResult[];
  total: SimplesNacionalTotal;
  diagnosticos: DiagnosticoErro[];
}

export interface AliquotasEfetivasSN {
  fatorR?: number | null;
  impedimentoSublimite?: boolean;
  anexoI?: number | null;
  anexoII?: number | null;
  anexoIII?: number | null;
  anexoIV?: number | null;
  anexoV?: number | null;
}

export interface SimplesNaoAssistidoItem {
  numero?: number;
  valorOperacao: number;
  anexo?: SimplesAnexo;
  ncm?: string | null;
  nbs?: string | null;
  cClassTrib?: string;
}

export interface SimplesNacionalNaoAssistidoRequest {
  id?: string;
  versao?: string;
  data?: string;
  tpDoc?: number;
  opSimpNac?: number;
  regApIBSCBSSN?: number;
  regApTribSN?: number;
  aliquotasEfetivas?: AliquotasEfetivasSN;
  valorOperacao?: number | null;
  anexoPadrao?: SimplesAnexo;
  itens?: SimplesNaoAssistidoItem[];
}

export interface SimplesNaoAssistidoTributos {
  vBase: number;
  vDAS: number;
  vCBS: number;
  vIBSUF: number;
  vIBSMun: number;
  vIBS: number;
  vTotalTributos: number;
  vCreditoTransferivel: number;
}

export interface SimplesNacionalNaoAssistidoResponse {
  id: string;
  versao: string;
  data: string;
  tpDoc: number;
  opSimpNac: number;
  regApIBSCBSSN: number;
  regApTribSN: number;
  fatorRNormalizado?: number | null;
  elegivelAnexoIII: boolean;
  impedimentoSublimite: boolean;
  anexoAplicado: string;
  aliquotaAplicada: number;
  tributos: SimplesNaoAssistidoTributos;
  objetos: SimplesObjetoResult[];
  memoriaCalculo: string[];
  diagnosticos: DiagnosticoErro[];
}

export interface CompararRegimesRequest {
  id?: string;
  dhFatoGerador?: string;
  municipio?: number | string;
  uf?: string;
  rbt12?: number;
  folha12?: number | null;
  fatorR?: number | null;
  anexo?: SimplesAnexo;
  impedimentoSublimite?: boolean;
  aliquotaEfetivaDAS?: number | null;
  itens: RegimeGeralItem[];
}

export interface ComparativoResumo {
  totalRegimeGeral: number;
  totalSimplesDAS: number;
  totalSimplesPorFora: number;
  regimeMaisEconomico: "REGIME_GERAL" | "SIMPLES_DAS" | "SIMPLES_POR_FORA";
  economiaAbsoluta: number;
  economiaPercentual: number;
  creditoB2BRegimeGeral: number;
  creditoB2BSimplesDAS: number;
  creditoB2BSimplesPorFora: number;
  recomendacao: string;
}

export interface CompararRegimesResponse {
  id: string;
  regimeGeral: RegimeGeralResponse;
  simplesNacionalDAS: SimplesNacionalObservabilidadeResponse;
  simplesNacionalPorFora: SimplesNacionalObservabilidadeResponse;
  comparativo: ComparativoResumo;
}

export interface BaseUnificadaRequest {
  anoFatoGerador: number;
  tipoDocumento: 55 | 65;
  natureza: "bem" | "servico";
  vProd: number;
  vFrete?: number;
  vSeg?: number;
  vOutro?: number;
  vDesc?: number;
  vIS?: number;
  vPIS?: number;
  vCOFINS?: number;
  vICMS?: number;
  vFCP?: number;
}

export interface BaseUnificadaResponse {
  anoFatoGerador: number;
  tipoDocumento: number;
  natureza: string;
  valorBrutoOperacao: number;
  baseRG: number;
  baseIS: number;
  baseSN: number;
  deducoesAplicadas: {
    vPIS: number;
    vCOFINS: number;
    vICMS: number;
    vFCP: number;
    totalDeducoes: number;
  };
  avisos: string[];
  memoriaCalculo: string[];
}

export interface XmlGenerateRequest {
  tipo?: "nfe" | "nfce" | "nfse";
  subtipo?: "grupo" | "nota";
  calculo?: RegimeGeralResponse;
  operacao?: RegimeGeralRequest;
}

export interface XmlGenerateResponse {
  tipo: string;
  subtipo: string;
  valido: boolean;
  gruposGerados: string[];
  xml: string;
}

export interface XmlValidationErrorItem {
  codigo: string;
  mensagem: string;
  linha?: number | null;
  coluna?: number | null;
}

export interface ServiceProbeStatus {
  name: string;
  url: string;
  reachable: boolean;
  latencyMs?: number | null;
  detail?: string | null;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  version: string;
  configuredMode: ConfiguredEngineMode;
  effectiveMode: EngineMode;
  authEnabled: boolean;
  cacheSize: number;
  cacheTtlSeconds: number;
  services: ServiceProbeStatus[];
}

export interface DadosAbertosResponse<T = Record<string, unknown>> {
  recurso: string;
  total: number;
  versaoTabela: string;
  fonte: string;
  itens: T[];
}

export interface DanfseOptions {
  stc?: 0 | 1 | 2;
  canhoto?: boolean;
}

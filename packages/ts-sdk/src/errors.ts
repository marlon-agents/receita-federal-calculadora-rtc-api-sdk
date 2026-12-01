import type { XmlValidationErrorItem } from "./types.js";

export class RfbRtcError extends Error {
  public readonly statusCode?: number;
  public readonly detail?: unknown;

  constructor(message: string, statusCode?: number, detail?: unknown) {
    super(message);
    this.name = "RfbRtcError";
    this.statusCode = statusCode;
    this.detail = detail;
  }
}

export class RfbRtcAuthError extends RfbRtcError {
  constructor(message: string, statusCode = 401, detail?: unknown) {
    super(message, statusCode, detail);
    this.name = "RfbRtcAuthError";
  }
}

export class RfbRtcValidationError extends RfbRtcError {
  public readonly erros: XmlValidationErrorItem[];

  constructor(message: string, erros: XmlValidationErrorItem[] = [], detail?: unknown) {
    super(message, 422, detail);
    this.name = "RfbRtcValidationError";
    this.erros = erros;
  }
}

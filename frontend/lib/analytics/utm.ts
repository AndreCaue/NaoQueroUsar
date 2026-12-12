import { sanitizeString } from "./sanitizer";

export const UTM_STORAGE_KEY = "nqu_utm_params";

export const UTM_KEYS = [
  "utm_source",
  "utm_medium",
  "utm_campaign",
  "utm_content",
  "utm_term",
] as const;

export type UtmKey = (typeof UTM_KEYS)[number];

export interface UtmParams {
  utm_source?: string;
  utm_medium?: string;
  utm_campaign?: string;
  utm_content?: string;
  utm_term?: string;
}

/**
 * Faz o parsing de uma query string (ex: window.location.search),
 * extraindo parâmetros UTM válidos, normalizando-os para minúsculas
 * e aplicando sanitização contra PII (limite de 100 caracteres).
 */
export function parseUtmParamsFromSearch(search: string): UtmParams | null {
  if (!search || typeof search !== "string") {
    return null;
  }

  try {
    const rawSearch = search.startsWith("?") ? search : `?${search}`;
    const searchParams = new URLSearchParams(rawSearch);
    const parsed: UtmParams = {};
    let hasValidParam = false;

    for (const key of UTM_KEYS) {
      const val = searchParams.get(key);
      if (val !== null && val.trim() !== "") {
        const normalized = val.trim().toLowerCase();
        const sanitized = sanitizeString(normalized);
        if (sanitized) {
          parsed[key] = sanitized;
          hasValidParam = true;
        }
      }
    }

    return hasValidParam ? parsed : null;
  } catch {
    return null;
  }
}

/**
 * Lê os parâmetros UTM atualmente armazenados no sessionStorage da aba.
 * Retorna um objeto vazio caso não existam ou ocorra falha de parse/acesso.
 */
export function getStoredUtmParams(): UtmParams {
  if (typeof window === "undefined" || !window.sessionStorage) {
    return {};
  }

  try {
    const raw = window.sessionStorage.getItem(UTM_STORAGE_KEY);
    if (!raw) {
      return {};
    }

    const parsed = JSON.parse(raw) as Record<string, unknown>;
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
      return {};
    }

    const validated: UtmParams = {};
    for (const key of UTM_KEYS) {
      const val = parsed[key];
      if (typeof val === "string" && val.trim() !== "") {
        validated[key] = val.trim();
      }
    }

    return validated;
  } catch {
    return {};
  }
}

/**
 * Captura parâmetros UTM de window.location.search (se existirem e forem válidos),
 * persistindo-os no sessionStorage em modelo last-touch.
 * Se a URL atual não tiver UTMs válidos, preserva e retorna os UTMs já armazenados.
 */
export function captureUtmParamsFromWindow(): UtmParams {
  if (typeof window === "undefined") {
    return {};
  }

  try {
    const currentSearch = window.location?.search || "";
    const parsedFromWindow = parseUtmParamsFromSearch(currentSearch);

    if (parsedFromWindow && Object.keys(parsedFromWindow).length > 0) {
      if (window.sessionStorage) {
        window.sessionStorage.setItem(
          UTM_STORAGE_KEY,
          JSON.stringify(parsedFromWindow)
        );
      }
      return parsedFromWindow;
    }

    return getStoredUtmParams();
  } catch {
    return getStoredUtmParams();
  }
}

/**
 * Remove parâmetros UTM armazenados no sessionStorage (uso em testes).
 */
export function clearStoredUtmParams(): void {
  if (typeof window === "undefined" || !window.sessionStorage) {
    return;
  }

  try {
    window.sessionStorage.removeItem(UTM_STORAGE_KEY);
  } catch {
    // Silent no-op
  }
}

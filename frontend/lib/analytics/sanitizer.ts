export const MAX_GA4_PARAM_LENGTH = 100;
export const SANITIZED_FALLBACK = "[sanitized]";
export const INVALID_URL_FALLBACK = "[invalid_url]";

// Regex definitions without global state re-use traps
const EMAIL_REGEX = /[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/gi;

// Telefones BR com ou sem DDD, com ou sem +55:
// +55 (11) 98765-4321, (11) 98765-4321, 11 98765-4321, 11987654321, (11) 3456-7890
const PHONE_BR_REGEX = /(?:\+?55\s*)?(?:\(?\d{2}\)?[\s-]?)?\b9?\d{4}[-.\s]?\d{4}\b/g;

// CPF (com ou sem pontuação) e CNPJ
const CPF_REGEX = /\b\d{3}\.?\d{3}\.?\d{3}[-.]?\d{2}\b/g;
const CNPJ_REGEX = /\b\d{2}\.?\d{3}\.?\d{3}\/?\d{4}[-.]?\d{2}\b/g;

// JWT pattern: eyJ...
const JWT_REGEX = /\beyJ[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}\b/g;

// Bearer token
const BEARER_REGEX = /\bBearer\s+[a-zA-Z0-9._~+/-]+=*\b/gi;

// Sensitive assignment pairs (token=..., secret=..., etc.)
const SENSITIVE_KV_REGEX = /\b(?:token|secret|password|senha|api_key|auth|access_token|session)\s*[:=]\s*['"]?[a-zA-Z0-9._~+/-]{4,}['"]?/gi;

const SENSITIVE_QUERY_PARAMS = new Set([
  "token",
  "access_token",
  "auth",
  "key",
  "api_key",
  "secret",
  "password",
  "senha",
  "email",
  "e-mail",
  "phone",
  "telefone",
  "tel",
  "whatsapp",
  "cpf",
  "cnpj",
  "code",
  "session",
]);

export function sanitizeString(value: unknown): string {
  if (value === null || value === undefined) {
    return "";
  }

  try {
    let str = String(value);

    // Apply regex sanitizations
    str = str.replace(JWT_REGEX, SANITIZED_FALLBACK);
    str = str.replace(BEARER_REGEX, SANITIZED_FALLBACK);
    str = str.replace(SENSITIVE_KV_REGEX, SANITIZED_FALLBACK);
    str = str.replace(EMAIL_REGEX, SANITIZED_FALLBACK);
    str = str.replace(CNPJ_REGEX, SANITIZED_FALLBACK);
    str = str.replace(CPF_REGEX, SANITIZED_FALLBACK);
    str = str.replace(PHONE_BR_REGEX, SANITIZED_FALLBACK);

    // Truncate to MAX_GA4_PARAM_LENGTH (100 characters)
    if (str.length > MAX_GA4_PARAM_LENGTH) {
      return str.slice(0, MAX_GA4_PARAM_LENGTH);
    }

    return str;
  } catch {
    return SANITIZED_FALLBACK;
  }
}

export function sanitizeUrl(rawUrl: unknown): string {
  if (rawUrl === null || rawUrl === undefined) {
    return INVALID_URL_FALLBACK;
  }

  const str = String(rawUrl).trim();
  if (!str) {
    return INVALID_URL_FALLBACK;
  }

  const lower = str.toLowerCase();
  if (lower.startsWith("javascript:") || lower.startsWith("data:") || lower.startsWith("vbscript:")) {
    return INVALID_URL_FALLBACK;
  }

  try {
    // Handle both relative URLs and absolute URLs
    const dummyBase = "https://empreganoix.local";
    const url = new URL(str, dummyBase);

    // Remove hash (ASVS / security / avoid tokens in fragment)
    url.hash = "";

    // Iterate and sanitize search params
    const keysToRemove: string[] = [];
    url.searchParams.forEach((val, key) => {
      const lowerKey = key.toLowerCase();
      if (SENSITIVE_QUERY_PARAMS.has(lowerKey)) {
        keysToRemove.push(key);
      } else {
        url.searchParams.set(key, sanitizeString(val));
      }
    });

    for (const key of keysToRemove) {
      url.searchParams.delete(key);
    }

    let result: string;
    if (str.startsWith("http://") || str.startsWith("https://")) {
      result = url.origin + url.pathname + (url.search ? url.search : "");
    } else {
      // Relative URL
      result = url.pathname + (url.search ? url.search : "");
    }

    if (result.length > MAX_GA4_PARAM_LENGTH) {
      result = result.slice(0, MAX_GA4_PARAM_LENGTH);
    }

    return result || INVALID_URL_FALLBACK;
  } catch {
    return INVALID_URL_FALLBACK;
  }
}

export function sanitizeEventParams(
  params?: Record<string, unknown>
): Record<string, string | number | boolean> {
  if (!params || typeof params !== "object") {
    return {};
  }

  const sanitized: Record<string, string | number | boolean> = {};

  for (const [key, val] of Object.entries(params)) {
    if (val === null || val === undefined) {
      continue;
    }

    if (typeof val === "boolean") {
      sanitized[key] = val;
      continue;
    }

    if (typeof val === "number") {
      if (Number.isFinite(val)) {
        sanitized[key] = val;
      }
      continue;
    }

    const lowerKey = key.toLowerCase();
    const isUrlKey =
      lowerKey === "page_location" ||
      lowerKey === "page_path" ||
      lowerKey === "page_referrer" ||
      lowerKey.endsWith("_url") ||
      lowerKey.endsWith("_path");

    if (isUrlKey) {
      sanitized[key] = sanitizeUrl(val);
    } else {
      sanitized[key] = sanitizeString(val);
    }
  }

  return sanitized;
}

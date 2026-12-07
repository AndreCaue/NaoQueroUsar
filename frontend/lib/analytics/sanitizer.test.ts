import { describe, expect, it } from "vitest";

import {
  INVALID_URL_FALLBACK,
  MAX_GA4_PARAM_LENGTH,
  SANITIZED_FALLBACK,
  sanitizeEventParams,
  sanitizeString,
  sanitizeUrl,
} from "./sanitizer";

describe("sanitizer", () => {
  describe("sanitizeString", () => {
    it("handles null and undefined", () => {
      expect(sanitizeString(null)).toBe("");
      expect(sanitizeString(undefined)).toBe("");
    });

    it("sanitizes email addresses", () => {
      const input = "Contato com rh.vagas@empresa.com.br para detalhes";
      const result = sanitizeString(input);
      expect(result).not.toContain("rh.vagas@empresa.com.br");
      expect(result).toContain(SANITIZED_FALLBACK);
    });

    it("sanitizes Brazilian phone numbers in multiple formats", () => {
      expect(sanitizeString("Ligue para (11) 98765-4321")).toContain(SANITIZED_FALLBACK);
      expect(sanitizeString("Whats: +55 11 91234-5678")).toContain(SANITIZED_FALLBACK);
      expect(sanitizeString("Tel 11987654321 agora")).toContain(SANITIZED_FALLBACK);
      expect(sanitizeString("Fixo (11) 3456-7890")).toContain(SANITIZED_FALLBACK);
    });

    it("sanitizes CPF and CNPJ", () => {
      expect(sanitizeString("CPF 123.456.789-00")).toContain(SANITIZED_FALLBACK);
      expect(sanitizeString("CPF 12345678900")).toContain(SANITIZED_FALLBACK);
      expect(sanitizeString("CNPJ 12.345.678/0001-90")).toContain(SANITIZED_FALLBACK);
    });

    it("sanitizes JWTs and Bearer tokens", () => {
      const jwt =
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c";
      expect(sanitizeString(`token: ${jwt}`)).toContain(SANITIZED_FALLBACK);
      expect(sanitizeString("Bearer abcdef1234567890==")).toContain(SANITIZED_FALLBACK);
    });

    it("sanitizes sensitive key-value pairs", () => {
      expect(sanitizeString("api_key=secret12345")).toContain(SANITIZED_FALLBACK);
      expect(sanitizeString("senha: 'minhasenhaforte'")).toContain(SANITIZED_FALLBACK);
    });

    it("strictly truncates to MAX_GA4_PARAM_LENGTH characters", () => {
      const longText = "a".repeat(150);
      const result = sanitizeString(longText);
      expect(result.length).toBe(MAX_GA4_PARAM_LENGTH);
      expect(result.length).toBe(100);
    });
  });

  describe("sanitizeUrl", () => {
    it("returns INVALID_URL_FALLBACK for null, empty or script URLs", () => {
      expect(sanitizeUrl(null)).toBe(INVALID_URL_FALLBACK);
      expect(sanitizeUrl(undefined)).toBe(INVALID_URL_FALLBACK);
      expect(sanitizeUrl("")).toBe(INVALID_URL_FALLBACK);
      expect(sanitizeUrl("   ")).toBe(INVALID_URL_FALLBACK);
      expect(sanitizeUrl("javascript:alert(1)")).toBe(INVALID_URL_FALLBACK);
      expect(sanitizeUrl("data:text/html,<html>")).toBe(INVALID_URL_FALLBACK);
    });

    it("strips hash fragments completely", () => {
      const result = sanitizeUrl("https://empreganoix.com.br/vagas#access_token=xyz123");
      expect(result).not.toContain("#");
      expect(result).not.toContain("access_token");
      expect(result).toBe("https://empreganoix.com.br/vagas");
    });

    it("strips sensitive query parameters while preserving safe ones", () => {
      const url =
        "https://empreganoix.com.br/vagas?q=desenvolvedor&city=sorocaba&token=supersecret&email=admin@teste.com";
      const result = sanitizeUrl(url);
      expect(result).toContain("q=desenvolvedor");
      expect(result).toContain("city=sorocaba");
      expect(result).not.toContain("token");
      expect(result).not.toContain("supersecret");
      expect(result).not.toContain("admin@teste.com");
    });

    it("handles relative paths", () => {
      const result = sanitizeUrl("/vagas?city=remoto&token=123");
      expect(result).toBe("/vagas?city=remoto");
    });

    it("truncates URL to 100 characters max", () => {
      const longUrl =
        "https://empreganoix.com.br/vagas?really_long_query_param=" + "x".repeat(120);
      const result = sanitizeUrl(longUrl);
      expect(result.length).toBeLessThanOrEqual(MAX_GA4_PARAM_LENGTH);
    });
  });

  describe("sanitizeEventParams", () => {
    it("preserves finite numbers and booleans", () => {
      const params = {
        results_count: 42,
        is_active: true,
        is_disabled: false,
        invalid_number: Infinity,
      };
      const sanitized = sanitizeEventParams(params);
      expect(sanitized).toEqual({
        results_count: 42,
        is_active: true,
        is_disabled: false,
      });
    });

    it("dispatches URL sanitization to URL-like keys", () => {
      const params = {
        page_location: "https://empreganoix.com.br/vagas?token=123#frag",
        job_title: "Programador em contato@empresa.com",
      };
      const sanitized = sanitizeEventParams(params);
      expect(sanitized.page_location).toBe("https://empreganoix.com.br/vagas");
      expect(sanitized.job_title).toContain(SANITIZED_FALLBACK);
    });

    it("ignores null and undefined fields", () => {
      const params = {
        city: undefined,
        empty_field: null,
        valid: "abc",
      };
      const sanitized = sanitizeEventParams(params);
      expect(sanitized).toEqual({
        valid: "abc",
      });
    });
  });
});

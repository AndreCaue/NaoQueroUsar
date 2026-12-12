import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { buildBoardHref } from "@/lib/filters";
import {
  captureUtmParamsFromWindow,
  clearStoredUtmParams,
  getStoredUtmParams,
  parseUtmParamsFromSearch,
  UTM_STORAGE_KEY,
} from "./utm";

describe("analytics/utm", () => {
  let sessionStorageStore: Record<string, string>;

  beforeEach(() => {
    vi.restoreAllMocks();
    sessionStorageStore = {};

    vi.stubGlobal("window", {
      sessionStorage: {
        getItem: (key: string) => sessionStorageStore[key] ?? null,
        setItem: (key: string, value: string) => {
          sessionStorageStore[key] = value;
        },
        removeItem: (key: string) => {
          delete sessionStorageStore[key];
        },
      },
      location: {
        search: "",
      },
    });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  describe("parseUtmParamsFromSearch", () => {
    it("extrai parâmetros UTM e normaliza para minúsculas", () => {
      const search =
        "?utm_source=Instagram&utm_medium=Social-Post&utm_campaign=Vagas-SP&utm_content=Feed-Image&utm_term=Vagas-TI";

      const parsed = parseUtmParamsFromSearch(search);
      expect(parsed).toEqual({
        utm_source: "instagram",
        utm_medium: "social-post",
        utm_campaign: "vagas-sp",
        utm_content: "feed-image",
        utm_term: "vagas-ti",
      });
    });

    it("retorna null quando não há nenhum parâmetro UTM presente", () => {
      expect(parseUtmParamsFromSearch("")).toBeNull();
      expect(parseUtmParamsFromSearch("?vaga=123&cidade=sao-paulo")).toBeNull();
      expect(parseUtmParamsFromSearch("?token=xyz123")).toBeNull();
    });

    it("ignora query params não-UTM e preserva apenas UTMs válidos", () => {
      const search =
        "?vaga=456&utm_source=facebook&utm_medium=social-page&token=secret123";

      const parsed = parseUtmParamsFromSearch(search);
      expect(parsed).toEqual({
        utm_source: "facebook",
        utm_medium: "social-page",
      });
      expect(parsed).not.toHaveProperty("vaga");
      expect(parsed).not.toHaveProperty("token");
    });

    it("sanitiza PII dentro dos parâmetros UTM (e-mail, telefone) e trunca em 100 caracteres", () => {
      const search =
        "?utm_source=whatsapp&utm_campaign=contato-rh@empresa.com-11987654321&utm_content=" +
        "a".repeat(150);

      const parsed = parseUtmParamsFromSearch(search);
      expect(parsed).toBeDefined();
      expect(parsed?.utm_source).toBe("whatsapp");
      expect(parsed?.utm_campaign).toContain("[sanitized]");
      expect(parsed?.utm_campaign).not.toContain("rh@empresa.com");
      expect(parsed?.utm_campaign).not.toContain("11987654321");
      expect(parsed?.utm_content?.length).toBe(100);
    });
  });

  describe("captureUtmParamsFromWindow & getStoredUtmParams (last-touch model)", () => {
    it("captura da URL e persiste no sessionStorage sob nqu_utm_params", () => {
      window.location.search =
        "?utm_source=whatsapp&utm_medium=chat-group&utm_campaign=grupo-vagas-sp";

      const captured = captureUtmParamsFromWindow();

      expect(captured).toEqual({
        utm_source: "whatsapp",
        utm_medium: "chat-group",
        utm_campaign: "grupo-vagas-sp",
      });

      expect(sessionStorageStore[UTM_STORAGE_KEY]).toBeDefined();
      expect(JSON.parse(sessionStorageStore[UTM_STORAGE_KEY])).toEqual({
        utm_source: "whatsapp",
        utm_medium: "chat-group",
        utm_campaign: "grupo-vagas-sp",
      });

      // getStoredUtmParams recupera os valores intactos
      expect(getStoredUtmParams()).toEqual(captured);
    });

    it("preserva UTMs anteriores quando navegações subsequentes não têm query string", () => {
      // 1. Primeira navegação com UTMs
      window.location.search = "?utm_source=instagram&utm_medium=social-bio";
      captureUtmParamsFromWindow();

      // 2. Navegação interna para outra página sem parâmetros
      window.location.search = "";
      const result = captureUtmParamsFromWindow();

      expect(result).toEqual({
        utm_source: "instagram",
        utm_medium: "social-bio",
      });
      expect(getStoredUtmParams()).toEqual({
        utm_source: "instagram",
        utm_medium: "social-bio",
      });
    });

    it("atualiza no modelo last-touch quando novos UTMs válidos chegam", () => {
      // 1. Campanha antiga
      window.location.search = "?utm_source=instagram&utm_medium=social-bio";
      captureUtmParamsFromWindow();

      // 2. Novo clique via WhatsApp com novos UTMs
      window.location.search =
        "?utm_source=whatsapp&utm_medium=chat-group&utm_campaign=novo-grupo";
      const updated = captureUtmParamsFromWindow();

      expect(updated).toEqual({
        utm_source: "whatsapp",
        utm_medium: "chat-group",
        utm_campaign: "novo-grupo",
      });
      expect(getStoredUtmParams()).toEqual({
        utm_source: "whatsapp",
        utm_medium: "chat-group",
        utm_campaign: "novo-grupo",
      });
    });

    it("clearStoredUtmParams limpa sessionStorage", () => {
      window.location.search = "?utm_source=google&utm_medium=cpc";
      captureUtmParamsFromWindow();
      expect(getStoredUtmParams().utm_source).toBe("google");

      clearStoredUtmParams();
      expect(getStoredUtmParams()).toEqual({});
    });
  });

  describe("Integridade de links internos (CHAT-02 / D-10)", () => {
    it("buildBoardHref gera URLs limpas sem nenhum parâmetro utm_* mesmo com sessionStorage e URL populados", () => {
      window.location.search =
        "?utm_source=instagram&utm_medium=social-bio&utm_campaign=link-bio";
      captureUtmParamsFromWindow();
      expect(getStoredUtmParams().utm_source).toBe("instagram");

      const hrefBoard = buildBoardHref({
        q: "vendas",
        city: "sao-paulo",
        sort: "recentes",
        page: 1,
        vaga: null,
      });

      expect(hrefBoard).toBe("/?q=vendas&city=sao-paulo");
      expect(hrefBoard).not.toContain("utm_");

      const hrefWithVaga = buildBoardHref({
        q: "",
        city: null,
        sort: "recentes",
        page: 2,
        vaga: "job-123",
      });

      expect(hrefWithVaga).toBe("/?page=2&vaga=job-123");
      expect(hrefWithVaga).not.toContain("utm_");
    });
  });
});

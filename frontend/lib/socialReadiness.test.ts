import { describe, expect, it } from "vitest";
import { canEnableSocial, getReadinessReason, showPrefillWarning } from "./socialReadiness";

describe("prontidão por plataforma", () => {
  const ready = { ready: true, readiness_revision: "revision" };

  it("habilita somente a plataforma pronta com revisão conhecida", () => {
    expect(canEnableSocial(ready)).toBe(true);
    expect(canEnableSocial({ ...ready, ready: false })).toBe(false);
    expect(canEnableSocial({ ...ready, readiness_revision: null })).toBe(false);
  });

  it("impede habilitação durante carregamento, erro ou congelamento", () => {
    expect(canEnableSocial(undefined)).toBe(false);
    expect(canEnableSocial(null)).toBe(false);
    expect(canEnableSocial(ready, true)).toBe(false);
  });

  it("mostra falha de preenchimento confirmada apenas sem um rascunho", () => {
    expect(showPrefillWarning(true, true)).toBe(true);
    expect(showPrefillWarning(true, false)).toBe(false);
    expect(showPrefillWarning(undefined, true)).toBe(false);
  });

  it("apresenta instruções localizadas para códigos internos e desconhecidos", () => {
    expect(getReadinessReason("needs_reconnect")).toMatch(/Reconecte/);
    expect(getReadinessReason("unrecognized")).toMatch(/Verifique/);
  });
});

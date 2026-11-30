import { describe, expect, it } from "vitest";
import type { SocialPostStatusItem } from "./api";
import { canEnableSocial, canRegisterSocial, getReadinessReason, showPrefillWarning } from "./socialReadiness";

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

describe("registro explícito de publicação", () => {
  const item: SocialPostStatusItem = {
    job_id: "job",
    job_status: "published",
    provider: "instagram",
    status: "draft",
    status_label: "Rascunho",
    attempts: 0,
    last_error: null,
    external_post_id: null,
    published_url: null,
    next_retry_at: null,
    scheduled_at: null,
    published_at: null,
    can_retry: false,
    retry_block_reason: null,
    ready: true,
    readiness_revision: "revision",
    publish_enabled: true,
  };

  it("exige vaga publicada, rascunho e consentimento efetivo", () => {
    expect(canRegisterSocial(item)).toBe(true);
    expect(canRegisterSocial({ ...item, job_status: "pending" })).toBe(false);
    expect(canRegisterSocial({ ...item, status: "scheduled" })).toBe(false);
    expect(canRegisterSocial({ ...item, publish_enabled: false })).toBe(false);
    expect(canRegisterSocial({ ...item, ready: undefined })).toBe(false);
  });

  it("exige autorização explícita para fila congelada e respeita o bloqueio de destino", () => {
    const frozen = { ...item, status: "failed", publish_enabled: false } as const;
    expect(canRegisterSocial(frozen, true)).toBe(false);
    expect(canRegisterSocial({ ...frozen, can_reauthorize: true }, true)).toBe(true);
    expect(canRegisterSocial({
      ...frozen, can_reauthorize: true, registration_block_reason: "Destino da tentativa mudou.",
    }, true)).toBe(false);
  });
});

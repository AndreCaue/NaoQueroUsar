import type { SocialPostStatusItem, SocialProvider, SocialProviderReadiness } from "./api";

export const SOCIAL_LABELS: Record<SocialProvider, string> = {
  facebook: "Facebook",
  instagram: "Instagram",
};

export const READINESS_ERROR =
  "Não foi possível confirmar a prontidão agora. Tente novamente em alguns instantes.";

export const PREFILL_WARNING =
  "Rascunho social não preenchido automaticamente. Você pode gerar manualmente.";

const REASONS: Record<string, string> = {
  not_connected: "Conecte a integração para publicar.",
  missing_linkage: "Vincule a conta profissional do Instagram à Página conectada.",
  missing_permissions: "Revise as permissões da integração.",
  needs_reconnect: "Reconecte a integração para publicar.",
  unknown: "Verifique a integração para confirmar a prontidão.",
};

export function getReadinessReason(reason: string | undefined): string {
  return REASONS[reason ?? "unknown"] ?? REASONS.unknown;
}

export function canEnableSocial(
  state?: Partial<SocialProviderReadiness> | null,
  frozen = false,
): state is Partial<SocialProviderReadiness> & { ready: true; readiness_revision: string } {
  return Boolean(state?.ready && state.readiness_revision && !frozen);
}

export function showPrefillWarning(
  failure: boolean | undefined, draftMissing: boolean,
): boolean {
  return failure === true && draftMissing;
}

export function canRegisterSocial(item: SocialPostStatusItem, reauthorize = false): boolean {
  if (item.job_status !== "published" || !canEnableSocial(item) || item.registration_block_reason) {
    return false;
  }
  return reauthorize
    ? (item.status === "scheduled" || item.status === "failed") && item.can_reauthorize === true
    : item.status === "draft" && item.publish_enabled === true;
}

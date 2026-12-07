import type { ChatSearchResponse, SearchCriteriaPayload } from "@/lib/api";

export const CHAT_SESSION_STORAGE_KEY = "empreganoix:chat-session:v1";

export interface ActiveFilterChip {
  key: string;
  label: string;
}

export interface PersistedChatTurn {
  id: string;
  user: string;
  status: "loading" | "done" | "error";
  response?: ChatSearchResponse;
  error?: string;
}

export interface PersistedChatSession {
  turns: PersistedChatTurn[];
  activeTurnId: string | null;
  activeCriteria: SearchCriteriaPayload | null;
  shownJobIds: string[];
  lastResponse: ChatSearchResponse | null;
}

const BENEFIT_LABELS: Record<string, string> = {
  vt: "VT",
  vr: "VR",
  va: "VA",
  plano_saude: "Plano de saúde",
  odonto: "Odonto",
};

const CONTRACT_LABELS: Record<string, string> = {
  clt: "CLT",
  pj: "PJ",
  estagio: "Estágio",
  temporario: "Temporário",
  freelancer: "Freelancer",
  aprendiz: "Aprendiz",
};

const WORK_MODE_LABELS: Record<string, string> = {
  presencial: "Presencial",
  hibrido: "Híbrido",
  remoto: "Remoto",
};

function formatNumberPtBr(value: number): string {
  return value.toLocaleString("pt-BR");
}

function cloneCriteria(criteria: SearchCriteriaPayload): SearchCriteriaPayload {
  return {
    q: criteria.q ?? null,
    cities: [...(criteria.cities ?? [])],
    salary: criteria.salary ? { ...criteria.salary } : null,
    contract_types: {
      required: [...(criteria.contract_types?.required ?? [])],
      preferred: [...(criteria.contract_types?.preferred ?? [])],
      excluded: [...(criteria.contract_types?.excluded ?? [])],
    },
    work_modes: {
      required: [...(criteria.work_modes?.required ?? [])],
      preferred: [...(criteria.work_modes?.preferred ?? [])],
      excluded: [...(criteria.work_modes?.excluded ?? [])],
    },
    benefits: {
      required: [...(criteria.benefits?.required ?? [])],
      preferred: [...(criteria.benefits?.preferred ?? [])],
      excluded: [...(criteria.benefits?.excluded ?? [])],
    },
    experience: criteria.experience ? { ...criteria.experience } : null,
    soft_signals: { ...(criteria.soft_signals ?? {}) },
    sort: criteria.sort ?? null,
  };
}

export function loadChatSession(): PersistedChatSession | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.sessionStorage.getItem(CHAT_SESSION_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<PersistedChatSession>;
    if (!parsed || typeof parsed !== "object" || !Array.isArray(parsed.turns)) {
      return null;
    }
    return {
      turns: parsed.turns.filter(
        (t): t is PersistedChatTurn =>
          Boolean(t) &&
          typeof t.id === "string" &&
          typeof t.user === "string" &&
          (t.status === "done" || t.status === "error" || t.status === "loading"),
      ),
      activeTurnId: typeof parsed.activeTurnId === "string" ? parsed.activeTurnId : null,
      activeCriteria: parsed.activeCriteria ?? null,
      shownJobIds: Array.isArray(parsed.shownJobIds)
        ? parsed.shownJobIds.filter((id): id is string => typeof id === "string").slice(0, 50)
        : [],
      lastResponse: parsed.lastResponse ?? null,
    };
  } catch {
    return null;
  }
}

export function saveChatSession(state: PersistedChatSession): void {
  if (typeof window === "undefined") return;
  try {
    const safeTurns = state.turns
      .filter((turn) => turn.status !== "loading")
      .slice(-20);
    const payload: PersistedChatSession = {
      turns: safeTurns,
      activeTurnId: state.activeTurnId,
      activeCriteria: state.activeCriteria ?? null,
      shownJobIds: state.shownJobIds.slice(0, 50),
      lastResponse: state.lastResponse ?? null,
    };
    window.sessionStorage.setItem(CHAT_SESSION_STORAGE_KEY, JSON.stringify(payload));
  } catch {
    // Ignore storage quota or private-browsing errors gracefully
  }
}

export function clearChatSession(): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.removeItem(CHAT_SESSION_STORAGE_KEY);
  } catch {
    // Ignore storage access errors
  }
}

export function extractActiveFilterChips(
  criteria: SearchCriteriaPayload | null | undefined,
): ActiveFilterChip[] {
  if (!criteria) return [];
  const chips: ActiveFilterChip[] = [];

  if (criteria.q && criteria.q.trim().length > 0) {
    chips.push({ key: "q", label: `Cargo: ${criteria.q.trim()}` });
  }

  for (const city of criteria.cities ?? []) {
    if (city.trim().length > 0) {
      chips.push({ key: `cities:${city}`, label: `Cidade: ${city}` });
    }
  }

  if (criteria.salary) {
    const { min_amount, max_amount } = criteria.salary;
    if (typeof min_amount === "number" && typeof max_amount === "number") {
      chips.push({
        key: "salary",
        label: `Salário: R$ ${formatNumberPtBr(min_amount)}–${formatNumberPtBr(max_amount)}`,
      });
    } else if (typeof min_amount === "number") {
      chips.push({
        key: "salary",
        label: `Salário: a partir de R$ ${formatNumberPtBr(min_amount)}`,
      });
    } else if (typeof max_amount === "number") {
      chips.push({
        key: "salary",
        label: `Salário: até R$ ${formatNumberPtBr(max_amount)}`,
      });
    }
  }

  for (const value of criteria.contract_types?.required ?? []) {
    chips.push({
      key: `contract_types.required:${value}`,
      label: CONTRACT_LABELS[value] ?? value.toUpperCase(),
    });
  }
  for (const value of criteria.contract_types?.preferred ?? []) {
    chips.push({
      key: `contract_types.preferred:${value}`,
      label: `Pref. ${CONTRACT_LABELS[value] ?? value.toUpperCase()}`,
    });
  }
  for (const value of criteria.contract_types?.excluded ?? []) {
    chips.push({
      key: `contract_types.excluded:${value}`,
      label: `Sem ${CONTRACT_LABELS[value] ?? value.toUpperCase()}`,
    });
  }

  for (const value of criteria.work_modes?.required ?? []) {
    chips.push({
      key: `work_modes.required:${value}`,
      label: WORK_MODE_LABELS[value] ?? value,
    });
  }
  for (const value of criteria.work_modes?.preferred ?? []) {
    chips.push({
      key: `work_modes.preferred:${value}`,
      label: `Pref. ${WORK_MODE_LABELS[value] ?? value}`,
    });
  }
  for (const value of criteria.work_modes?.excluded ?? []) {
    chips.push({
      key: `work_modes.excluded:${value}`,
      label: `Sem ${WORK_MODE_LABELS[value] ?? value}`,
    });
  }

  for (const value of criteria.benefits?.required ?? []) {
    chips.push({
      key: `benefits.required:${value}`,
      label: BENEFIT_LABELS[value] ?? value,
    });
  }
  for (const value of criteria.benefits?.preferred ?? []) {
    chips.push({
      key: `benefits.preferred:${value}`,
      label: `Pref. ${BENEFIT_LABELS[value] ?? value}`,
    });
  }
  for (const value of criteria.benefits?.excluded ?? []) {
    chips.push({
      key: `benefits.excluded:${value}`,
      label: `Sem ${BENEFIT_LABELS[value] ?? value}`,
    });
  }

  if (criteria.experience?.no_experience) {
    chips.push({ key: "experience", label: "Sem experiência" });
  }

  for (const [signalKey, signalVal] of Object.entries(criteria.soft_signals ?? {})) {
    if (signalVal && signalVal.trim().length > 0) {
      chips.push({ key: `soft_signals:${signalKey}`, label: signalVal.trim() });
    }
  }

  if (criteria.sort === "antigas") {
    chips.push({ key: "sort", label: "Mais antigas" });
  }

  return chips;
}

export function removeFilterFromCriteria(
  criteria: SearchCriteriaPayload,
  chipKey: string,
): SearchCriteriaPayload {
  const next = cloneCriteria(criteria);

  if (chipKey === "q") {
    next.q = null;
    return next;
  }
  if (chipKey === "salary") {
    next.salary = null;
    return next;
  }
  if (chipKey === "experience") {
    next.experience = null;
    return next;
  }
  if (chipKey === "sort") {
    next.sort = null;
    return next;
  }
  if (chipKey.startsWith("cities:")) {
    const target = chipKey.slice("cities:".length);
    next.cities = (next.cities ?? []).filter((c) => c !== target);
    return next;
  }
  if (chipKey.startsWith("soft_signals:")) {
    const target = chipKey.slice("soft_signals:".length);
    if (next.soft_signals) {
      delete next.soft_signals[target];
    }
    return next;
  }

  const groupPrefixes = [
    ["contract_types.required:", "contract_types", "required"],
    ["contract_types.preferred:", "contract_types", "preferred"],
    ["contract_types.excluded:", "contract_types", "excluded"],
    ["work_modes.required:", "work_modes", "required"],
    ["work_modes.preferred:", "work_modes", "preferred"],
    ["work_modes.excluded:", "work_modes", "excluded"],
    ["benefits.required:", "benefits", "required"],
    ["benefits.preferred:", "benefits", "preferred"],
    ["benefits.excluded:", "benefits", "excluded"],
  ] as const;

  for (const [prefix, groupKey, bucketKey] of groupPrefixes) {
    if (chipKey.startsWith(prefix)) {
      const target = chipKey.slice(prefix.length);
      const group = next[groupKey];
      if (group && Array.isArray(group[bucketKey])) {
        group[bucketKey] = group[bucketKey].filter((item) => item !== target);
      }
      return next;
    }
  }

  return next;
}

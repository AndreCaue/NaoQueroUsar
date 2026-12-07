import { describe, expect, it, vi, beforeEach } from "vitest";

import {
  CHAT_SESSION_STORAGE_KEY,
  clearChatSession,
  extractActiveFilterChips,
  loadChatSession,
  removeFilterFromCriteria,
  saveChatSession,
} from "@/lib/chatSession";
import type { SearchCriteriaPayload } from "@/lib/api";

describe("chatSession storage lifecycle", () => {
  const store = new Map<string, string>();

  beforeEach(() => {
    store.clear();
    vi.stubGlobal("window", {
      sessionStorage: {
        getItem: (key: string) => store.get(key) ?? null,
        setItem: (key: string, value: string) => {
          store.set(key, value);
        },
        removeItem: (key: string) => {
          store.delete(key);
        },
      },
    });
  });

  it("saves, loads, and clears session state with caps", () => {
    const manyIds = Array.from({ length: 60 }, (_, idx) => `id-${idx}`);
    saveChatSession({
      turns: [
        { id: "t1", user: "vendedor", status: "done" },
        { id: "t2", user: "loading", status: "loading" },
      ],
      activeTurnId: "t1",
      activeCriteria: { q: "vendedor", cities: ["Americana"] },
      shownJobIds: manyIds,
      lastResponse: null,
    });

    const loaded = loadChatSession();
    expect(loaded).not.toBeNull();
    expect(loaded?.turns).toHaveLength(1);
    expect(loaded?.turns[0].id).toBe("t1");
    expect(loaded?.shownJobIds).toHaveLength(50);
    expect(loaded?.activeCriteria?.cities).toEqual(["Americana"]);

    clearChatSession();
    expect(loadChatSession()).toBeNull();
  });

  it("returns null safely on corrupt JSON", () => {
    store.set(CHAT_SESSION_STORAGE_KEY, "{not-valid-json");
    expect(loadChatSession()).toBeNull();
  });
});

describe("extractActiveFilterChips and removeFilterFromCriteria", () => {
  const criteria: SearchCriteriaPayload = {
    q: "operador",
    cities: ["Americana", "Santa Bárbara d'Oeste"],
    salary: { min_amount: 2200, min_op: "gte", mode: "required" },
    contract_types: { required: ["clt"], preferred: [], excluded: ["pj"] },
    work_modes: { required: ["presencial"], preferred: [], excluded: [] },
    benefits: { required: ["vt", "vr"], preferred: [], excluded: [] },
    experience: { no_experience: true, mode: "required" },
    sort: "antigas",
  };

  it("produces readable pt-BR chips for all active criteria", () => {
    const chips = extractActiveFilterChips(criteria);
    const labels = chips.map((c) => c.label);
    expect(labels).toContain("Cargo: operador");
    expect(labels).toContain("Cidade: Americana");
    expect(labels).toContain("Cidade: Santa Bárbara d'Oeste");
    expect(labels.some((l) => l.startsWith("Salário: a partir de R$"))).toBe(true);
    expect(labels).toContain("CLT");
    expect(labels).toContain("Sem PJ");
    expect(labels).toContain("Presencial");
    expect(labels).toContain("VT");
    expect(labels).toContain("VR");
    expect(labels).toContain("Sem experiência");
    expect(labels).toContain("Mais antigas");
  });

  it("removes a single city or salary without mutating other criteria", () => {
    const withoutCity = removeFilterFromCriteria(criteria, "cities:Americana");
    expect(withoutCity.cities).toEqual(["Santa Bárbara d'Oeste"]);
    expect(withoutCity.q).toBe("operador");
    expect(withoutCity.salary?.min_amount).toBe(2200);

    const withoutSalary = removeFilterFromCriteria(withoutCity, "salary");
    expect(withoutSalary.salary).toBeNull();
    expect(withoutSalary.benefits?.required).toEqual(["vt", "vr"]);

    const withoutVt = removeFilterFromCriteria(withoutSalary, "benefits.required:vt");
    expect(withoutVt.benefits?.required).toEqual(["vr"]);
  });
});

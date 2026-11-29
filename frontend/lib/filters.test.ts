import { describe, expect, it } from "vitest";

import { parseCitySlug, parseFiltersFromSearchParams } from "@/lib/filters";

describe("parseFiltersFromSearchParams (D-14)", () => {
  it("ignores unknown/old city slugs and returns city null", () => {
    expect(
      parseFiltersFromSearchParams(new URLSearchParams("city=sao-paulo")).city,
    ).toBeNull();
    expect(
      parseFiltersFromSearchParams(new URLSearchParams("city=rio-de-janeiro"))
        .city,
    ).toBeNull();
    expect(
      parseFiltersFromSearchParams(new URLSearchParams("city=belo-horizonte"))
        .city,
    ).toBeNull();
    expect(
      parseFiltersFromSearchParams(new URLSearchParams("city=remoto")).city,
    ).toBeNull();
    expect(
      parseFiltersFromSearchParams(new URLSearchParams("city=unknown-city")).city,
    ).toBeNull();
  });

  it("accepts supported v1.6 city slugs", () => {
    expect(
      parseFiltersFromSearchParams(new URLSearchParams("city=americana")).city,
    ).toBe("americana");
    expect(
      parseFiltersFromSearchParams(new URLSearchParams("city=nova-odessa")).city,
    ).toBe("nova-odessa");
    expect(
      parseFiltersFromSearchParams(
        new URLSearchParams("city=santa-barbara-doeste"),
      ).city,
    ).toBe("santa-barbara-doeste");
    expect(
      parseFiltersFromSearchParams(new URLSearchParams("city=sumare")).city,
    ).toBe("sumare");
  });

  it("keeps sort/page/q parsing behavior unchanged", () => {
    const filters = parseFiltersFromSearchParams(
      new URLSearchParams("q=dev&city=americana&sort=antigas&page=2&vaga=abc"),
    );
    expect(filters.q).toBe("dev");
    expect(filters.city).toBe("americana");
    expect(filters.sort).toBe("antigas");
    expect(filters.page).toBe(2);
    expect(filters.vaga).toBe("abc");

    const defaults = parseFiltersFromSearchParams(new URLSearchParams(""));
    expect(defaults.q).toBe("");
    expect(defaults.city).toBeNull();
    expect(defaults.sort).toBe("recentes");
    expect(defaults.page).toBe(1);
    expect(defaults.vaga).toBeNull();
  });
});

describe("parseCitySlug", () => {
  it("returns null for unknown/old slugs and accepts supported slugs", () => {
    expect(parseCitySlug("sao-paulo")).toBeNull();
    expect(parseCitySlug("remoto")).toBeNull();
    expect(parseCitySlug("americana")).toBe("americana");
    expect(parseCitySlug("sumare")).toBe("sumare");
  });
});

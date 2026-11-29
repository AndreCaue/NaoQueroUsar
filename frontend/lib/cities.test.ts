import { describe, expect, it } from "vitest";

import {
  CITY_OPTIONS,
  cityBySlug,
  cityLabel,
  resolveCitySlugFromText,
} from "@/lib/cities";

describe("cities contract (v1.6 D-13/D-15/D-16)", () => {
  it("exposes exactly 4 options in pt-BR alphabetical order", () => {
    expect(CITY_OPTIONS).toHaveLength(4);
    expect(CITY_OPTIONS.map((option) => option.label)).toEqual([
      "Americana",
      "Nova Odessa",
      "Santa Bárbara d'Oeste",
      "Sumaré",
    ]);
    expect(CITY_OPTIONS.map((option) => option.slug)).toEqual([
      "americana",
      "nova-odessa",
      "santa-barbara-doeste",
      "sumare",
    ]);
  });
});

describe("cityLabel", () => {
  it("returns labels for supported slugs/canonicals", () => {
    expect(cityLabel("americana")).toBe("Americana");
    expect(cityLabel("nova-odessa")).toBe("Nova Odessa");
    expect(cityLabel("santa-barbara-doeste")).toBe("Santa Bárbara d'Oeste");
    expect(cityLabel("sumare")).toBe("Sumaré");
    expect(cityLabel("Sumaré")).toBe("Sumaré");
  });

  it("returns unknown values unchanged", () => {
    expect(cityLabel("sao-paulo")).toBe("sao-paulo");
    expect(cityLabel("Remoto")).toBe("Remoto");
  });
});

describe("cityBySlug", () => {
  it("resolves only supported slugs", () => {
    expect(cityBySlug("americana")?.label).toBe("Americana");
    expect(cityBySlug("nova-odessa")?.label).toBe("Nova Odessa");
    expect(cityBySlug("santa-barbara-doeste")?.label).toBe(
      "Santa Bárbara d'Oeste",
    );
    expect(cityBySlug("sumare")?.label).toBe("Sumaré");
    expect(cityBySlug("sao-paulo")).toBeUndefined();
    expect(cityBySlug("remoto")).toBeUndefined();
    expect(cityBySlug(null)).toBeUndefined();
  });
});

describe("resolveCitySlugFromText", () => {
  it("resolves supported cities by label/canonical/slug case and accent insensitively", () => {
    expect(resolveCitySlugFromText("Americana")).toBe("americana");
    expect(resolveCitySlugFromText("AMERICANA")).toBe("americana");
    expect(resolveCitySlugFromText("Nova Odessa")).toBe("nova-odessa");
    expect(resolveCitySlugFromText("nova-odessa")).toBe("nova-odessa");
    expect(resolveCitySlugFromText("Sumaré")).toBe("sumare");
    expect(resolveCitySlugFromText("sumare")).toBe("sumare");
    expect(resolveCitySlugFromText("Santa Bárbara d'Oeste")).toBe(
      "santa-barbara-doeste",
    );
  });

  it("resolves only safe explicit variants", () => {
    expect(resolveCitySlugFromText("nova odessa")).toBe("nova-odessa");
    expect(resolveCitySlugFromText("nova-odessa")).toBe("nova-odessa");
    expect(resolveCitySlugFromText("sumare")).toBe("sumare");
    expect(resolveCitySlugFromText("sumaré")).toBe("sumare");
    expect(resolveCitySlugFromText("americana")).toBe("americana");
    expect(resolveCitySlugFromText("santa barbara d'oeste")).toBe(
      "santa-barbara-doeste",
    );
    expect(resolveCitySlugFromText("santa barbara d oeste")).toBe(
      "santa-barbara-doeste",
    );
    expect(resolveCitySlugFromText("santa bárbara d'oeste")).toBe(
      "santa-barbara-doeste",
    );
  });

  it("does not resolve SBO, remoto/home office, old cities, or unknown text", () => {
    expect(resolveCitySlugFromText("sbo")).toBeNull();
    expect(resolveCitySlugFromText("SBO")).toBeNull();
    expect(resolveCitySlugFromText("remoto")).toBeNull();
    expect(resolveCitySlugFromText("home office")).toBeNull();
    expect(resolveCitySlugFromText("home-office")).toBeNull();
    expect(resolveCitySlugFromText("trabalho remoto")).toBeNull();
    expect(resolveCitySlugFromText("sao paulo")).toBeNull();
    expect(resolveCitySlugFromText("são paulo")).toBeNull();
    expect(resolveCitySlugFromText("rio de janeiro")).toBeNull();
    expect(resolveCitySlugFromText("belo horizonte")).toBeNull();
    expect(resolveCitySlugFromText("campinas")).toBeNull();
    expect(resolveCitySlugFromText("")).toBeNull();
    expect(resolveCitySlugFromText("   ")).toBeNull();
    expect(resolveCitySlugFromText(null)).toBeNull();
    expect(resolveCitySlugFromText(undefined)).toBeNull();
  });
});

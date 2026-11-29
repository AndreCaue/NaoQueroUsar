/**
 * City map for the public board (v1.6 CITY-01/CITY-03, D-11/D-15).
 *
 * The URL and the API speak **slugs** (`americana`); the UI shows the accented
 * **label** (`Americana`); the database stores the accented **canonical** value.
 * `cityLabel` also accepts folded/slug forms so stale links still render a label.
 */
export type CitySlug =
  | "americana"
  | "nova-odessa"
  | "santa-barbara-doeste"
  | "sumare";

export interface CityOption {
  slug: CitySlug;
  label: string;
  canonical: string;
}

// Fixed pt-BR alphabetical order (D-15): Americana, Nova Odessa,
// Santa Bárbara d'Oeste, Sumaré.
export const CITY_OPTIONS: readonly CityOption[] = [
  { slug: "americana", label: "Americana", canonical: "Americana" },
  { slug: "nova-odessa", label: "Nova Odessa", canonical: "Nova Odessa" },
  {
    slug: "santa-barbara-doeste",
    label: "Santa Bárbara d'Oeste",
    canonical: "Santa Bárbara d'Oeste",
  },
  { slug: "sumare", label: "Sumaré", canonical: "Sumaré" },
];

const CITY_SLUGS = new Set<string>(CITY_OPTIONS.map((option) => option.slug));

/** Case- and accent-insensitive comparison key. */
function fold(value: string): string {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim()
    .toLowerCase();
}

/**
 * Safe explicit variants only (D-09/D-10). Do NOT include ambiguous
 * abbreviations (e.g. SBO) or old/removed cities/remoto aliases.
 */
export const CITY_ALIASES: Readonly<Record<string, CitySlug>> = {
  americana: "americana",
  "nova odessa": "nova-odessa",
  "nova-odessa": "nova-odessa",
  sumare: "sumare",
  "santa barbara d oeste": "santa-barbara-doeste",
  "santa barbara d'oeste": "santa-barbara-doeste",
  "santa barbara doeste": "santa-barbara-doeste",
  "santa-barbara-d-oeste": "santa-barbara-doeste",
  "santa-barbara-doeste": "santa-barbara-doeste",
};

const CITY_TEXT_TO_SLUG: ReadonlyMap<string, CitySlug> = (() => {
  const entries: Array<[string, CitySlug]> = [];
  for (const option of CITY_OPTIONS) {
    entries.push([fold(option.slug), option.slug]);
    entries.push([fold(option.label), option.slug]);
    entries.push([fold(option.canonical), option.slug]);
  }
  for (const [alias, slug] of Object.entries(CITY_ALIASES)) {
    entries.push([fold(alias), slug]);
  }
  return new Map(entries);
})();

/** Canonical (or label, or slug) → accented label; unknown values unchanged. */
export function cityLabel(canonical: string): string {
  if (!canonical) {
    return "";
  }
  const key = fold(canonical);
  const found = CITY_OPTIONS.find(
    (option) =>
      fold(option.canonical) === key ||
      fold(option.label) === key ||
      fold(option.slug) === key,
  );
  return found ? found.label : canonical;
}

/** URL slug → city option; `null`/unknown slugs have no option. */
export function cityBySlug(slug: string | null): CityOption | undefined {
  if (!slug) {
    return undefined;
  }
  const key = slug.trim().toLowerCase();
  if (!CITY_SLUGS.has(key)) {
    return undefined;
  }
  return CITY_OPTIONS.find((option) => option.slug === key);
}

/**
 * Resolve free text to a supported city slug (exact, accent/case-insensitive).
 * Matches slugs/labels/canonicals and safe explicit aliases; returns null for
 * old/ambiguous/remote/SBO inputs and non-matches (D-09/D-10).
 */
export function resolveCitySlugFromText(
  value: string | null | undefined,
): CitySlug | null {
  if (typeof value !== "string") {
    return null;
  }
  const key = fold(value);
  if (!key) {
    return null;
  }
  return CITY_TEXT_TO_SLUG.get(key) ?? null;
}

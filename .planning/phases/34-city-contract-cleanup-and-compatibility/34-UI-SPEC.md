---
phase: 34
slug: city-contract-cleanup-and-compatibility
status: draft
shadcn_initialized: false
preset: none
created: 2026-11-29
---

# Phase 34 — UI Design Contract

> Visual and interaction contract for Phase 34: City Contract, Cleanup, and Compatibility. Generated for `/gsd-ui-phase`; verified by `gsd-ui-checker`.

**Scope boundary:** This phase changes city contract UI/copy surfaces only (public filter chips, admin city chips, public/admin city validation feedback, chat/intent city guidance). It does not introduce new screens, new component libraries, salary normalization UI (Phase 35), social draft auto-prefill UI (Phase 36), or admin back-navigation (Phase 37).

---

## Design System

| Property | Value |
|----------|-------|
| Tool | none (no shadcn; user declined init) |
| Preset | not applicable |
| Component library | none (project-native React + Tailwind v4) |
| Icon library | Inline SVG icons (existing project pattern in `frontend/components/board/icons.tsx`, `frontend/components/admin/icons.tsx`; no new icon dependency) |
| Font | `ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif` (existing `--font`/body stack in `frontend/app/(public)/public.css` and `frontend/app/admin/admin.css`) |

**Source:** Existing codebase tokens/CSS. No `components.json`, no Tailwind config file detected; design tokens are defined in `frontend/app/(public)/public.css` and `frontend/app/admin/admin.css`.

---

## Spacing Scale

Declared values (must be multiples of 4). Use existing Tailwind spacing scale; do not introduce arbitrary pixel values except documented exceptions.

| Token | Value | Usage |
|-------|-------|-------|
| xs | 4px | Icon gaps, tight inline spacing |
| sm | 8px | Chip gaps (`gap-2`), compact element spacing |
| md | 16px | Default padding/gaps (`px-4`, `py-4`, `gap-4`) |
| lg | 24px | Section padding / card internal rhythm |
| xl | 32px | Layout gaps / major block separation |
| 2xl | 48px | Major section breaks |
| 3xl | 64px | Page-level spacing / hero/empty-state breathing room |

Exceptions: `44px` minimum touch target (`min-h-11`, `.touch-target`) for buttons/chips/inputs per existing accessibility pattern; `1px` borders; `2px` focus outline; dialog radii `12px`/`16px` as existing tokens.

---

## Typography

| Role | Size | Weight | Line Height |
|------|------|--------|-------------|
| Body | 16px (`text-base`) | 400 | 1.5 |
| Label | 14px (`text-sm`) | 400/600 (600 for active/strong labels) | 1.5 |
| Heading | 20px (`text-xl`) | 600 | 1.2 |
| Display | 28px (`text-3xl` or existing page heading) | 600 | 1.2 |

**Source:** Existing Tailwind utility usage in board/admin components. No new font sizes/weights for Phase 34. Keep body/input text at `text-base` on mobile to avoid iOS zoom; chips/metadata may use `text-sm`.

---

## Color

| Role | Value | Usage |
|------|-------|-------|
| Dominant (60%) | `#0f0a1a` (`--color-canvas`) | Page background, input background, main surfaces |
| Secondary (30%) | `#1a1025` (`--color-surface`) | Cards, dialogs, elevated surfaces |
| Accent (10%) | `#8b5cf6` / `#a78bfa` / `#7c3aed` family (`--color-accent`, `--color-accent-soft`, `--color-accent-strong`, `--color-accent-strong-hover`) | Primary interactive controls only: active city chip fill, focus ring, hover/active border emphasis, primary CTA/button states already using accent |
| Destructive | `#f87171` (`--color-danger`) | Destructive actions/errors only; not used for normal city filter states |

**Supporting tokens (existing, keep consistent):**
- Text: `#e2e8f0` (`--color-fg`), `#b8a9cc` (`--color-fg-muted`)
- Borders: `#2a1f3d` (`--color-line` decorative), `#6d5a91` (`--color-line-strong` controls)
- Accent text/focus: `#a78bfa` (`--color-accent-soft`)
- Filled CTA: `#7c3aed` (`--color-accent-strong`), hover `#6d28d9` (`--color-accent-strong-hover`)

Accent reserved for: active filter chip state, focus-visible outlines, interactive hover/focus border/text emphasis on controls, and existing primary actions. **Never** use accent as decorative background for non-interactive city labels or validation copy.

---

## Copywriting Contract

| Element | Copy |
|---------|------|
| Primary CTA | No new primary CTA in Phase 34. Existing CTAs remain unchanged (e.g., board search/clear interactions, admin review actions). |
| Empty state heading | No new empty-state screen. Existing public empty state remains; if city filter yields no results, keep existing board empty-state pattern and do not invent a city-specific dead end. |
| Empty state body | If surfaced by existing pattern: keep actionable pt-BR guidance; do not suggest unsupported cities. When referencing supported coverage, list only: Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré. |
| Error state | Admin/schema city validation (strict): `Cidade inválida. Use uma das cidades suportadas: Americana, Nova Odessa, Santa Bárbara d'Oeste, Sumaré.` (exact text may vary slightly, but must be pt-BR, clear, actionable, and list only the 4 cities; no silent coercion). |
| Destructive confirmation | Not applicable in Phase 34 UI. CITY-02 cleanup is a deterministic Alembic migration with evidence artifact; no admin-facing destructive confirmation UI is added. |

### Phase 34 Required Copy/Behavior Contracts

| Surface | Contract | Source |
|---------|----------|--------|
| Public city filter chips | Always render the 4 cities in fixed pt-BR alphabetical order: `Americana`, `Nova Odessa`, `Santa Bárbara d'Oeste`, `Sumaré`, plus `Todas`. Do not hide cities when there are no active jobs. | D-13, D-15 |
| Admin city filter chips | Same 4-city set, same order, same canonical source/adapter behavior as public. | D-16, D-15, D-11 |
| Old/unknown public city URL (`?city=sao-paulo`, `rio-de-janeiro`, `belo-horizonte`, `remoto`, unknown) | Ignore unknown city filter, respond/render 200, no 400, no redirect loop, no filter applied. UI shows `Todas`/no city chip selected. | D-14 |
| Chat/intent city guidance | List only the 4 supported cities and explicitly state that `Remoto` is outside current regional coverage. Never present Remoto as a supported city filter. | D-07, D-06 |
| Extraction/admin review reason (Remoto/out-of-whitelist) | Specific pt-BR reason; no silent coercion. Remoto example direction: indicate `Remoto` is outside regional coverage and list supported cities. Out-of-whitelist/ambiguous: clear `needs_review`/validation reason naming supported cities. | D-05, D-12, CITY-03 |
| City labels/slugs | Display labels: `Americana`, `Nova Odessa`, `Santa Bárbara d'Oeste`, `Sumaré`. Slugs/canonical mapping must be consistent across frontend/backend adapters and tests. | D-11, D-15 |

**Copy tone:** clear, operational, pt-BR, no blame, no silent fallback. When rejecting/ignoring a city, state what is supported.

---

## Component Behavior Contract (Phase 34)

| Component / Surface | Visual / Interaction Contract |
|---------------------|-------------------------------|
| `frontend/components/board/BoardToolbar.tsx` city chips | Render fixed 4 options from canonical city contract; do not filter by `availableCities` for visibility. `Todas` uses active filled style when `filters.city === null`. Active city chip uses filled accent (`bg-accent-strong text-white`); inactive chips use `border-line-strong text-fg` with hover accent border/text. Chips remain keyboard focusable, `aria-pressed` accurate, min touch target 44px. |
| `frontend/components/admin/CityChips.tsx` | Same visual and ordering contract as public chips. Keep `role="group"` and `aria-label="Filtrar por cidade"`. Selected state styling remains consistent with existing admin tokens. |
| Search-to-city resolution (`resolveCitySlugFromText`) | Only resolve safe explicit variants for the 4 supported cities (D-09/D-10). Do not resolve `SBO`, ambiguous abbreviations, or `Remoto` to a supported city. |
| Invalid/unknown city feedback | Strict surfaces (admin/schema/filter validation where currently strict): visible pt-BR validation error; no silent remap. Lenient public URL parse: ignore unknown slug and keep page usable (200). |
| Chat guidance / limitation text | If city limitation text is shown, it must name only the 4 supported cities and explicitly say Remoto is outside regional coverage; visual style follows existing muted/helper text patterns (`text-fg-muted`, `text-sm`/existing). |

---

## Registry Safety

| Registry | Blocks Used | Safety Gate |
|----------|-------------|-------------|
| shadcn official | none | not required (shadcn not initialized) |
| third-party registries | none | not applicable — no third-party registry blocks declared |

No new UI dependencies, no third-party component registry blocks, no `components.json` changes in Phase 34.

---

## Checker Sign-Off

- [ ] Dimension 1 Copywriting: PASS
- [ ] Dimension 2 Visuals: PASS
- [ ] Dimension 3 Color: PASS
- [ ] Dimension 4 Typography: PASS
- [ ] Dimension 5 Spacing: PASS
- [ ] Dimension 6 Registry Safety: PASS

**Approval:** pending

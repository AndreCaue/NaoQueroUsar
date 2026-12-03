---
phase: 35
slug: salary-default-normalization
status: draft
shadcn_initialized: false
preset: none
created: 2026-11-29
---

# Phase 35 — UI Design Contract

> Visual and interaction contract for Phase 35. This phase is backend write-boundary normalization with minimal UI surface; the contract preserves existing UI behavior and specifies the salary states touched by SALR-02.

**Phase goal:** New or touched job records never persist missing salary; they normalize to `"A combinar"` without mutating untouched legacy records.

**Requirements:** SALR-01, SALR-02

**Sources:** 35-CONTEXT.md (D-01..D-10), 35-RESEARCH.md, REQUIREMENTS.md, ROADMAP.md, existing frontend components/CSS tokens.

---

## Design System

| Property | Value |
|----------|-------|
| Tool | none (no `components.json`; existing Tailwind v4 + CSS token system) |
| Preset | not applicable |
| Component library | none (project-native React components) |
| Icon library | project-local SVG icon components (`frontend/components/admin/icons.tsx`, `frontend/components/board/icons.tsx`) |
| Font | `ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif` |

**shadcn gate:** Not applicable. Phase 35 introduces no new UI components or screens; it preserves the existing public/admin design system. No shadcn initialization required.

---

## Spacing Scale

Declared values (multiples of 4). Use existing Tailwind spacing utilities; do not introduce arbitrary px values for new salary-related UI.

| Token | Value | Usage |
|-------|-------|-------|
| xs | 4px | Icon gaps, tight inline spacing |
| sm | 8px | Compact gaps, chip/button internal rhythm |
| md | 16px | Default padding/gap (`p-4`, `gap-4`) |
| lg | 24px | Section spacing (`pt-6`, `mt-6`) |
| xl | 32px | Major block separation |
| 2xl | 48px | Reserved layout spacing (no new use in this phase) |
| 3xl | 64px | Reserved page-level spacing (no new use in this phase) |

Exceptions: `44px` minimum touch target (`min-h-11` / `h-11 w-11`) for all interactive controls — accessibility exception, not a spacing token.

---

## Typography

Existing system typography (from `public.css`/`admin.css` and components). No new type scale.

| Role | Size | Weight | Line Height |
|------|------|--------|-------------|
| Body | 16px (`text-base`) | 400 (normal) | 1.5 (`leading-relaxed` where used) |
| Label/Meta | 14px (`text-sm`/`text-[14px]`) | 400/600 as existing | 1.5 default |
| Heading | 20px (`text-xl`/`text-[20px]`) | 600 (`font-semibold`) | 1.25 (`leading-tight`) |
| Display/Page | 28px (existing page headings only) | 600 (`font-semibold`) | 1.2 (`leading-tight`) |

Constraint: Do not add new font sizes or weights for salary normalization. Reuse existing text roles.

---

## Color

Existing dark purple contract from `frontend/app/(public)/public.css` and `frontend/app/admin/admin.css`.

| Role | Value | Usage |
|------|-------|-------|
| Dominant (60%) | `#0f0a1a` (`--color-canvas`) | Page background |
| Secondary (30%) | `#1a1025` (`--color-surface`) | Cards, dialogs, elevated surfaces |
| Accent (10%) | `#8b5cf6` / `#a78bfa` / `#7c3aed` | Accent reserved for: primary CTA fill (`accent-strong`), hover/focus/active border emphasis, accent text links/chips, focus ring (`accent-soft`) |
| Destructive | `#f87171` (`--color-danger`) | Destructive actions only (Excluir, destructive alerts) |

Supporting neutrals: `--color-fg: #e2e8f0`, `--color-fg-muted: #b8a9cc`, `--color-line: #2a1f3d`, `--color-line-strong: #6d5a91`.

Accent reserved for: primary action buttons, focus-visible ring, interactive hover border/text emphasis, selected/active status accents. **Never** use accent for body text blocks or non-interactive decoration.

---

## Copywriting Contract

Phase 35 introduces no new user-facing screens. Copy changes are limited to salary behavior already supported by existing UI.

| Element | Copy |
|---------|------|
| Primary CTA (admin edit) | `Salvar` (existing) |
| Primary CTA (approve) | `Aprovar` (existing) |
| Salary field label | `Salário` (existing) |
| Salary field placeholder | `Ex.: R$ 2.500 ou A combinar` (existing, keep as-is) |
| Empty state heading | N/A — no new empty state introduced |
| Empty state body | N/A — no new empty state introduced |
| Error state | Reuse existing inline/form/toast error patterns. No new salary-specific error copy required; invalid/missing salary on touched write normalizes to `"A combinar"` per D-02/D-03. |
| Destructive confirmation | N/A — phase adds no destructive action |

### Salary Display Contract (Locked by D-08/D-09/D-10)

| Surface | Missing/null/blank legacy salary (untouched) | Touched/saved missing salary | Explicit non-empty salary |
|---------|-----------------------------------------------|------------------------------|---------------------------|
| Public JobCard | Hide salary row (current behavior) | Show `Salário: A combinar` after persisted normalization | Show persisted value |
| Public JobDetailDialog | Hide salary section (current behavior) | Show `Salário` section with `A combinar` | Show persisted value |
| Public ChatResultItem | Hide salary line (current behavior) | Show `Salário: A combinar` | Show persisted value |
| Admin ReviewRow | Hide salary line (current behavior) | Show `Salário: A combinar` | Show persisted value |
| Admin EditJobDialog field | Initialize empty input when `job.salary` is null (D-10) | On save, backend normalizes empty/blank/null to `"A combinar"`; reopened record shows `A combinar` | Preserve explicit non-empty value; trim edges on write (D-04) |

**Critical:** No presentation-only fallback may write to DB (D-09). Untouched legacy rows remain visually unchanged until a write boundary touches them (D-08).

---

## Component / State Contract

No new components. Preserve existing component behavior and touch only salary write/read semantics.

| Component | File | Phase 35 Contract | Visual Change |
|-----------|------|-------------------|---------------|
| `EditJobDialog` | `frontend/app/admin/review/EditJobDialog.tsx` | Salary input remains text field, max 80, placeholder unchanged. Null salary loads as empty string. Submit may send `salary: form.salary.trim() || null`; backend normalizes touched blank/null/whitespace to `"A combinar"`. Omitted salary in other update payloads must not mutate (backend D-01). | None |
| `ReviewRow` | `frontend/components/admin/ReviewRow.tsx` | Continues to render salary only when `job.salary` is truthy. After approve/update normalization, touched jobs may display `"A combinar"`. | None |
| `JobCard` | `frontend/components/board/JobCard.tsx` | Continues to hide salary when trimmed value is absent. | None |
| `JobDetailDialog` | `frontend/components/board/JobDetailDialog.tsx` | Continues to hide salary section when `hasText(job.salary)` is false. | None |
| `ChatResultItem` | `frontend/components/board/chat/ChatResultItem.tsx` | Continues to hide salary when trimmed value is absent. | None |

### Interaction States

| State | Contract |
|-------|----------|
| Default | Existing styles unchanged. |
| Focus | Use existing `focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft`. |
| Disabled/busy | Existing disabled opacity/cursor behavior; no new busy pattern. |
| Error | Existing inline `role="alert"` / toast patterns. |
| Legacy null salary | Hidden in display surfaces; empty in edit field; no fake "A combinar" badge/label injected client-side. |

---

## Registry Safety

| Registry | Blocks Used | Safety Gate |
|----------|-------------|-------------|
| shadcn official | none | not required |
| third-party | none | not applicable |

No third-party registries declared. No `shadcn view` audit required.

---

## Checker Sign-Off

- [ ] Dimension 1 Copywriting: PASS
- [ ] Dimension 2 Visuals: PASS
- [ ] Dimension 3 Color: PASS
- [ ] Dimension 4 Typography: PASS
- [ ] Dimension 5 Spacing: PASS
- [ ] Dimension 6 Registry Safety: PASS

**Approval:** pending

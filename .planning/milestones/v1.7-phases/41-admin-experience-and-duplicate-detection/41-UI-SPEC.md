---
phase: 41
slug: admin-experience-and-duplicate-detection
status: approved
shadcn_initialized: false
preset: none
created: 2026-12-06
reviewed_at: 2026-12-05
---

# Phase 41 — UI Design Contract

> Visual and interaction contract for the Phase 41 admin review + extraction UI changes. Source of truth for planner/executor. Generated from CONTEXT.md, RESEARCH.md, REQUIREMENTS.md, and existing admin UI code.

**Scope (this phase only):** Surface DB-wide duplicate detection evidence and admin operational counters in the existing admin extraction/review flow. No new screen, no merge, no ignore-duplicate action, no bulk actions, no workflow/status changes.

---

## Design System

| Property | Value |
|----------|-------|
| Tool | none (manual) |
| Preset | not applicable |
| Component library | none — existing React client components (`frontend/components/admin/*`, `frontend/app/admin/*`) |
| Icon library | existing inline SVG icons in `frontend/components/admin/icons.tsx` (`Check`, `Pencil`, `Trash`, `Spinner`, `X`, etc.); reuse only |
| Font | project default sans (system/Tailwind default stack as currently rendered); no new font |

**shadcn gate:** `components.json` not found. Existing Next.js 16 + Tailwind v4 + CSS-var admin UI is established; Phase 41 preserves it. No shadcn init, no new registry.

---

## Spacing Scale

Declared values (multiples of 4). Align with existing Tailwind spacing used in admin screens.

| Token | Value | Usage |
|-------|-------|-------|
| xs | 4px | icon/text gap, tight inline metadata (`gap-1`) |
| sm | 8px | compact gaps, badge padding-y, between small controls (`gap-2`, `p-2`) |
| md | 16px | default card padding, block padding, form/control gaps (`p-4`, `gap-4`) |
| lg | 24px | section spacing inside panels (`space-y-6` / `p-6`) |
| xl | 32px | page vertical rhythm (`py-8`, major block separation) |
| 2xl | 48px | reserved for page-level breaks (not required by this phase) |
| 3xl | 64px | not used in admin phase surfaces |

Exceptions:
- Existing 12px radius/badge paddings remain (`rounded-[12px]`, `px-3 py-1`) — already in codebase, do not churn.
- Touch targets remain min 44px height (`min-h-11`) for all buttons/links/actions (existing pattern, accessibility exception over compact spacing).

---

## Typography

Declared scale for Phase 41 (max 2 weights): **400** and **600** only.

| Role | Size | Weight | Line Height |
|------|------|--------|-------------|
| Body | 14px (`text-sm` / `text-[14px]`) | 400 regular | 1.5 (`leading-normal` / default body) |
| Label | 12px (`text-xs` / `text-[12px]`) for metadata/reason microcopy; 14px for button labels | 400 regular (metadata) / 600 semibold (buttons, badges, summary labels) | 1.5 |
| Heading | 20px (`text-[20px]` / `text-xl`) | 600 semibold | 1.25 (`leading-tight`) |
| Display | 20px (admin page h1 review context) / existing paste h1 unchanged | 600 semibold (Phase 41 display elements) | 1.2 |

Notes:
- No new font sizes introduced. Reuse existing 12/14/20px sizes already present.
- Long text (reason/snippet/title) keeps `overflow-wrap:anywhere` / `text-wrap:balance` where already used.
- Existing legacy (do not introduce in new Phase 41 elements): some existing admin classes may still render `500` (medium) or `700` (bold), such as the current paste-page h1. Do not add `500`/`700` to new Phase 41 UI; if touching an existing legacy element, preserve its weight but do not propagate it.

---

## Color

| Role | Value | Usage |
|------|-------|-------|
| Dominant (60%) | `#0f0a1a` (`--bg-dark-900` / `bg-canvas`) | Page background, expanded evidence panels, input/summary surfaces |
| Secondary (30%) | `#1a1025` (`--bg-dark-800` / `bg-surface`) + `#2a1f3d` line tokens (`border-line` / `border-line-strong`) | Cards, review rows, dialogs, batch blocks |
| Accent (10%) | `#8b5cf6` / `#a78bfa` (`--color-primary-500/400`, `accent*` classes) | Primary action (Aprovar button fill), active/focus border, primary links/CTAs, admin focus ring |
| Destructive | `#f87173`/existing `danger` token (`text-danger`, `border-danger`, `rgba(248,113,113,*)`) | Excluir action and error states only |

Accent reserved for: primary Approve action, focus-visible rings/borders, active interactive border (`hover:border-accent`), primary retry/reprocess action affordance, and links to admin/public destinations that are primary navigation actions. Accent is NOT used for duplicate warning badges, status-neutral counters, or informational evidence blocks.

Semantic support colors (existing, limited use):
- Warning/review signal: existing warning tokens (`text-warning-soft`, `border-warning`, `bg-[rgba(250,204,21,0.1/0.08)]`) for "Possível duplicata" / "Duplicata exata" badge and duplicate counter emphasis only when count > 0.
- Muted/informational: `text-fg-muted`, `bg-canvas`, `border-line` for reason text, evidence metadata, empty counters.

Contrast/legibility: keep text on dark surfaces using existing `text-fg` (#e2e8f0) / `text-fg-muted`; never place muted body copy below 14px except existing 12px metadata already in use.

---

## Copywriting Contract

| Element | Copy |
|---------|------|
| Primary CTA | `Aprovar` (existing, unchanged) — confirms/publishes valid job |
| Secondary CTA | `Editar` (existing, unchanged) |
| Destructive CTA | `Excluir` (existing, unchanged) — removes item from queue (hard delete) |
| Duplicate badge (possible) | `Possível duplicata` |
| Duplicate badge (exact) | `Duplicata exata` |
| Duplicate block heading | `Possível duplicata encontrada` (or `Duplicata exata encontrada` when exact) |
| Duplicate reason label | `Motivo:` {deterministic short reason from evidence} |
| Duplicate matched fields label | `Campos coincidentes:` {comma-separated pt-BR labels} |
| Duplicate candidates label | `Candidatas encontradas` |
| Candidate public link label | `Ver vaga publicada` (only when candidate status is published) |
| Candidate unpublished label | `Vaga não publicada` + status/date summary (no public link) |
| Needs-review reason label | `Motivo da revisão:` {reason} |
| Missing fields label | `Campos para revisar:` {field labels} |
| Empty state heading | `Nenhuma vaga para revisar` (existing) |
| Empty state body | `Quando surgir algo novo, aparece aqui. Nada para revisar agora.` (existing) |
| Review load error | `Não foi possível carregar a fila. Tente novamente.` (existing fallback) |
| Extraction load error | `Não foi possível consultar o status da extração. Tente novamente em instantes.` (existing fallback) |
| Retry action (erro/carregamento) | `Tentar novamente` |
| Destructive confirmation | `Excluir vaga`: `Esta ação remove a vaga. Essa ação não pode ser desfeita.` (existing) |

Copy rules (Phase 41):
- All user-facing copy in pt-BR.
- Reasons are factual and specific (name matched fields/condition); never blame the admin and never claim certainty for "possível duplicata".
- No "Ignorar duplicata", no "Mesclar", no batch-action copy.
- Do not show internal IDs as primary text; IDs may appear only in developer logs, not in UI.

---

## Component Contracts (Phase 41)

### 1) Review Queue Summary Counters (`frontend/app/admin/review/ReviewQueue.tsx`)

**Placement:** Below page subtitle / above tabs (or directly above list), inside existing page flow. Mobile-first: wraps to multiple lines.

**Content (minimum useful, D-12):**
- `Pendentes: {n}`
- `Precisam revisão: {n}`
- `Duplicatas sinalizadas: {n}` (count of items in current loaded scope marked duplicate; show 0)
- `Incompletas: {n}` (items with missing/review-required fields signal; show 0)

**Visual:**
- Reuse existing badge/chip style: `inline-flex items-center rounded-full border border-line bg-canvas px-3 py-1 text-[14px] text-fg-muted`.
- When `Duplicatas sinalizadas > 0`, use warning emphasis variant: `border-warning bg-[rgba(250,204,21,0.08)] text-warning-soft`.
- Container: `flex flex-wrap gap-2`.
- No new dashboard card, no charts.

**States:**
- Loading: show skeleton-neutral placeholders or keep previous counts; do not layout-shift badly.
- Error: counters may be hidden if unavailable; page error state remains the existing error block with action `Tentar novamente` (recovery path).

### 2) Review Row Duplicate Signal (`frontend/components/admin/ReviewRow.tsx`)

**Placement:** Inside existing card, after metadata/salary and before actions (or directly below source snippet block), keeping actions at card bottom.

**Badge (D-05):**
- Render only when item has duplicate evidence.
- Label: `Possível duplicata` (possible) / `Duplicata exata` (exact).
- Style: `rounded-full border border-warning bg-[rgba(250,204,21,0.10)] px-3 py-1 text-[14px] text-warning-soft`.
- Position: near status badge area (top-right cluster) OR in body near reason; prefer top-right cluster for fast scan, but keep wrap-safe.

**Evidence block (D-05, D-07, D-14):**
- Expandable block using native `<details>` inside the card.
- `<summary>` min-h 44px, text 14px semibold/mid, `cursor-pointer`, `text-fg`, focus-visible ring accent.
- Default collapsed.
- Body (`bg-canvas border border-line rounded-lg p-3 mt-2`) shows:
  - `Motivo:` short reason
  - `Campos coincidentes:` matched field labels (only when present)
  - `Score:` optional numeric/percent-free textual confidence only if already deterministic and useful (e.g. `alto/médio` or raw score label `pontuação: 0.82`); do not invent fake % compatibility
  - `Candidatas encontradas` list (max 3 shown inline; each item shows title, company or `Empresa não informada`, city, status label, date)
  - Public link for published candidate: `Ver vaga publicada` -> `/job/{id}` (new tab optional not required; same-tab is fine). Link style: `text-accent-soft underline underline-offset-4 min-h-11 inline-flex items-center`.
  - Non-published candidate: no public link; show `Vaga não publicada` + status.

**Needs-review/incomplete reason (D-14):**
- When `needs_review_reason`/missing-field reasons exist (including non-duplicate), show a visible reason block (non-expandable is fine when short; expandable if long).
- Style: `rounded-lg border border-line bg-canvas p-3 text-[14px]`.
- Label `Motivo da revisão:` in 600 weight; reason body 400.
- Missing fields rendered as small chips/list: `border-line-strong bg-surface text-fg-muted`.

**States:**
- No evidence: no badge, no empty duplicate block.
- Missing candidate fields: show `—`/`não informada` fallbacks, never blank broken layout.
- Long reasons/snippets: wrap (`whitespace-pre-wrap`, `overflow-wrap:anywhere`), no horizontal overflow.

### 3) Extraction Summary / Operational Visibility (`frontend/app/admin/paste/ExtractForm.tsx`)

**Placement:** Existing "Resumo da extração" card area.

**Add/confirm counters (D-12, ADM-AI-09):**
- Keep existing counters: status, lotes concluídos, salvas (pendentes), precisam revisão, descartadas.
- Add `Duplicatas sinalizadas: {n}` when backend provides count; otherwise derive only if unambiguous. Do not guess.
- Add `Incompletas para revisão: {n}` only when backend provides explicit count/signal.

**Visual:** reuse existing `.badge`/chip pattern already in screen (`badge` class / existing rounded chip styles).

**States:**
- Queued/running: counters update on poll.
- Terminal partial/failed: keep counters visible with existing error/warning blocks; extraction load/poll error copy includes recovery path (`Tente novamente em instantes.`) and existing batch retry action remains `Reprocessar lote`.
- Cap reached: keep existing warning block unchanged.

### 4) Actions and Safety (D-06, D-13, D-15)

- Keep only `Aprovar`, `Editar`, `Excluir` actions on review items.
- No new action buttons/menus for merge, ignore, bulk select, or bulk approve/delete.
- `Aprovar` remains disabled while row busy and shows existing spinner/`Aprovando...` state.
- `Excluir` opens existing confirmation dialog; confirm copy unchanged.
- Duplicate evidence is informational only; it MUST NOT block the admin from using existing Edit/Approve/Delete decisions.

---

## Interaction & Accessibility Contract

- Touch targets: all interactive controls >= 44px height (`min-h-11`).
- Keyboard: tabs, action buttons, expandable summary, and links are keyboard reachable in DOM order.
- Focus visible: use existing accent focus ring/border pattern (`focus-visible:ring-2 focus-visible:ring-accent/60` or existing border change). Never remove focus outline.
- Expand/collapse: `<details>/<summary>` uses native semantics; summary label is descriptive (`Ver detalhes da duplicata` / visible summary text).
- Color is not the only signal: duplicate status uses badge text + reason block + iconography optional (not required).
- Live updates: existing polling/toasts remain; new counters use polite text updates (no assertive alerts except existing errors).
- Mobile: cards stack vertically, badges wrap (`flex-wrap`), no horizontal scroll at 320px width.

---

## Copy/State Matrix

| State | Where | User sees |
|------|-------|-----------|
| No duplicates | Review row | No duplicate badge/block; normal card |
| Possible duplicate (DB-wide) | Review row + counters | `Possível duplicata` badge, collapsed details block, duplicate counter increments |
| Exact duplicate (DB-wide) | Review row + counters | `Duplicata exata` badge, collapsed details block, duplicate counter increments |
| Needs review (incomplete/ambiguous) | Review row | `Precisam correção` tab/context + `Motivo da revisão` / `Campos para revisar` block |
| Extraction running | Paste page | Existing progress/counters update; actions disabled appropriately |
| Extraction partial/failed | Paste page | Existing error/warning + per-batch failed state + retry action |
| Review load error | Review queue | Error block shows `Não foi possível carregar a fila. Tente novamente.` with `Tentar novamente` action (reload) |
| Extraction load error | Paste page | Error message shows `Não foi possível consultar o status da extração. Tente novamente em instantes.` (recovery path explicit) |
| Admin action error | Review queue | Existing toast/error; optimistic update rolls back (state recovered) |

---

## Registry Safety

| Registry | Blocks Used | Safety Gate |
|----------|-------------|-------------|
| shadcn official | none | not required (shadcn not initialized) |
| third-party registries | none | not applicable |

No third-party UI registry blocks. No `npx shadcn view` required.

---

## Implementation Notes (for planner/executor)

- Preserve existing semantics (D-06/D-13/D-15): approve publishes valid job, delete hard-removes, edit remains in existing modal.
- D-01/D-03/D-04 are backend behavior; UI must only render persisted evidence/reasons returned by admin APIs.
- Do not add new routes/screens/modals for compare/merge/ignore.
- Keep public job payload contact-free; duplicate candidate details shown in admin UI must come from admin-only endpoints.
- Prefer additive TypeScript types in `frontend/lib/api.ts` (`review_reasons`, `duplicate_evidence`, optional counts) so existing screens remain compatible.

---

## Checker Sign-Off

- [ ] Dimension 1 Copywriting: PASS
- [ ] Dimension 2 Visuals: PASS
- [ ] Dimension 3 Color: PASS
- [ ] Dimension 4 Typography: PASS
- [ ] Dimension 5 Spacing: PASS
- [ ] Dimension 6 Registry Safety: PASS

**Approval:** pending

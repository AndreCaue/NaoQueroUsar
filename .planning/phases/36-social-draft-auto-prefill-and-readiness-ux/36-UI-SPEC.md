---
phase: 36
slug: social-draft-auto-prefill-and-readiness-ux
status: draft
shadcn_initialized: false
preset: none
created: 2026-11-29
---

# Phase 36 — UI Design Contract

> Visual and interaction contract for Phase 36: Social Draft Auto-Prefill and Readiness UX. Generated for planner/executor; verified by gsd-ui-checker.

**Phase goal:** Admin gets useful FB/IG drafts automatically at the right job-creation/review moments, with platform readiness clearly enforced and no unsafe publish/overwrite behavior.

**Requirements covered:** SOCL-01, SOCL-02, SOCL-03

---

## Source Inputs

| Source | Decisions Used | Notes |
|--------|----------------|-------|
| `.planning/REQUIREMENTS.md` | SOCL-01, SOCL-02, SOCL-03 | Auto-fill best-effort/idempotent; readiness-aware disabled actions with clear pt-BR indicator; never auto-publish/dispatch/overwrite edited/frozen/published drafts |
| `.planning/ROADMAP.md` | Phase 36 goal, success criteria, open questions | Trigger touchpoints/backend semantics still to resolve at plan time; UI must support readiness-aware, provider-isolated behavior |
| `.planning/STATE.md` | v1.6 flags, pending concerns | Stored readiness only (no live Meta probes during extraction/create); FB/IG independent; FB not-ready contract interaction with `publish_enabled`/approve flow needs plan-time confirmation |
| `frontend/app/admin/admin.css` | Existing tokens/radius/focus/motion | Canonical admin design tokens |
| `frontend/app/admin/review/EditJobDialog.tsx` | Existing FB/IG draft/status patterns | Current readiness banner, status cards, disabled controls, retry/save patterns |
| `frontend/app/admin/review/ReviewQueue.tsx` | Approve toast/optimistic patterns | Social approve feedback already exists |
| `frontend/components/admin/ReviewRow.tsx` | Row badge patterns | Social status badge shown for scheduled/publishing/published/failed |
| `frontend/app/admin/social-posts/SocialPostsClient.tsx` | Status/audit/log patterns | Reuse status labels, retry, reconciliation messaging |
| `frontend/app/admin/integracoes/IntegrationsClient.tsx` | Readiness copy/action patterns | CTA target `/admin/integracoes`; reconnect/verify semantics |
| User decision (2026-11-29) | Design system gate + readiness pattern | Keep existing admin tokens; use banner + disabled actions for readiness UX |

---

## Design System

| Property | Value |
|----------|-------|
| Tool | none — existing Tailwind v4 admin tokens |
| Preset | not applicable |
| Component library | none (hand-rolled React components) |
| Icon library | existing `@/components/admin/icons` (SVG, 1.75 stroke) + inline SVG where already used |
| Font | `ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif` |

**Design system gate (resolved):** `components.json` not found. Project is Next.js 16 + Tailwind v4 with established admin tokens in `frontend/app/admin/admin.css`. User selected **"Manter tokens existentes (Recomendado)"**. Do not initialize shadcn in Phase 36.

**Registry Safety:** not applicable (no shadcn, no third-party registries).

---

## Spacing Scale

Declared values (multiples of 4). Use Tailwind spacing utilities that map to these values.

| Token | Value | Tailwind examples | Usage |
|-------|-------|-------------------|-------|
| xs | 4px | `gap-1`, `p-1`, `mt-1` | Icon/text tight gaps, badge internals |
| sm | 8px | `gap-2`, `p-2`, `mt-2` | Compact element spacing, inline clusters |
| md | 12px | `gap-3`, `p-3`, `py-3` | Compact card padding, field clusters (existing exception allowed by 4px multiple) |
| lg | 16px | `gap-4`, `p-4`, `mt-4` | Default card/form spacing |
| xl | 24px | `gap-6`, `p-6`, `mt-6` | Section padding, major block separation |
| 2xl | 32px | `gap-8` | Layout gaps when needed |
| 3xl | 48px | `py-12` | Major page-level spacing (rare in dialogs) |

**Exceptions:** `min-h-11` (44px) for touch targets is required and allowed. Existing 1px borders and icon sizes (14/16/20px) are allowed. No arbitrary pixel spacing outside token/Tailwind scale except 44px touch target and border widths.

---

## Typography

Use existing admin type scale. Phase 36 changes must not introduce new font families or ad-hoc sizes outside this contract.

| Role | Size | Weight | Line Height | Tailwind / Notes |
|------|------|--------|-------------|------------------|
| Body | 14px | 400 | 1.5 | `text-[14px] leading-relaxed` or default; primary descriptive/status copy |
| Body Strong / Label | 14px | 600 | 1.5 | `text-[14px] font-semibold`; field labels, inline emphasis, banner headings when compact |
| UI Base | 16px | 400 | 1.5 | `text-base`; form controls, primary readable body in inputs/textareas |
| Section Heading | 20px | 600 | 1.2 | `text-[20px] font-semibold leading-tight`; dialog section titles ("Post para Facebook/Instagram") |

**Weights allowed in Phase 36 work:** 400 (regular), 600 (semibold) only. Existing legacy `font-medium` (500) may remain untouched in unrelated code, but new/modified Phase 36 UI should not add it.

---

## Color

Admin theme tokens from `frontend/app/admin/admin.css`. Dark-mode only.

| Role | Value | Usage |
|------|-------|-------|
| Dominant (60%) | `#0f0a1a` (`canvas`) | Page/dialog background, input backgrounds, quiet surfaces |
| Secondary (30%) | `#1a1025` (`surface`) | Cards, dialog shell, elevated containers |
| Border / Divider | `#2a1f3d` (`line`) / `#6d5a91` (`line-strong`) | Borders, separators, secondary button borders |
| Primary text | `#e2e8f0` (`fg`) | Main text |
| Muted text | `#b8a9cc` (`fg-muted`) | Supporting copy, metadata, helper text |
| Accent (10%) | `#8b5cf6` (`accent`), `#a78bfa` (`accent-soft`), `#7c3aed` (`accent-strong`) | Primary actions, active/focus states, selected states, accent badges, key links |
| Destructive | `#f87171` (`danger`) + `#fecaca` (`danger-soft`) | Errors, destructive confirmations/actions, failed status only |

**Accent reserved for:** primary CTAs (`bg-accent-strong`), focus rings/outlines, active tab/chip/button states, links/interactive emphasis, non-destructive status badges (scheduled/publishing/published/ready), and key informational highlights. **Never** use accent as a generic border for all containers.

**Destructive reserved for:** failed/error states, destructive buttons, validation errors, blocking invalid media/caption warnings. Do not use destructive styling for "not ready" informational states; "not ready" uses neutral/warning-neutral treatment (canvas/surface + line/accent-muted + clear text), not danger unless there is an actual error.

**Contrast/visibility:** Text on `canvas`/`surface` must use `fg` or `fg-muted` only. Primary button text is white on `accent-strong`. Disabled controls keep readable labels with `disabled:opacity-50` and `disabled:cursor-not-allowed`.

---

## Copywriting Contract

All user-facing copy in pt-BR. Be explicit, calm, and action-oriented. No internal error codes, no raw stack traces, no "algo deu errado" without next step.

| Element | Copy | Notes |
|---------|------|-------|
| Primary CTA (review dialog) | `Salvar alterações` | Existing; unchanged |
| Secondary CTA (FB draft) | `Salvar rascunho` | Existing; unchanged |
| Secondary CTA (IG draft) | `Salvar rascunho` | Existing; unchanged |
| Generate CTA (FB, no draft) | `Gerar rascunho` | Existing |
| Generate CTA (IG, no draft) | `Gerar legenda` | Existing |
| Regenerate CTA (FB) | `Regenerar com IA` | Existing; destructive confirmation already present |
| Regenerate CTA (IG) | `Regenerar legenda` | Existing |
| Approve CTA (review row) | `Aprovar` | Existing; may show social outcome toast |
| Auto-prefill success (silent) | *(no blocking toast required)* | SOCL-01: draft prefill must not block main admin operation; UI may show draft present on next load. Avoid noisy success toast during extraction/primary save. |
| Auto-prefill partial failure | `Rascunho social não preenchido automaticamente. Você pode gerar manualmente.` | Show as non-blocking inline warning in affected provider section only when auto-prefill was attempted and failed; never block other provider or job flow. |
| FB not ready banner heading | `Facebook não está pronto para publicação` | Use when FB draft exists or section is shown but FB not ready |
| FB not ready banner body | `O rascunho foi mantido, mas a publicação no Facebook fica desabilitada até a integração estar pronta.` | SOCL-02 |
| IG not ready banner heading | `Instagram não está pronto para publicação` | Existing pattern already close; normalize wording |
| IG not ready banner body | `O rascunho foi mantido, mas a publicação no Instagram fica desabilitada até a integração estar pronta.` | SOCL-02 |
| Readiness CTA | `Abrir Integrações` | Existing link to `/admin/integracoes` |
| Readiness unknown/loading | `Verificando prontidão do Instagram...` / `Carregando status da integração...` | Loading state, not an error |
| Readiness check failed | `Não foi possível confirmar a prontidão agora. Tente novamente em alguns instantes.` | Non-blocking; keep draft visible if present |
| Publish action disabled reason (FB not ready) | `Publicação no Facebook indisponível: integração não pronta.` | Tooltip/inline helper near disabled control where space allows |
| Publish action disabled reason (IG not ready) | `Publicação no Instagram indisponível: integração não pronta.` | Inline helper near toggle/save/publish-dependent controls |
| Draft preserved notice | `Rascunho editado pelo admin preservado.` | Optional subtle label when auto-prefill skipped due to edited/frozen/published draft; only if surfaced by backend/state, do not guess |
| Overwrite blocked (system) | *(no user-facing destructive action)* | SOCL-03: never overwrite edited/frozen/published drafts without explicit admin action. No "overwrite automatically" button. |
| Destructive confirmation (FB regenerate) | `Regenerar rascunho` / `Isso vai substituir o texto atual do rascunho. Deseja continuar?` | Existing; keep |
| Destructive confirmation (delete job) | existing delete dialog copy | Unchanged; out of Phase 36 scope except no regressions |
| Empty state (no FB draft) | `Nenhum rascunho gerado` + `Gere um rascunho com IA para revisar o texto antes de aprovar. Se a IA falhar, um modelo padrão será usado.` | Existing |
| Empty state (no IG draft, ready) | `Nenhum rascunho do Instagram` + `Ative a publicação no Instagram desta vaga para gerar ou editar a legenda e revisar a imagem.` | If auto-prefill creates draft, this may rarely show; keep clear |
| Error state (FB draft load/generate/save) | `Não foi possível carregar/gerar/salvar o rascunho do Facebook. Tente novamente.` | Keep specific where existing; include next step |
| Error state (IG draft/media/status) | Existing specific messages retained | Must include next step/correction path |

**Copy rules:**
- Use "rascunho" for draft, "publicação" for publish action/outcome, "integração" for Meta/IG/FB connection readiness.
- Do not say "publicado automaticamente" for draft prefill. Auto-fill creates/preenche rascunho only.
- Do not expose provider internals (token, Graph IDs) except existing operational IDs in audit/status contexts already present.
- "Pronto/não pronto" refers to integration/readiness, not draft text quality.

---

## Component & Interaction Contract (Phase 36)

### Surfaces in Scope

| Surface | File(s) | Phase 36 Change |
|---------|---------|-----------------|
| Review edit dialog — Facebook section | `frontend/app/admin/review/EditJobDialog.tsx` | Show auto-filled draft state; readiness banner when FB not ready; disable publish-dependent actions; preserve existing draft edit/save/regenerate flows |
| Review edit dialog — Instagram section | `frontend/app/admin/review/EditJobDialog.tsx` | Normalize readiness banner + disabled actions; keep draft visible/editable per safety rules; independent from FB |
| Review queue row/card | `frontend/components/admin/ReviewRow.tsx`, `frontend/app/admin/review/ReviewQueue.tsx` | Optional small readiness/draft indicator only if needed; must not add noisy layout. Existing social status badge remains for post lifecycle states |
| Social posts admin list | `frontend/app/admin/social-posts/SocialPostsClient.tsx` | Display auto-prefilled draft/readiness-aware statuses consistently; no auto-publish controls added |
| Integrations page | `frontend/app/admin/integracoes/IntegrationsClient.tsx` | No new behavior required; remains readiness source/CTA destination |

### Readiness State Matrix (UI Contract)

Readiness is **stored readiness** from backend/admin status payloads. No live Meta Graph probe in extraction/create flows.

| Provider | Readiness | Draft exists | UI State | Allowed Actions | Disabled Actions |
|----------|-----------|--------------|----------|-----------------|------------------|
| FB | ready | yes/no | Normal FB draft section | Generate/regenerate, edit text, save draft, schedule mode selection as currently supported | None due to readiness |
| FB | not ready | yes | Banner + draft visible | Edit text if draft not frozen; save draft only if backend contract allows draft edit without publish enablement; `Abrir Integrações` | Publish-now/schedule publish actions, approve-time publish enablement, any control that implies FB will publish |
| FB | not ready | no | Banner/info state | `Abrir Integrações`; manual generate allowed only if it creates draft-only content without implying publish readiness | Publish actions |
| IG | ready | yes/no | Normal IG section | Enable IG toggle, edit caption, generate/regenerate, prepare media, save draft | Publish blocked only by existing validation (caption/media) |
| IG | not ready | yes | Banner + draft visible | View caption/media preview if available; edit caption only if not frozen and backend allows; `Abrir Integrações` | `Publicar no Instagram desta vaga` enablement/publish-dependent save states; media prepare CTA if readiness required |
| IG | not ready | no | Existing not-ready banner pattern | `Abrir Integrações` | IG enable/generate/save/publish controls |

**Independence rule:** FB not ready must not disable IG ready controls, and IG not ready must not disable FB ready controls. Render banners/states per provider section.

### Banner + Disabled Actions Pattern (selected)

For each not-ready provider section:

```
┌─ Banner (rounded-lg, border-line, bg-canvas, p-4) ───────────────┐
│ Heading: 14px semibold fg                                         │
│ Body: 14px fg-muted, explains draft kept + publish disabled        │
│ Reason: 14px fg-muted (backend-provided reason when available)     │
│ CTA: "Abrir Integrações" link, min-h-11, accent-soft               │
└───────────────────────────────────────────────────────────────────┘
```

- Banner appears inside the provider section (`Post para Facebook` / `Post para Instagram`), above editable controls.
- Disabled controls remain visible (not hidden) when they help user understand available flow; use `disabled` + `opacity-50` + `cursor-not-allowed`.
- Do not use destructive red banner for not-ready state; reserve red for actual errors/failures.
- Banner must be keyboard reachable by its CTA link; CTA has visible focus ring.

### Auto-Prefill Behavior (UI-visible consequences)

- On load after extraction/review-create trigger, if draft was auto-created, section shows draft text/caption present with existing "Rascunho salvo" or neutral "Rascunho preenchido automaticamente" label **only when backend provides explicit provenance/state**. Do not invent provenance.
- Auto-prefill failures are non-blocking inline warnings in the affected provider section; primary job/review flow remains usable.
- No spinner blocks the whole dialog because a social prefill is pending. If status unknown, show local loading text in provider section only.
- Never show an automatic publish confirmation. Never trigger retry/publish/dispatch from prefill.

### No-Overwrite Rules (UI)

- If draft status is frozen/published/scheduled/non-editable, keep existing frozen messaging and disable text editing/regenerate controls.
- If draft is admin-edited (dirty or saved with manual edits) and backend indicates preserved, do not replace textarea content on background refresh; only update when user explicitly regenerates/saves or reloads with newer authoritative server draft after explicit action.
- Regenerate remains explicit and keeps confirmation dialog (`Regenerar rascunho`).
- Auto-prefill must not silently replace textarea value while admin is typing. Any background refresh merges only non-conflicting status metadata, or is deferred until dialog reopens.

### Accessibility & Interaction

- All actionable controls >= 44x44px hit area (`min-h-11`, buttons/links).
- Visible focus uses existing `:focus-visible` accent-soft outline from `admin.css`.
- Status badges/icons never rely on color alone; always include text label.
- Inline errors use `role="alert"` (existing pattern).
- Disabled reason is visible as text near control or in banner; not tooltip-only.
- Dialog remains keyboard navigable; Escape/close behavior unchanged.
- `prefers-reduced-motion`: existing global rule in `admin.css` applies; no new motion-dependent meaning.

### Responsive Behavior

- Mobile-first: banners, status cards, and action buttons stack vertically; buttons may become full-width only where existing patterns already do so, otherwise wrap with `flex-wrap gap-2/3`.
- Dialog content remains single-column below `md`, two-column with source snippet aside at `md+` (existing layout).
- Long IDs/URLs/errors keep `[overflow-wrap:anywhere]`.
- No horizontal scroll at 360px viewport width.

---

## States to Cover in Implementation

| State | Facebook | Instagram | Expected UI |
|------|----------|-----------|-------------|
| Ready + draft auto-filled | normal | normal | Draft visible/editable, save/regenerate available, no readiness banner |
| Ready + no draft | empty draft CTA | enable/generate CTA | Existing empty states, no false readiness warning |
| Not ready + draft exists | banner + disabled publish actions | banner + disabled publish actions | Draft visible, clear reason, `Abrir Integrações`, no auto-publish |
| Not ready + no draft | banner/info | banner/info | No publish actions; integration CTA; no crash |
| Provider failure during prefill | inline warning | unaffected/inline warning | Other provider and main job flow unaffected |
| Draft frozen/published | frozen message, controls disabled | frozen message, controls disabled | No overwrite/regenerate without explicit allowed path |
| Readiness unknown/loading | loading text | loading text | No dangerous enabled publish action until state resolved or explicitly safe fallback defined by backend |
| Readiness fetch error | non-blocking error + retry path | non-blocking error + retry path | Keep draft visible; do not falsely claim ready |

---

## Copy/UX Guardrails

- **Never imply auto-publish.** "Preenchido automaticamente" means draft content only.
- **Never hide a preserved draft** because platform is not ready. Keep visible, disable publish actions.
- **Never block the primary job flow** because social prefill/readiness failed.
- **Never couple FB and IG state.** Independent banners, independent disabled controls, independent errors.
- **Use stored readiness.** UI should consume backend readiness/status fields already returned; no client-side Meta probing.

---

## Registry Safety

| Registry | Blocks Used | Safety Gate |
|----------|-------------|-------------|
| shadcn official | none | not required |
| third-party | none | not applicable |

No third-party UI registries or blocks are in scope for Phase 36.

---

## Checker Sign-Off

- [ ] Dimension 1 Copywriting: PASS
- [ ] Dimension 2 Visuals: PASS
- [ ] Dimension 3 Color: PASS
- [ ] Dimension 4 Typography: PASS
- [ ] Dimension 5 Spacing: PASS
- [ ] Dimension 6 Registry Safety: PASS

**Approval:** pending

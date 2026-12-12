# Phase 48: Instrumentação Comportamental das Vagas e Pesquisas - Pattern Map

**Gathered:** 2026-12-11
**Padded Phase:** 48

## Pattern Map

### Utilitários e Tipos de Analytics
- **Analog File:** `frontend/lib/analytics/service.ts` & `frontend/lib/analytics/types.ts`
- **Pattern:** `trackEvent` encapsula sanitização e `window.dataLayer.push`.
- **Excerpt:**
```typescript
import { trackEvent } from "@/lib/analytics/service";

trackEvent("filter_applied", {
  filter_type: "city",
  filter_value: "sao-paulo",
});
```

### Disparo no Modal de Vaga (`JobDetailDialog.tsx`)
- **Analog File:** `frontend/components/board/JobDetailDialog.tsx`
- **Pattern:** Reagir à abertura do modal e disparar `job_view` 1x por vaga/aba.
- **Excerpt:**
```typescript
useEffect(() => {
  if (open && job) {
    trackJobViewOnce(job, initialJob ? "deep_link" : "modal_card");
  }
}, [open, job, initialJob]);
```

### Disparo na Barra de Busca e Filtros (`BoardToolbar.tsx`)
- **Analog File:** `frontend/components/board/BoardToolbar.tsx`
- **Pattern:** Disparar `job_search` ou `filter_applied` quando um filtro/busca for submetido via `commit`.
- **Excerpt:**
```typescript
const commit = (patch: Partial<Filters>) => {
  const next = { ...filters, page: 1, vaga: null, ...patch };
  if (patch.q !== undefined && patch.q.trim() !== "") {
    trackEvent("job_search", { search_term: patch.q.trim() });
  }
  if (patch.city !== undefined) {
    trackEvent("filter_applied", { filter_type: "city", filter_value: patch.city ?? "todas" });
  }
  if (patch.sort !== undefined) {
    trackEvent("filter_applied", { filter_type: "sort", filter_value: patch.sort });
  }
  startTransition(() => {
    router.replace(buildBoardHref(next), { scroll: false });
  });
};
```

### Disparo no Revelador de Contato (`RevealContact.tsx`)
- **Analog File:** `frontend/components/board/RevealContact.tsx`
- **Pattern:** Disparar `job_apply_click` na intenção de revelação e `whatsapp_click` / `email_click` no clique dos links revelados.
- **Excerpt:**
```typescript
const startVerification = () => {
  trackEvent("job_apply_click", { job_id: job.id, channel: "whatsapp" });
  setPhase("verifying");
};

// No clique do link revelado
<a
  href={phoneHref}
  onClick={() => trackEvent("whatsapp_click", { job_id: job.id, channel: "whatsapp" })}
  ...
>
```

### Testes de Analytics (`service.test.ts`)
- **Analog File:** `frontend/lib/analytics/service.test.ts`
- **Pattern:** Testes unitários com Vitest usando `vi.stubGlobal("window", ...)` e validação de `window.dataLayer`.
- **Excerpt:**
```typescript
it("sanitizes PII and truncates parameters before pushing to dataLayer", () => {
  trackEvent("job_view", {
    job_id: "job-123",
    job_title: "Dev em rh@empresa.com",
    city: "São Paulo",
  });
  expect(window.dataLayer?.[0]).toEqual(expect.objectContaining({ event: "job_view" }));
});
```

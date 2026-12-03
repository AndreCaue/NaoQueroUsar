---
phase: 01-phase-01
reviewed: 2026-12-03T23:05:22Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - .env.example
  - .gitignore
  - backend/app/models/job.py
  - frontend/app/globals.css
  - frontend/app/layout.tsx
findings:
  critical: 0
  warning: 7
  info: 0
  total: 7
status: issues_found
---

# Phase 01-phase-01: Code Review Report

**Reviewed:** 2026-12-03T23:05:22Z
**Depth:** standard
**Files Reviewed:** 5
**Status:** issues_found

## Summary

Reviewed 5 source files spanning env/config templates, repository ignore rules, the SQLAlchemy Job model, and the Next.js root layout/styles. No critical security vulnerabilities or data-loss bugs were found in these files, but there are configuration-drift risks, a secret-ignore gap, and model/type correctness issues that should be addressed before relying on these foundations.

## Warnings

### WR-01: Conflicting CORS env var names in `.env.example`

**File:** `.env.example:12-14`
**Issue:** The example defines both `ALLOWED_ORIGINS` and `CORS_ORIGINS`. Backend configuration uses `CORS_ORIGINS` (`backend/app/core/config.py` parses `self.CORS_ORIGINS.split(",")`), while `ALLOWED_ORIGINS` is not used by backend code. Keeping both creates deployment ambiguity and can lead to a misconfigured CORS allowlist.
**Fix:**
```dotenv
# Backend CORS allowlist (comma-separated origins, no trailing slash)
CORS_ORIGINS=http://localhost:3000
```

Remove `ALLOWED_ORIGINS` from the example, or clearly mark it as deprecated/documentation-only if another component truly needs it.

### WR-02: `.gitignore` does not ignore non-local environment file variants

**File:** `.gitignore:1-3,12`
**Issue:** The ignore rules cover `.env`, `backend/.env`, and `.env*.local`, but they do not cover files like `.env.production`, `.env.staging`, `frontend/.env`, or `backend/.env.production`. These files commonly contain real secrets; without an ignore rule they can be committed accidentally.
**Fix:**
```gitignore
.env
.env.*
!.env.example
!.env.*.example
backend/.env
backend/.env.*
!backend/.env.example
!backend/.env.*.example
frontend/.env.local
frontend/.env.*
!frontend/.env.example
!frontend/.env.*.example
.venv/
__pycache__/
*.pyc
.pytest_cache/
node_modules/
.next/
dist/
*.tsbuildinfo
```

Keep explicit `!.env.example` exceptions so template files remain trackable.

### WR-03: `updated_at` is never auto-updated on row modification

**File:** `backend/app/models/job.py:64-68`
**Issue:** `updated_at` has `server_default=text("now()")` but no `onupdate`/`server_onupdate`. SQLAlchemy will not automatically change this field on UPDATE, so records modified after creation will retain a stale `updated_at` timestamp.
**Fix:**
```python
from sqlalchemy import (
    CheckConstraint,
    Enum as SAEnum,
    Index,
    String,
    Text,
    func,
    text,
)

# ...

updated_at: Mapped[datetime] = mapped_column(
    TIMESTAMP(timezone=True),
    nullable=False,
    server_default=func.now(),
    onupdate=func.now(),
)
```

If you prefer DB-side behavior, use a PostgreSQL trigger; the key requirement is that updates refresh the timestamp consistently.

### WR-04: `social_prefill_failures` lacks a Python-side default

**File:** `backend/app/models/job.py:56-58`
**Issue:** The column is `nullable=False` with a server default, but there is no Python-side `default=dict`. When creating a `Job` object in application code before flush/refresh, `job.social_prefill_failures` may be unset/`None`-like depending on ORM state, which can cause avoidable runtime errors.
**Fix:**
```python
social_prefill_failures: Mapped[dict[str, bool]] = mapped_column(
    JSONB,
    nullable=False,
    default=dict,
    server_default=text("'{}'::jsonb"),
)
```

This preserves the DB default while guaranteeing a safe in-memory default for new instances.

### WR-05: `React.ReactNode` used without importing the React type

**File:** `frontend/app/layout.tsx:1,10-14`
**Issue:** The layout types `children` as `React.ReactNode` but does not import `React` or `ReactNode`. With `strict: true` and `jsx: "react-jsx"` in `frontend/tsconfig.json`, this pattern can fail TypeScript compilation because the `React` namespace is not in scope. Other frontend files already use `import type { ReactNode } from "react"`.
**Fix:**
```tsx
import type { Viewport } from "next";
import type { ReactNode } from "react";

import "./globals.css";

export const viewport: Viewport = {
  themeColor: "#0f0a1a",
  colorScheme: "dark",
};

export default function RootLayout({
  children,
}: {
  children: ReactNode;
}) {
  return (
    <html lang="pt-BR" className="dark">
      <body>{children}</body>
    </html>
  );
}
```

### WR-06: Dark-mode CSS variables are duplicated

**File:** `frontend/app/globals.css:3-18`
**Issue:** The same color variables are declared in both `:root` and `.dark`. Since the app always sets `className="dark"` on `<html>`, the duplication creates avoidable maintenance drift when tokens change.
**Fix:**
```css
@import "tailwindcss";

:root {
  color-scheme: dark;
  --color-primary-500: #8b5cf6;
  --color-primary-400: #a78bfa;
  --bg-dark-900: #0f0a1a;
  --bg-dark-800: #1a1025;
  --color-accent-yellow: #facc15;
}

body {
  background: var(--bg-dark-900);
  color: #e2e8f0;
  margin: 0;
}
```

Keep a single source of truth unless a light theme is planned.

### WR-07: Root layout omits default page metadata

**File:** `frontend/app/layout.tsx:1-20`
**Issue:** The root layout exports `viewport` but no `metadata`. For a public job board, missing title/description metadata reduces SEO/share quality and leaves the app without an explicit default document identity.
**Fix:**
```tsx
import type { Metadata, Viewport } from "next";

export const metadata: Metadata = {
  title: "EmpregaNoix",
  description: "A Oportunidade é Nossa! Encontre vagas e contato sem cadastro.",
};

export const viewport: Viewport = {
  themeColor: "#0f0a1a",
  colorScheme: "dark",
};
```

Add the `metadata` export alongside the existing `viewport` export.

---

_Reviewed: 2026-12-03T23:05:22Z_
_Reviewer: OpenCode (gsd-code-reviewer)_
_Depth: standard_

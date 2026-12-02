import { Suspense } from "react";

import { AdminBackToPanelLink } from "@/components/admin/AdminBackToPanelLink";

export default async function Page() {
  const { default: ExtractForm } = await import("./ExtractForm");
  return (
    <div className="py-8">
      <AdminBackToPanelLink />
      <h1 className="text-6xl font-bold tracking-tight mb-3">Admin — Colar vagas</h1>
      <Suspense fallback={<p className="text-fg-muted">Carregando...</p>}>
        <ExtractForm />
      </Suspense>
    </div>
  );
}

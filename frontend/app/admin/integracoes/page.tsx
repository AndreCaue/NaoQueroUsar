import { Suspense } from "react";
import { IntegrationsClient } from "@/app/admin/integracoes/IntegrationsClient";
import { AdminBackToPanelLink } from "@/components/admin/AdminBackToPanelLink";

export default function Page() {
  return (
    <div>
      <AdminBackToPanelLink />
      <h1 className="text-3xl font-semibold leading-tight tracking-tight">
        Integrações
      </h1>
      <p className="mt-2 text-fg-muted">
        Conecte sua Página do Facebook para gerenciar a integração e acompanhar
        a prontidão do Instagram.
      </p>

      <Suspense
        fallback={
          <p className="mt-6 text-fg-muted">Carregando integrações...</p>
        }
      >
        <IntegrationsClient />
      </Suspense>
    </div>
  );
}

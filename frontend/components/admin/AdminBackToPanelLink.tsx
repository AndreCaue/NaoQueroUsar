import Link from "next/link";

export function AdminBackToPanelLink() {
  return (
    <Link
      href="/admin"
      className="mb-2 inline-flex min-h-11 items-center text-sm text-fg-muted transition-colors hover:text-fg focus-visible:text-fg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/60"
    >
      ← Voltar para Painel admin
    </Link>
  );
}

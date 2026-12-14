import Link from "next/link";

export default function JobNotFound() {
  return (
    <div className="pt-8">
      <section className="mx-auto max-w-[640px] rounded-[16px] border border-line bg-surface p-8 text-center">
        <h1 className="text-2xl font-semibold text-fg">Vaga não encontrada</h1>
        <p className="mt-2 text-base text-fg-muted">
          Esta vaga expirou, foi removida ou o link está incorreto.
        </p>
        <Link
          href="/"
          className="mt-6 inline-flex h-11 items-center justify-center rounded-lg border border-line-strong px-4 text-sm font-semibold text-fg transition-colors hover:border-accent hover:text-accent-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft"
        >
          Ver todas as vagas
        </Link>
      </section>
    </div>
  );
}

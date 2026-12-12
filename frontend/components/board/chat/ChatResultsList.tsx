"use client";

import type {
  ChatInterpretation,
  ChatSearchMatchItem,
  ChatSearchResults,
  JobPublic,
  RelaxationSuggestion,
} from "@/lib/api";
import { cityLabel } from "@/lib/cities";
import { ChatResultItem } from "./ChatResultItem";

interface ChatResultsListProps {
  interpretation: ChatInterpretation;
  results?: ChatSearchResults | null;
  items: JobPublic[];
  exactItems?: ChatSearchMatchItem[];
  approximateItems?: ChatSearchMatchItem[];
  exactTotal?: number;
  approximateTotal?: number;
  total: number;
  isLoadingMore: boolean;
  canApply: boolean;
  onLoadMore: () => void;
  onApplyToBoard: () => void;
  onOpenDetail: (
    job: JobPublic,
    trigger?: HTMLElement | null,
    matchBucket?: "exact" | "approximate" | "alternative"
  ) => void;
  onOpenDetailById?: (jobId: string, trigger?: HTMLElement | null) => void;
  onApplyRelaxation?: (suggestion: RelaxationSuggestion) => void;
  onManualSearch: () => void;
}

export function ChatResultsList({
  interpretation,
  results,
  items,
  exactItems = [],
  approximateItems = [],
  exactTotal,
  approximateTotal,
  total,
  isLoadingMore,
  canApply,
  onLoadMore,
  onApplyToBoard,
  onOpenDetail,
  onOpenDetailById,
  onApplyRelaxation,
  onManualSearch,
}: ChatResultsListProps) {
  const isDegraded = interpretation.meta?.degraded === true;
  const hasPartialSupport =
    interpretation.field_statuses?.some((f) => f.status === "aproximado") ||
    (interpretation.limitations?.length ?? 0) > 0;
  const hasBuckets = exactItems.length > 0 || approximateItems.length > 0;
  const hasMore = items.length < total;
  const assistantMessage = results?.assistant_message?.trim() || null;
  const relaxations = results?.relaxations ?? [];
  const alternatives = results?.alternatives ?? [];
  const comparison = results?.comparison ?? null;
  const resolvedExactTotal = exactTotal ?? exactItems.length;
  const resolvedApproxTotal = approximateTotal ?? approximateItems.length;
  const showZeroExactWarning =
    !isDegraded &&
    resolvedExactTotal === 0 &&
    (resolvedApproxTotal > 0 || relaxations.length > 0 || alternatives.length > 0);

  if (
    !isDegraded &&
    items.length === 0 &&
    alternatives.length === 0 &&
    relaxations.length === 0 &&
    !comparison?.items?.length
  ) {
    return (
      <div className="rounded-lg border border-line bg-canvas p-4">
        <p className="text-base font-semibold text-fg">
          {assistantMessage || "Nenhuma vaga encontrada"}
        </p>
        {!assistantMessage ? (
          <p className="mt-1 text-sm text-fg-muted">
            Não encontramos vagas com o que foi aplicado. Ajuste sua mensagem ou use a
            busca manual.
          </p>
        ) : null}
        <button
          type="button"
          onClick={onManualSearch}
          className="mt-3 inline-flex min-h-11 items-center justify-center rounded-lg border border-line-strong px-4 text-sm font-semibold text-fg transition-colors hover:border-accent hover:text-accent-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft"
        >
          Usar busca manual
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {assistantMessage ? (
        <div className="rounded-lg border border-line bg-canvas px-3 py-2.5 text-sm text-fg">
          {assistantMessage}
        </div>
      ) : null}

      {showZeroExactWarning ? (
        <div
          role="status"
          className="rounded-lg border border-accent/40 bg-canvas p-3 text-sm text-fg"
        >
          <p className="font-semibold text-accent-soft">
            Nenhuma vaga atendeu todos os filtros juntos
          </p>
          <p className="mt-1 text-xs text-fg-muted">
            {resolvedApproxTotal > 0
              ? "Veja abaixo opções para relaxar critérios ou vagas aproximadas com informações parciais."
              : "Veja abaixo opções para relaxar critérios ou alternativas próximas."}
          </p>
        </div>
      ) : null}

      {relaxations.length > 0 ? (
        <section aria-label="Sugestões para ampliar a busca" className="space-y-2">
          <p className="text-xs font-semibold text-fg-muted">
            Tente ajustar um filtro:
          </p>
          <div className="flex flex-wrap gap-2">
            {relaxations.map((suggestion) => (
              <button
                key={suggestion.id}
                type="button"
                onClick={() => onApplyRelaxation?.(suggestion)}
                className="inline-flex min-h-11 items-center justify-center rounded-lg border border-accent/40 bg-surface px-3 py-2 text-xs font-semibold text-accent-soft transition-colors hover:border-accent hover:text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft"
              >
                {suggestion.label_ptbr} ({suggestion.result_count})
              </button>
            ))}
          </div>
        </section>
      ) : null}

      {comparison && comparison.items.length > 0 ? (
        <section aria-label="Comparação de vagas" className="space-y-2">
          {comparison.summary ? (
            <p className="text-xs font-semibold text-fg-muted">{comparison.summary}</p>
          ) : null}
          <div className="space-y-2">
            {comparison.items.map((item) => (
              <div
                key={item.job_id}
                className="rounded-lg border border-line bg-surface p-3 text-xs text-fg"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-sm font-semibold text-fg [overflow-wrap:anywhere]">
                      {item.title}
                    </p>
                    {item.company ? (
                      <p className="text-fg-muted">{item.company}</p>
                    ) : null}
                  </div>
                  <button
                    type="button"
                    onClick={(e) => onOpenDetailById?.(item.job_id, e.currentTarget)}
                    className="inline-flex min-h-11 shrink-0 items-center justify-center rounded-lg border border-accent/40 px-3 text-xs font-semibold text-accent-soft transition-colors hover:border-accent hover:text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft"
                  >
                    Ver vaga
                  </button>
                </div>
                <dl className="mt-2 grid grid-cols-1 gap-1 text-fg-muted sm:grid-cols-2">
                  <div>
                    <dt className="inline font-semibold text-fg">Cidade: </dt>
                    <dd className="inline">{cityLabel(item.city)}</dd>
                  </div>
                  <div>
                    <dt className="inline font-semibold text-fg">Salário: </dt>
                    <dd className="inline">{item.salary}</dd>
                  </div>
                  <div>
                    <dt className="inline font-semibold text-fg">Modalidade: </dt>
                    <dd className="inline">{item.work_mode}</dd>
                  </div>
                  <div>
                    <dt className="inline font-semibold text-fg">Regime: </dt>
                    <dd className="inline">{item.contract_type}</dd>
                  </div>
                  <div>
                    <dt className="inline font-semibold text-fg">Horário: </dt>
                    <dd className="inline">{item.schedule}</dd>
                  </div>
                  <div>
                    <dt className="inline font-semibold text-fg">Benefícios: </dt>
                    <dd className="inline">
                      {item.benefits.length > 0 ? item.benefits.join(", ") : "Não informado"}
                    </dd>
                  </div>
                  <div className="sm:col-span-2">
                    <dt className="inline font-semibold text-fg">Requisitos: </dt>
                    <dd className="inline">{item.requirements}</dd>
                  </div>
                </dl>
              </div>
            ))}
          </div>
        </section>
      ) : null}
      {isDegraded ? (
        <div className="rounded-lg border border-line-strong bg-canvas p-4">
          <p className="text-base font-semibold text-fg">Não houve resultados automáticos.</p>
          <p className="mt-1 text-sm text-fg-muted">
            Use a orientação acima e ajuste sua busca para tentar novamente.
          </p>
          <button
            type="button"
            onClick={onManualSearch}
            className="mt-3 inline-flex min-h-11 items-center justify-center rounded-lg border border-line-strong px-4 text-sm font-semibold text-fg transition-colors hover:border-accent hover:text-accent-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft"
          >
            Usar busca manual
          </button>
        </div>
      ) : null}

      {hasBuckets ? (
        <div className="space-y-4">
          {exactItems.length > 0 ? (
            <section aria-label="Correspondências exatas" className="space-y-2">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-fg">
                  Correspondências exatas
                </h3>
                <span className="text-xs text-fg-muted">
                  {exactTotal ?? exactItems.length}
                </span>
              </div>
              <div className="space-y-2">
                {exactItems.map((entry) => (
                  <ChatResultItem
                    key={entry.job.id}
                    job={entry.job}
                    match={entry.match}
                    onOpen={onOpenDetail}
                  />
                ))}
              </div>
            </section>
          ) : null}

          {approximateItems.length > 0 ? (
            <section
              aria-label="Aproximadas / dados não confirmados"
              className="space-y-2"
            >
              <div>
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-fg">
                    Aproximadas / dados não confirmados
                  </h3>
                  <span className="text-xs text-fg-muted">
                    {approximateTotal ?? approximateItems.length}
                  </span>
                </div>
                <p className="mt-0.5 text-xs text-fg-muted">
                  Essas vagas não violam seus critérios obrigatórios, mas têm informações ausentes ou parciais.
                </p>
              </div>
              <div className="space-y-2">
                {approximateItems.map((entry) => (
                  <ChatResultItem
                    key={entry.job.id}
                    job={entry.job}
                    match={entry.match}
                    onOpen={onOpenDetail}
                  />
                ))}
              </div>
            </section>
          ) : null}
        </div>
      ) : items.length > 0 ? (
        <div className="space-y-2">
          {items.map((job) => (
            <ChatResultItem key={job.id} job={job} onOpen={onOpenDetail} />
          ))}
        </div>
      ) : null}

      {resolvedExactTotal === 0 && resolvedApproxTotal === 0 && alternatives.length > 0 ? (
        <section aria-label="Alternativas encontradas" className="space-y-2">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-fg">
              Alternativas encontradas
            </h3>
            <span className="text-xs text-fg-muted">{alternatives.length}</span>
          </div>
          <p className="text-xs text-fg-muted">
            Vagas próximas na mesma região ou área após flexibilizar critérios:
          </p>
          <div className="space-y-2">
            {alternatives.map((entry) => (
              <ChatResultItem
                key={`alt-${entry.job.id}`}
                job={entry.job}
                match={entry.match}
                onOpen={(job, trigger, bucket) =>
                  onOpenDetail(job, trigger, bucket ?? "alternative")
                }
              />
            ))}
          </div>
        </section>
      ) : null}

      <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap">
        {items.length > 0 && hasMore ? (
          <button
            type="button"
            onClick={onLoadMore}
            disabled={isLoadingMore}
            className="inline-flex min-h-11 items-center justify-center rounded-lg border border-line-strong px-4 text-sm font-semibold text-fg transition-colors hover:border-accent hover:text-accent-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isLoadingMore ? "Carregando..." : "Carregar mais vagas"}
          </button>
        ) : null}

        {canApply ? (
          <div className="flex flex-col gap-1">
            <button
              type="button"
              onClick={onApplyToBoard}
              className="inline-flex min-h-11 items-center justify-center rounded-lg bg-accent-strong px-4 text-sm font-semibold text-white transition-colors hover:bg-accent-strong-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft"
            >
              Aplicar no board
            </button>
            {hasPartialSupport ? (
              <p className="text-xs text-fg-muted">
                Alguns critérios podem ser aproximados ou não filtrados.
              </p>
            ) : null}
          </div>
        ) : null}

        {!canApply && !isDegraded && items.length > 0 ? (
          <button
            type="button"
            onClick={onManualSearch}
            className="inline-flex min-h-11 items-center justify-center rounded-lg border border-line-strong px-4 text-sm font-semibold text-fg transition-colors hover:border-accent hover:text-accent-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft"
          >
            Usar busca manual
          </button>
        ) : null}
      </div>
    </div>
  );
}

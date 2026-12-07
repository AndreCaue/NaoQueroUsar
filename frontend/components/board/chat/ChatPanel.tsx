"use client";

import { useEffect, useRef } from "react";
import type { ReactNode } from "react";

import type { ActiveFilterChip } from "@/lib/chatSession";

interface ChatPanelProps {
  open: boolean;
  titleId: string;
  onClose: () => void;
  children: ReactNode;
  composer: ReactNode;
  dismissible?: boolean;
  activeChips?: ActiveFilterChip[];
  onRemoveChip?: (key: string) => void;
  onNewSearch?: () => void;
  showNewSearch?: boolean;
}

export function ChatPanel({
  open,
  titleId,
  onClose,
  children,
  composer,
  dismissible = true,
  activeChips = [],
  onRemoveChip,
  onNewSearch,
  showNewSearch = false,
}: ChatPanelProps) {
  const closeButtonRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open || !dismissible) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        onClose();
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open, dismissible, onClose]);

  useEffect(() => {
    if (!open) return;
    closeButtonRef.current?.focus();
  }, [open]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center sm:items-stretch sm:justify-end">
      <button
        type="button"
        aria-label="Fechar chat"
        onClick={dismissible ? onClose : undefined}
        tabIndex={dismissible ? 0 : -1}
        aria-hidden={dismissible ? undefined : true}
        className="absolute inset-0 bg-[rgba(5,2,12,0.72)]"
      />
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="relative z-10 flex h-[85dvh] w-full max-w-none flex-col overflow-hidden rounded-t-[16px] border border-line bg-surface text-fg sm:m-4 sm:h-[calc(100dvh-2rem)] sm:max-w-[420px] sm:rounded-[16px]"
      >
        <header className="flex shrink-0 items-center justify-between gap-2 border-b border-line px-4 py-3">
          <h2 id={titleId} className="text-[20px] font-semibold leading-[1.2] text-fg">
            Buscar vagas no chat
          </h2>
          <div className="flex items-center gap-1">
            {showNewSearch && onNewSearch ? (
              <button
                type="button"
                onClick={onNewSearch}
                className="inline-flex h-11 min-h-11 items-center justify-center rounded-lg border border-line-strong px-3 text-xs font-semibold text-fg transition-colors hover:border-accent hover:text-accent-soft focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft"
              >
                Nova pesquisa
              </button>
            ) : null}
            <button
              id="chat-panel-close"
              type="button"
              ref={closeButtonRef}
              onClick={dismissible ? onClose : undefined}
              aria-disabled={!dismissible || undefined}
              className="inline-flex h-11 min-h-11 items-center justify-center rounded-lg px-3 text-sm font-semibold text-fg-muted transition-colors hover:text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft"
            >
              Fechar chat
            </button>
          </div>
        </header>
        {activeChips.length > 0 ? (
          <div
            aria-label="Filtros ativos"
            className="flex shrink-0 flex-wrap gap-1.5 border-b border-line bg-canvas px-4 py-2"
          >
            {activeChips.map((chip) => (
              <button
                key={chip.key}
                type="button"
                onClick={() => onRemoveChip?.(chip.key)}
                aria-label={`Remover filtro ${chip.label}`}
                className="inline-flex min-h-9 items-center gap-1.5 rounded-full border border-accent/40 bg-surface px-2.5 py-1 text-xs font-medium text-accent-soft transition-colors hover:border-accent hover:text-fg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-soft"
              >
                <span>{chip.label}</span>
                <span aria-hidden="true" className="text-sm leading-none">
                  ×
                </span>
              </button>
            ))}
          </div>
        ) : null}
        <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain p-3 sm:p-4">
          {children}
        </div>
        {composer}
      </section>
    </div>
  );
}

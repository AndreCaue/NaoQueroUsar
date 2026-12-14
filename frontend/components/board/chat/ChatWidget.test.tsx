// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const mockTrackEvent = vi.hoisted(() => vi.fn());
const mockGetChatSearchStatus = vi.hoisted(() => vi.fn());
const mockChatSearch = vi.hoisted(() => vi.fn());

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    replace: vi.fn(),
    push: vi.fn(),
  }),
}));

vi.mock("@/lib/analytics", () => ({
  trackEvent: mockTrackEvent,
}));

vi.mock("@/lib/api", () => {
  class MockApiError extends Error {
    status: number;
    constructor(message: string, status = 0) {
      super(message);
      this.status = status;
    }
  }
  return {
    ApiError: MockApiError,
    getChatSearchStatus: mockGetChatSearchStatus,
    chatSearch: mockChatSearch,
  };
});

vi.mock("@/components/board/JobDetailDialog", () => ({
  JobDetailDialog: ({
    job,
    onClose,
  }: {
    job: { title: string } | null;
    onClose: () => void;
  }) =>
    job ? (
      <div data-testid="job-detail-dialog">
        <span>{job.title}</span>
        <button type="button" onClick={onClose}>
          Fechar detalhe
        </button>
      </div>
    ) : null,
}));

import { ApiError, type ChatSearchResponse, type JobPublic } from "@/lib/api";
import { CONSENT_STORAGE_KEY } from "@/lib/analytics/types";
import { ChatWidget } from "./ChatWidget";

const SAMPLE_JOB: JobPublic = {
  id: "job-1",
  title: "Motorista Categoria D",
  company: "Transportadora Modelo",
  city: "americana",
  salary: "R$ 3.200",
  activities: "Entregas regionais",
  requirements: "CNH D",
  benefits: "VT e VR",
  status: "published",
  created_at: "2026-12-10T10:00:00Z",
  expires_at: "2026-12-24T10:00:00Z",
};

function makeSuccessResponse(items: JobPublic[] = [SAMPLE_JOB]): ChatSearchResponse {
  return {
    interpretation: {
      understood: { summary_ptbr: "Interpretação interna: motorista em Americana" },
      applied_params: { q: "motorista", city: "americana", sort: null },
      field_statuses: [],
      limitations: [],
      meta: {},
    },
    results: {
      items,
      exact_items: items.map((job) => ({
        job,
        bucket: "exact",
        match: {
          bucket: "exact",
          confirmed: ["city"],
          unknown: [],
          conflicting_preferences: [],
          reasons_ptbr: ["Cidade compatível"],
        },
      })),
      approximate_items: [],
      exact_total: items.length,
      approximate_total: 0,
      page: 1,
      limit: 20,
      total: items.length,
      active_criteria: { q: "motorista", cities: ["americana"] },
    },
  };
}

describe("ChatWidget (DOM non-regression & analytics privacy)", () => {
  beforeEach(() => {
    window.localStorage.clear();
    window.sessionStorage.clear();
    Element.prototype.scrollIntoView = vi.fn();
    mockTrackEvent.mockReset();
    mockGetChatSearchStatus.mockReset();
    mockChatSearch.mockReset();
    mockGetChatSearchStatus.mockResolvedValue({ enabled: true });
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("fires chatbot_open, chatbot_message_sent, chatbot_results_returned, and chatbot_job_click without leaking message text, AI responses, or PII", async () => {
    mockChatSearch.mockResolvedValueOnce(makeSuccessResponse());

    render(<ChatWidget />);

    fireEvent.click(screen.getByRole("button", { name: "Abrir busca por chat" }));

    const piiQuery = "vaga motorista meu email joao@teste.com 11999998888";
    const textarea = await screen.findByLabelText("Mensagem");
    fireEvent.change(textarea, { target: { value: piiQuery } });
    fireEvent.click(screen.getByRole("button", { name: "Enviar mensagem" }));

    const jobCardButton = await screen.findByRole("button", {
      name: /Motorista Categoria D/i,
    });
    fireEvent.click(jobCardButton);

    expect(await screen.findByTestId("job-detail-dialog")).toHaveTextContent(
      "Motorista Categoria D"
    );

    const eventNames = mockTrackEvent.mock.calls.map((call) => call[0]);
    expect(eventNames).toEqual([
      "chatbot_open",
      "chatbot_message_sent",
      "chatbot_results_returned",
      "chatbot_job_click",
    ]);

    const serializedPayloads = JSON.stringify(mockTrackEvent.mock.calls);
    expect(serializedPayloads).not.toContain(piiQuery);
    expect(serializedPayloads).not.toContain("joao@teste.com");
    expect(serializedPayloads).not.toContain("11999998888");
    expect(serializedPayloads).not.toContain("Interpretação interna");
  });

  it("fires chatbot_no_results when total is 0 and chatbot_error when chatSearch fails", async () => {
    mockChatSearch
      .mockResolvedValueOnce(makeSuccessResponse([]))
      .mockRejectedValueOnce(new ApiError("Serviço temporariamente indisponível", 503));

    render(<ChatWidget />);

    fireEvent.click(screen.getByRole("button", { name: "Abrir busca por chat" }));

    const textarea = await screen.findByLabelText("Mensagem");
    fireEvent.change(textarea, { target: { value: "vaga astronauta" } });
    fireEvent.click(screen.getByRole("button", { name: "Enviar mensagem" }));

    await waitFor(() => {
      expect(mockTrackEvent).toHaveBeenCalledWith(
        "chatbot_no_results",
        expect.objectContaining({
          has_relaxations: false,
          has_alternatives: false,
        })
      );
    });

    fireEvent.change(screen.getByLabelText("Mensagem"), {
      target: { value: "vaga operador" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Enviar mensagem" }));

    const errorMessages = await screen.findAllByText(
      "Serviço temporariamente indisponível"
    );
    expect(errorMessages.length).toBeGreaterThanOrEqual(1);

    expect(mockTrackEvent).toHaveBeenCalledWith(
      "chatbot_error",
      expect.objectContaining({
        error_code: "503",
        stage: "request",
      })
    );
  });

  it("continues working normally when analytics consent is denied or absent", async () => {
    window.localStorage.setItem(
      CONSENT_STORAGE_KEY,
      JSON.stringify({ analytics: "denied", updatedAt: "2026-12-14T00:00:00Z" })
    );
    mockChatSearch.mockResolvedValueOnce(makeSuccessResponse());

    render(<ChatWidget />);

    fireEvent.click(screen.getByRole("button", { name: "Abrir busca por chat" }));
    fireEvent.change(await screen.findByLabelText("Mensagem"), {
      target: { value: "motorista" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Enviar mensagem" }));

    const jobCard = await screen.findByRole("button", {
      name: /Motorista Categoria D/i,
    });
    fireEvent.click(jobCard);

    expect(await screen.findByTestId("job-detail-dialog")).toHaveTextContent(
      "Motorista Categoria D"
    );
  });
});

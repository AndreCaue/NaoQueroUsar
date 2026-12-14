// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const mockTrackEvent = vi.hoisted(() => vi.fn());
const mockTrackPageView = vi.hoisted(() => vi.fn());
const mockCreateExtractionJob = vi.hoisted(() => vi.fn());
const mockGetExtractionJob = vi.hoisted(() => vi.fn());
const mockCancelExtractionJob = vi.hoisted(() => vi.fn());
const mockRetryExtractionBatch = vi.hoisted(() => vi.fn());

vi.mock("@/components/admin/AdminGuard", () => ({
  useAdminGuard: () => "admin-test-token",
}));

vi.mock("@/lib/analytics", () => ({
  trackEvent: mockTrackEvent,
  trackPageView: mockTrackPageView,
}));

vi.mock("@/lib/api", () => {
  class MockApiError extends Error {
    status: number;
    constructor(status: number, message: string) {
      super(message);
      this.status = status;
    }
  }
  return {
    ApiError: MockApiError,
    createExtractionJob: mockCreateExtractionJob,
    getExtractionJob: mockGetExtractionJob,
    cancelExtractionJob: mockCancelExtractionJob,
    retryExtractionBatch: mockRetryExtractionBatch,
  };
});

import ExtractForm from "@/app/admin/paste/ExtractForm";

describe("ExtractForm (admin chatbot non-regression & analytics isolation)", () => {
  beforeEach(() => {
    window.dataLayer = [];
    mockTrackEvent.mockReset();
    mockTrackPageView.mockReset();
    mockCreateExtractionJob.mockReset();
    mockGetExtractionJob.mockReset();
    mockCancelExtractionJob.mockReset();
    mockRetryExtractionBatch.mockReset();
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("submits raw job text, renders extraction summary, and never triggers public analytics or dataLayer", async () => {
    mockCreateExtractionJob.mockResolvedValueOnce({
      id: "ext-1",
      status: "completed",
      total_batches: 1,
      completed_batches: 1,
      saved_pending: 1,
      saved_needs_review: 0,
      duplicate_flagged_count: 0,
      discarded_count: 0,
      cap_reached: false,
      max_jobs: 50,
      warning_message: null,
      error_message: null,
      discarded_items: [],
      batches: [
        {
          id: "batch-1",
          batch_index: 0,
          status: "ok",
          extracted_count: 1,
          discarded_count: 0,
          saved_pending: 1,
          saved_needs_review: 0,
          cap_reached: false,
          warning_message: null,
          error_message: null,
          discarded_items: [],
        },
      ],
    });

    render(<ExtractForm />);

    const textarea = screen.getByLabelText("Texto bruto");
    fireEvent.change(textarea, {
      target: {
        value:
          "Vaga Auxiliar de Produção em Americana. Enviar currículo para rh@empresa.com.br",
      },
    });

    fireEvent.click(screen.getByRole("button", { name: "Extrair vagas" }));

    await waitFor(() => {
      expect(mockCreateExtractionJob).toHaveBeenCalledWith(
        "admin-test-token",
        "Vaga Auxiliar de Produção em Americana. Enviar currículo para rh@empresa.com.br"
      );
    });

    expect(await screen.findByText("Resumo da extração")).toBeInTheDocument();
    expect(screen.getByText("Status: Concluído")).toBeInTheDocument();
    expect(screen.getByText("Salvas (pendentes): 1")).toBeInTheDocument();

    expect(mockTrackEvent).not.toHaveBeenCalled();
    expect(mockTrackPageView).not.toHaveBeenCalled();
    expect(window.dataLayer).toEqual([]);
  });
});

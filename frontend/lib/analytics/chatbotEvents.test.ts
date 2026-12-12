import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { trackEvent } from "./service";
import { CONSENT_STORAGE_KEY } from "./types";

function collectSourceFiles(dir: string): string[] {
  const results: string[] = [];
  try {
    for (const entry of readdirSync(dir)) {
      const fullPath = path.join(dir, entry);
      const stat = statSync(fullPath);
      if (stat.isDirectory()) {
        if (entry === "node_modules" || entry === ".next") continue;
        results.push(...collectSourceFiles(fullPath));
      } else if (
        (entry.endsWith(".ts") || entry.endsWith(".tsx")) &&
        !entry.endsWith(".test.ts") &&
        !entry.endsWith(".test.tsx")
      ) {
        results.push(fullPath);
      }
    }
  } catch {
    // Directory might not exist or be accessible
  }
  return results;
}

describe("Chatbot Analytics Events & Administrative Isolation", () => {
  let storage: Record<string, string>;

  beforeEach(() => {
    vi.restoreAllMocks();

    storage = {
      [CONSENT_STORAGE_KEY]: JSON.stringify({
        analytics: "granted",
        updatedAt: "2026-12-08T12:00:00Z",
      }),
    };

    vi.stubGlobal("window", {
      dataLayer: [],
      localStorage: {
        getItem: (key: string) => storage[key] ?? null,
        setItem: (key: string, value: string) => {
          storage[key] = value;
        },
        removeItem: (key: string) => {
          delete storage[key];
        },
      },
      location: {
        hostname: "empreganoix.com.br",
        pathname: "/vagas",
        href: "https://empreganoix.com.br/vagas",
      },
    });
    vi.stubGlobal("navigator", {
      webdriver: false,
    });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("dispatches chatbot_open with trigger_location", () => {
    trackEvent("chatbot_open", {
      trigger_location: "floating_launcher",
    });

    expect(window.dataLayer?.length).toBe(1);
    expect(window.dataLayer?.[0]).toEqual({
      event: "chatbot_open",
      trigger_location: "floating_launcher",
    });
  });

  it("dispatches chatbot_message_sent with metadata and no message text or PII", () => {
    trackEvent("chatbot_message_sent", {
      message_length: 25,
      turn_number: 1,
      has_active_filters: false,
      action_type: "new_message",
    });

    expect(window.dataLayer?.length).toBe(1);
    const payload = window.dataLayer?.[0] as Record<string, unknown>;
    expect(payload).toEqual({
      event: "chatbot_message_sent",
      message_length: 25,
      turn_number: 1,
      has_active_filters: false,
      action_type: "new_message",
    });
    expect("message" in payload).toBe(false);
    expect("text" in payload).toBe(false);
    expect("prompt" in payload).toBe(false);
  });

  it("dispatches chatbot_results_returned with counts and response_time_ms integer", () => {
    trackEvent("chatbot_results_returned", {
      results_count: 5,
      exact_count: 3,
      approximate_count: 2,
      response_time_ms: 240,
    });

    expect(window.dataLayer?.length).toBe(1);
    expect(window.dataLayer?.[0]).toEqual({
      event: "chatbot_results_returned",
      results_count: 5,
      exact_count: 3,
      approximate_count: 2,
      response_time_ms: 240,
    });
  });

  it("dispatches chatbot_no_results when total is 0 with relaxation/alternative flags", () => {
    trackEvent("chatbot_no_results", {
      has_relaxations: true,
      has_alternatives: false,
    });

    expect(window.dataLayer?.length).toBe(1);
    expect(window.dataLayer?.[0]).toEqual({
      event: "chatbot_no_results",
      has_relaxations: true,
      has_alternatives: false,
    });
  });

  it("dispatches chatbot_error with standardized technical error_code, stage and response_time_ms", () => {
    trackEvent("chatbot_error", {
      error_code: "500",
      stage: "request",
      response_time_ms: 120,
    });

    expect(window.dataLayer?.length).toBe(1);
    const payload = window.dataLayer?.[0] as Record<string, unknown>;
    expect(payload).toEqual({
      event: "chatbot_error",
      error_code: "500",
      stage: "request",
      response_time_ms: 120,
    });
    expect("message" in payload).toBe(false);
  });

  it("dispatches chatbot_job_click with job_id, job_title, city and match_bucket", () => {
    trackEvent("chatbot_job_click", {
      job_id: "job-101",
      job_title: "Desenvolvedor React",
      city: "São Paulo - SP",
      match_bucket: "exact",
    });

    expect(window.dataLayer?.length).toBe(1);
    expect(window.dataLayer?.[0]).toEqual({
      event: "chatbot_job_click",
      job_id: "job-101",
      job_title: "Desenvolvedor React",
      city: "São Paulo - SP",
      match_bucket: "exact",
    });
  });

  it("dispatches chatbot_apply_to_board with applied_filters_count", () => {
    trackEvent("chatbot_apply_to_board", {
      applied_filters_count: 2,
    });

    expect(window.dataLayer?.length).toBe(1);
    expect(window.dataLayer?.[0]).toEqual({
      event: "chatbot_apply_to_board",
      applied_filters_count: 2,
    });
  });

  it("CHAT-01: ChatWidget.tsx uses trackEvent, performance.now() and passes sourceType='chatbot' to JobDetailDialog", () => {
    const chatWidgetPath = path.resolve(
      process.cwd(),
      "components/board/chat/ChatWidget.tsx",
    );
    const content = readFileSync(chatWidgetPath, "utf8");

    expect(content).toContain('import { trackEvent } from "@/lib/analytics"');
    expect(content).toContain("performance.now()");
    expect(content).toContain('sourceType="chatbot"');
    expect(content).toContain('trackEvent("chatbot_open"');
    expect(content).toContain('trackEvent("chatbot_message_sent"');
    expect(content).toContain('trackEvent("chatbot_results_returned"');
    expect(content).toContain('trackEvent("chatbot_no_results"');
    expect(content).toContain('trackEvent("chatbot_error"');
    expect(content).toContain('trackEvent("chatbot_job_click"');
    expect(content).toContain('trackEvent("chatbot_apply_to_board"');
  });

  it("CHAT-01: Administrative routes and components do not import or trigger public chatbot tracking", () => {
    const adminAppDir = path.resolve(process.cwd(), "app/admin");
    const adminCompDir = path.resolve(process.cwd(), "components/admin");

    const adminFiles = [
      ...collectSourceFiles(adminAppDir),
      ...collectSourceFiles(adminCompDir),
    ];

    const violations: string[] = [];
    for (const file of adminFiles) {
      const content = readFileSync(file, "utf8");
      if (/trackEvent\(\s*["']chatbot_/i.test(content)) {
        violations.push(path.relative(process.cwd(), file));
      }
    }

    expect(violations).toEqual([]);
  });

  it("CHAT-01: Admin traffic blocks chatbot_open event dispatch", () => {
    window.location.pathname = "/admin/paste";

    trackEvent("chatbot_open", {
      trigger_location: "floating_launcher",
    });

    expect(window.dataLayer?.length).toBe(0);
  });
});
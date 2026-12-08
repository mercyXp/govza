import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import AdminLoginPage from "@/app/admin/login/page";
import AdminOverviewPage from "@/app/admin/page";
import AdminServicesPage from "@/app/admin/services/page";
import KnowledgeBasePage from "@/app/admin/knowledge/page";
import CallHistoryPage from "@/app/admin/calls/page";
import SupportCasesPage from "@/app/admin/cases/page";
import ServicesPage from "@/app/services/page";
import { AuthProvider } from "@/lib/auth";

function renderWithAuth(ui: React.ReactElement) {
  return render(<AuthProvider>{ui}</AuthProvider>);
}

describe("GovZa Voice Frontend", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("renders public services directory and handles empty state", async () => {
    vi.spyOn(global, "fetch").mockResolvedValueOnce({
      ok: true,
      json: async () => [],
    } as Response);

    renderWithAuth(<ServicesPage />);
    await waitFor(() => {
      expect(screen.getByText(/No matching services found/i)).toBeInTheDocument();
    });
  });

  it("validates login form and authenticates admin", async () => {
    const fetchMock = vi.spyOn(global, "fetch").mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        access_token: "tok-123",
        refresh_token: "ref-123",
        user: {
          id: "u1",
          email: "admin@govza.example",
          full_name: "Admin",
          role: "super_admin",
          is_active: true,
          last_login_at: null,
        },
      }),
    } as Response);

    renderWithAuth(<AdminLoginPage />);

    // Submit empty -> validation errors
    fireEvent.click(screen.getByRole("button", { name: /Sign in/i }));
    await waitFor(() => {
      expect(screen.getByText(/Enter a valid email address/i)).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText(/Email address/i), {
      target: { value: "admin@govza.example" },
    });
    fireEvent.change(screen.getByLabelText(/Password/i), {
      target: { value: "AdminPass!123" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Sign in/i }));

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalled();
    });
  });

  it("renders admin overview KPIs with honest zero states when authenticated", async () => {
    localStorage.setItem("govza_access_token", "tok");
    localStorage.setItem(
      "govza_user",
      JSON.stringify({ id: "u1", email: "a@b.com", full_name: "Admin", role: "super_admin", is_active: true })
    );

    vi.spyOn(global, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/auth/me")) {
        return {
          ok: true,
          json: async () => ({
            id: "u1",
            email: "a@b.com",
            full_name: "Admin",
            role: "super_admin",
            is_active: true,
          }),
        } as Response;
      }
      return {
        ok: true,
        json: async () => ({
          kpis: {
            total_calls: 0,
            successful_conversations: 0,
            calls_today: 0,
            avg_call_duration_seconds: 0,
            services_requested: 0,
            sms_messages_sent: 0,
            unresolved_cases: 0,
            agent_success_rate_pct: 0,
          },
          charts: {
            calls_over_time: [{ date: "2026-12-08", calls: 0 }],
            most_requested_services: [],
          },
          recent_conversations: [],
          recent_cases: [],
          integrations: {
            twilio_voice_configured: false,
            twilio_sms_configured: false,
            ai_configured: false,
            database_connected: true,
          },
        }),
      } as Response;
    });

    renderWithAuth(<AdminOverviewPage />);
    await waitFor(() => {
      expect(screen.getByText(/Operations Overview/i)).toBeInTheDocument();
      expect(screen.getByText(/No completed service conversations recorded yet/i)).toBeInTheDocument();
    });
  });

  it("renders services, knowledge base, call history, and support cases admin pages", async () => {
    localStorage.setItem("govza_access_token", "tok");
    localStorage.setItem(
      "govza_user",
      JSON.stringify({ id: "u1", email: "a@b.com", full_name: "Admin", role: "admin", is_active: true })
    );

    vi.spyOn(global, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/auth/me")) {
        return {
          ok: true,
          json: async () => ({ id: "u1", email: "a@b.com", full_name: "Admin", role: "admin", is_active: true }),
        } as Response;
      }
      if (url.includes("/api/v1/admin/institutions")) {
        return { ok: true, json: async () => [{ id: "i1", code: "PACRA", name: "PACRA" }] } as Response;
      }
      if (url.includes("/api/v1/admin/services")) {
        return {
          ok: true,
          json: async () => [
            {
              id: "s1",
              institution_id: "i1",
              institution_code: "PACRA",
              slug: "company-incorporation",
              name: "Company Incorporation",
              category: "Business",
              description: "PACRA registration",
              verification_status: "verified",
              is_published: true,
              fees: [],
            },
          ],
        } as Response;
      }
      if (url.includes("/api/v1/admin/knowledge/documents")) {
        return {
          ok: true,
          json: async () => [
            {
              id: "k1",
              title: "PACRA Guide",
              category: "Business",
              raw_content: "Form 1 and Form 3",
              source_url: "https://www.pacra.org.zm",
              verification_status: "verified",
              is_published: true,
              chunk_count: 1,
              last_verified_at: null,
            },
          ],
        } as Response;
      }
      if (url.includes("/api/v1/admin/cases")) {
        return {
          ok: true,
          json: async () => [
            {
              id: "c1",
              case_number: "GVZ-20261208-12345",
              issue_category: "general",
              summary: "Need follow up",
              priority: "medium",
              status: "open",
              caller_contact_masked: "+260***1234",
              created_at: new Date().toISOString(),
              notes: [],
            },
          ],
        } as Response;
      }
      return { ok: true, json: async () => [] } as Response;
    });

    const { unmount } = renderWithAuth(<AdminServicesPage />);
    await waitFor(() => expect(screen.getByText(/Company Incorporation/i)).toBeInTheDocument());
    unmount();

    const kb = renderWithAuth(<KnowledgeBasePage />);
    await waitFor(() => expect(screen.getByText(/PACRA Guide/i)).toBeInTheDocument());
    kb.unmount();

    const ch = renderWithAuth(<CallHistoryPage />);
    await waitFor(() => expect(screen.getByText(/No call history found/i)).toBeInTheDocument());
    ch.unmount();

    renderWithAuth(<SupportCasesPage />);
    await waitFor(() => expect(screen.getByText(/GVZ-20261208-12345/i)).toBeInTheDocument());
  });
});

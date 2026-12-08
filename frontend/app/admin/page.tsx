"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  MessageSquare,
  PhoneCall,
  TrendingUp,
} from "lucide-react";
import { AdminShell } from "@/components/AdminShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";
import type { OverviewResponse } from "@/types";

export default function AdminOverviewPage() {
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<OverviewResponse>("/api/v1/admin/overview", { auth: true })
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load overview"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <AdminShell
      title="Operations Overview"
      subtitle="Live database metrics across calls, journeys, SMS checklists, and escalations"
    >
      {error && (
        <div className="mb-6 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
          {error}
        </div>
      )}

      {loading || !data ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 animate-pulse rounded-2xl bg-white" />
          ))}
        </div>
      ) : (
        <div className="space-y-6">
          {/* KPI Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { label: "Total Calls", value: data.kpis.total_calls, icon: PhoneCall },
              {
                label: "Successful Conversations",
                value: data.kpis.successful_conversations,
                icon: CheckCircle2,
              },
              { label: "Calls Today", value: data.kpis.calls_today, icon: TrendingUp },
              {
                label: "Avg Duration (sec)",
                value: data.kpis.avg_call_duration_seconds,
                icon: Clock,
              },
              {
                label: "Journeys Saved",
                value: data.kpis.services_requested,
                icon: CheckCircle2,
              },
              {
                label: "SMS Messages Sent",
                value: data.kpis.sms_messages_sent,
                icon: MessageSquare,
              },
              {
                label: "Unresolved Cases",
                value: data.kpis.unresolved_cases,
                icon: AlertCircle,
              },
              {
                label: "Agent Success Rate",
                value: `${data.kpis.agent_success_rate_pct}%`,
                icon: TrendingUp,
              },
            ].map((kpi) => (
              <div
                key={kpi.label}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                    {kpi.label}
                  </span>
                  <kpi.icon className="h-4 w-4 text-emerald-600" />
                </div>
                <div className="mt-2 text-2xl font-bold text-slate-900">{kpi.value}</div>
              </div>
            ))}
          </div>

          {/* Integration Status Bar */}
          <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-slate-200 bg-white px-5 py-3.5 text-xs">
            <span className="font-semibold text-slate-700">System Integrations:</span>
            <span className="flex items-center gap-1.5">
              Database:{" "}
              <StatusBadge status={data.integrations.database_connected ? "verified" : "failed"} />
            </span>
            <span className="flex items-center gap-1.5">
              Twilio Voice:{" "}
              <StatusBadge
                status={data.integrations.twilio_voice_configured ? "verified" : "unconfigured"}
              />
            </span>
            <span className="flex items-center gap-1.5">
              Twilio SMS:{" "}
              <StatusBadge
                status={data.integrations.twilio_sms_configured ? "verified" : "unconfigured"}
              />
            </span>
            <span className="flex items-center gap-1.5">
              AI Provider:{" "}
              <StatusBadge
                status={data.integrations.ai_configured ? "verified" : "unconfigured"}
              />
            </span>
          </div>

          {/* Charts */}
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-base font-bold text-slate-900">Calls Over Last 7 Days</h2>
              <div className="mt-4 h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={data.charts.calls_over_time}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Area
                      type="monotone"
                      dataKey="calls"
                      stroke="#10b981"
                      fill="#10b98133"
                      strokeWidth={2}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-base font-bold text-slate-900">Most Requested Services</h2>
              <div className="mt-4 h-64">
                {data.charts.most_requested_services.length === 0 ? (
                  <div className="flex h-full items-center justify-center rounded-xl border border-dashed border-slate-200 text-sm text-slate-500">
                    No completed service conversations recorded yet.
                  </div>
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.charts.most_requested_services}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="service" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="requests" fill="#0b1324" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>
          </div>

          {/* Recent Lists */}
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold text-slate-900">Recent Conversations</h2>
                <Link href="/admin/calls" className="text-xs font-semibold text-emerald-700">
                  View all
                </Link>
              </div>
              {data.recent_conversations.length === 0 ? (
                <p className="mt-4 text-sm text-slate-500">
                  No calls recorded yet. Use Live Calls simulator or dial your Twilio number.
                </p>
              ) : (
                <ul className="mt-4 divide-y divide-slate-100">
                  {data.recent_conversations.map((c) => (
                    <li key={c.id} className="flex items-center justify-between py-3 text-sm">
                      <div>
                        <Link
                          href={`/admin/calls/${c.id}`}
                          className="font-semibold text-slate-900 hover:text-emerald-700"
                        >
                          {c.from_number_masked}
                        </Link>
                        <div className="text-xs text-slate-500">
                          {c.intent || "General"} {c.is_simulated ? "• Simulated" : "• Twilio"}
                        </div>
                      </div>
                      <StatusBadge status={c.status} />
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold text-slate-900">Recent Support Cases</h2>
                <Link href="/admin/cases" className="text-xs font-semibold text-emerald-700">
                  Manage cases
                </Link>
              </div>
              {data.recent_cases.length === 0 ? (
                <p className="mt-4 text-sm text-slate-500">No support cases created yet.</p>
              ) : (
                <ul className="mt-4 divide-y divide-slate-100">
                  {data.recent_cases.map((sc) => (
                    <li key={sc.id} className="flex items-center justify-between py-3 text-sm">
                      <div>
                        <span className="font-mono font-semibold text-slate-900">
                          {sc.case_number}
                        </span>
                        <div className="text-xs text-slate-500">{sc.issue_category}</div>
                      </div>
                      <StatusBadge status={sc.status} />
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      )}
    </AdminShell>
  );
}

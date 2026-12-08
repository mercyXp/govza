"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Search } from "lucide-react";
import { AdminShell } from "@/components/AdminShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";

interface CallRow {
  id: string;
  conversation_id: string;
  twilio_call_sid: string | null;
  from_number_masked: string;
  status: string;
  is_simulated: boolean;
  duration_seconds: number | null;
  started_at: string;
  detected_intent: string | null;
  outcome_status: string | null;
  summary_text: string | null;
  identified_service_name: string | null;
}

export default function CallHistoryPage() {
  const [calls, setCalls] = useState<CallRow[]>([]);
  const [q, setQ] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    const params = new URLSearchParams();
    if (q.trim()) params.set("q", q.trim());
    if (statusFilter) params.set("status", statusFilter);
    const qs = params.toString() ? `?${params.toString()}` : "";
    apiFetch<CallRow[]>(`/api/v1/admin/calls${qs}`, { auth: true })
      .then(setCalls)
      .finally(() => setLoading(false));
  }, [q, statusFilter]);

  return (
    <AdminShell
      title="Call History"
      subtitle="Search past calls, inspect retrieved knowledge sources, tool calls, and SMS outcomes"
    >
      <div className="mb-6 flex flex-wrap gap-3">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search caller, intent, summary..."
            className="w-72 rounded-xl border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All Statuses</option>
          <option value="completed">Completed</option>
          <option value="in_progress">In Progress</option>
          <option value="failed">Failed</option>
        </select>
      </div>

      {loading ? (
        <div className="h-48 animate-pulse rounded-2xl bg-white" />
      ) : calls.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center text-sm text-slate-500">
          No call history found matching your filters.
        </div>
      ) : (
        <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Caller</th>
                <th className="px-4 py-3">Service / Intent</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Duration</th>
                <th className="px-4 py-3">Summary</th>
                <th className="px-4 py-3" />
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {calls.map((c) => (
                <tr key={c.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3">
                    <div className="font-semibold text-slate-900">{c.from_number_masked}</div>
                    <div className="text-xs text-slate-500">
                      {new Date(c.started_at).toLocaleString()} {c.is_simulated ? "• Simulated" : ""}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-slate-700">
                    {c.identified_service_name || c.detected_intent || "—"}
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge status={c.status} />
                  </td>
                  <td className="px-4 py-3 text-slate-600">
                    {c.duration_seconds !== null ? `${c.duration_seconds}s` : "—"}
                  </td>
                  <td className="max-w-xs truncate px-4 py-3 text-xs text-slate-600">
                    {c.summary_text || "Pending summary"}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Link
                      href={`/admin/calls/${c.conversation_id}`}
                      className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 hover:underline"
                    >
                      Details <ArrowRight className="h-3.5 w-3.5" />
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </AdminShell>
  );
}

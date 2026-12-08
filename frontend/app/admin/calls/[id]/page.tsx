"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, BookOpen, CheckCircle2, MessageSquare, Wrench } from "lucide-react";
import { AdminShell } from "@/components/AdminShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";

interface CallDetailData {
  conversation_id: string;
  channel: string;
  status: string;
  detected_intent: string | null;
  outcome_status: string | null;
  retrieved_sources: { title: string; source_url?: string; score: number; verification_status: string }[];
  call: {
    twilio_call_sid: string | null;
    from_number_masked: string;
    status: string;
    is_simulated: boolean;
    duration_seconds: number | null;
    started_at: string;
  } | null;
  summary: {
    summary_text: string;
    identified_service_name: string | null;
    resolution_status: string;
    next_steps: string[];
  } | null;
  messages: {
    id: string;
    role: string;
    content: string;
    was_interrupted: boolean;
    sequence_number: number;
  }[];
  tool_executions: {
    id: string;
    tool_name: string;
    status: string;
    latency_ms: number | null;
    arguments: Record<string, unknown> | null;
    result: Record<string, unknown> | null;
  }[];
  sms_messages: {
    id: string;
    recipient_masked: string;
    status: string;
    body: string;
    error_message: string | null;
  }[];
  journeys: {
    id: string;
    status: string;
    progress_summary: string | null;
    steps: { step_number: number; title: string; is_completed: boolean }[];
  }[];
}

export default function CallDetailPage() {
  const params = useParams<{ id: string }>();
  const [data, setData] = useState<CallDetailData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!params?.id) return;
    apiFetch<CallDetailData>(`/api/v1/admin/calls/${params.id}`, { auth: true })
      .then(setData)
      .finally(() => setLoading(false));
  }, [params?.id]);

  return (
    <AdminShell title="Conversation & Action Trace" subtitle="End-to-end transcript, tools, citations, and outcomes">
      <Link
        href="/admin/calls"
        className="mb-5 inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
      >
        <ArrowLeft className="h-4 w-4" /> Back to call history
      </Link>

      {loading || !data ? (
        <div className="h-64 animate-pulse rounded-2xl bg-white" />
      ) : (
        <div className="space-y-6">
          {/* Header summary */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-lg font-bold text-slate-900">
                  {data.call?.from_number_masked || "Caller"} ({data.channel})
                </h2>
                <p className="text-xs text-slate-500">
                  SID: {data.call?.twilio_call_sid || "N/A"} • Intent: {data.detected_intent || "None"}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <StatusBadge status={data.status} />
                {data.outcome_status && <StatusBadge status={data.outcome_status} />}
              </div>
            </div>
            {data.summary && (
              <p className="mt-4 rounded-xl bg-slate-50 p-4 text-sm text-slate-700">
                {data.summary.summary_text}
              </p>
            )}
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            {/* Transcript */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h3 className="text-base font-bold text-slate-900">Conversation Transcript</h3>
              <div className="mt-4 space-y-3">
                {data.messages.map((m) => (
                  <div
                    key={m.id}
                    className={`rounded-xl p-3 text-sm ${
                      m.role === "user"
                        ? "bg-navy-900 text-white"
                        : "border border-slate-200 bg-slate-50 text-slate-800"
                    }`}
                  >
                    <div className="flex items-center justify-between text-[11px] uppercase opacity-75">
                      <span>{m.role}</span>
                      {m.was_interrupted && (
                        <span className="rounded bg-orange-200 px-1.5 py-0.5 text-orange-900">
                          Interrupted
                        </span>
                      )}
                    </div>
                    <p className="mt-1">{m.content}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Tools, Citations, SMS, Journeys */}
            <div className="space-y-6">
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
                  <Wrench className="h-4 w-4 text-emerald-600" /> Tool Executions
                </h3>
                {data.tool_executions.length === 0 ? (
                  <p className="mt-3 text-sm text-slate-500">No tools invoked.</p>
                ) : (
                  <ul className="mt-3 space-y-2.5">
                    {data.tool_executions.map((t) => (
                      <li key={t.id} className="rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs">
                        <div className="flex items-center justify-between">
                          <span className="font-mono font-bold text-navy-900">{t.tool_name}()</span>
                          <div className="flex items-center gap-2">
                            <span>{t.latency_ms ?? 0}ms</span>
                            <StatusBadge status={t.status} />
                          </div>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
                  <BookOpen className="h-4 w-4 text-emerald-600" /> Retrieved Knowledge Sources
                </h3>
                {data.retrieved_sources.length === 0 ? (
                  <p className="mt-3 text-sm text-slate-500">No citations logged.</p>
                ) : (
                  <ul className="mt-3 space-y-2 text-xs">
                    {data.retrieved_sources.map((src, i) => (
                      <li key={i} className="rounded-lg bg-slate-50 p-2.5">
                        <div className="font-semibold text-slate-900">{src.title}</div>
                        <div className="text-slate-500">{src.source_url || "Internal record"}</div>
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
                  <MessageSquare className="h-4 w-4 text-emerald-600" /> SMS &amp; Saved Journeys
                </h3>
                {data.sms_messages.map((s) => (
                  <div key={s.id} className="mt-3 rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold">{s.recipient_masked}</span>
                      <StatusBadge status={s.status} />
                    </div>
                    <p className="mt-1 whitespace-pre-wrap text-slate-600">{s.body}</p>
                    {s.error_message && <p className="mt-1 text-rose-600">{s.error_message}</p>}
                  </div>
                ))}
                {data.journeys.map((j) => (
                  <div key={j.id} className="mt-3 rounded-xl border border-emerald-200 bg-emerald-50/50 p-3 text-xs">
                    <div className="flex items-center gap-1.5 font-semibold text-emerald-900">
                      <CheckCircle2 className="h-4 w-4" /> Saved Journey: {j.progress_summary}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </AdminShell>
  );
}

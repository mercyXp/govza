"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AdminShell } from "@/components/AdminShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";

interface SmsRow {
  id: string;
  conversation_id: string | null;
  recipient_masked: string;
  body: string;
  consent_granted: boolean;
  twilio_message_sid: string | null;
  status: string;
  error_message: string | null;
  created_at: string;
}

export default function SmsHistoryPage() {
  const [rows, setRows] = useState<SmsRow[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch<SmsRow[]>("/api/v1/admin/sms", { auth: true })
      .then(setRows)
      .finally(() => setLoading(false));
  }, []);

  return (
    <AdminShell
      title="SMS Messages"
      subtitle="Consent-verified checklist SMS logs and Twilio Programmable Messaging delivery statuses"
    >
      {loading ? (
        <div className="h-48 animate-pulse rounded-2xl bg-white" />
      ) : rows.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center text-sm text-slate-500">
          No SMS messages sent yet.
        </div>
      ) : (
        <div className="space-y-4">
          {rows.map((sms) => (
            <div key={sms.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <span className="font-semibold text-slate-900">{sms.recipient_masked}</span>
                  <StatusBadge status={sms.status} />
                  <span className="text-xs text-slate-500">
                    Consent: {sms.consent_granted ? "Granted" : "No"}
                  </span>
                </div>
                <div className="text-xs text-slate-500">
                  {new Date(sms.created_at).toLocaleString()}
                  {sms.conversation_id && (
                    <Link
                      href={`/admin/calls/${sms.conversation_id}`}
                      className="ml-3 font-semibold text-emerald-700 hover:underline"
                    >
                      View Call
                    </Link>
                  )}
                </div>
              </div>
              <pre className="mt-3 whitespace-pre-wrap rounded-xl bg-slate-50 p-3 font-sans text-xs text-slate-700">
                {sms.body}
              </pre>
              {sms.error_message && (
                <p className="mt-2 text-xs text-rose-600">{sms.error_message}</p>
              )}
            </div>
          ))}
        </div>
      )}
    </AdminShell>
  );
}

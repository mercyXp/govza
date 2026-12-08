"use client";

import React, { useEffect, useState } from "react";
import { AdminShell } from "@/components/AdminShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface SystemStatus {
  environment: string;
  database: { dialect: string; pgvector_enabled: boolean };
  twilio: {
    voice_configured: boolean;
    sms_configured: boolean;
    signature_validation: boolean;
    phone_number: string | null;
    websocket_url_configured: boolean;
  };
  ai: { configured: boolean; provider: string; model: string; status: string };
  retention_days: number;
}

interface AuditRow {
  id: string;
  action: string;
  entity_type: string;
  entity_id: string | null;
  created_at: string;
}

export default function SettingsPage() {
  const { user } = useAuth();
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [audits, setAudits] = useState<AuditRow[]>([]);

  useEffect(() => {
    apiFetch<SystemStatus>("/api/v1/admin/settings/system", { auth: true }).then(setStatus);
    if (user?.role === "super_admin") {
      apiFetch<AuditRow[]>("/api/v1/admin/audit-logs", { auth: true })
        .then(setAudits)
        .catch(() => setAudits([]));
    }
  }, [user?.role]);

  return (
    <AdminShell
      title="System Settings & Health"
      subtitle="Integration status, retention policy, and administrative audit logs (secrets never exposed)"
    >
      {status && (
        <div className="grid gap-6 md:grid-cols-2">
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-base font-bold text-slate-900">Twilio Voice &amp; SMS Status</h2>
            <dl className="mt-4 space-y-2.5 text-sm">
              <div className="flex justify-between">
                <dt className="text-slate-600">Voice Line</dt>
                <dd><StatusBadge status={status.twilio.voice_configured ? "verified" : "unconfigured"} /></dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-600">Programmable SMS</dt>
                <dd><StatusBadge status={status.twilio.sms_configured ? "verified" : "unconfigured"} /></dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-600">Webhook Signature Validation</dt>
                <dd>{status.twilio.signature_validation ? "Enabled" : "Disabled (dev)"}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-600">Phone Number</dt>
                <dd className="font-mono text-xs">{status.twilio.phone_number || "Not configured"}</dd>
              </div>
            </dl>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-base font-bold text-slate-900">AI, Database &amp; Privacy</h2>
            <dl className="mt-4 space-y-2.5 text-sm">
              <div className="flex justify-between">
                <dt className="text-slate-600">AI Provider</dt>
                <dd className="flex items-center gap-2">
                  <span>{status.ai.provider} ({status.ai.model})</span>
                  <StatusBadge status={status.ai.status} />
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-600">Database Dialect</dt>
                <dd className="uppercase">{status.database.dialect}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-600">Environment</dt>
                <dd className="capitalize">{status.environment}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-600">Retention Policy</dt>
                <dd>{status.retention_days} days (no default audio storage)</dd>
              </div>
            </dl>
          </div>
        </div>
      )}

      {user?.role === "super_admin" && (
        <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-slate-900">Recent Administrative Audit Logs</h2>
          {audits.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">No audit events recorded yet.</p>
          ) : (
            <ul className="mt-4 divide-y divide-slate-100 text-xs">
              {audits.slice(0, 20).map((a) => (
                <li key={a.id} className="flex items-center justify-between py-2.5">
                  <div>
                    <span className="font-mono font-semibold text-navy-900">{a.action}</span>
                    <span className="ml-2 text-slate-500">{a.entity_type}</span>
                  </div>
                  <span className="text-slate-400">{new Date(a.created_at).toLocaleString()}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </AdminShell>
  );
}

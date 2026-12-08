"use client";

import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { AdminShell } from "@/components/AdminShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";

interface CaseItem {
  id: string;
  case_number: string;
  issue_category: string;
  summary: string;
  priority: string;
  status: string;
  caller_contact_masked: string | null;
  created_at: string;
  notes: { id: string; note_text: string; created_at: string }[];
}

interface CallbackItem {
  id: string;
  phone_masked: string;
  preferred_window: string;
  reason: string;
  status: string;
  created_at: string;
}

export default function SupportCasesPage() {
  const [cases, setCases] = useState<CaseItem[]>([]);
  const [callbacks, setCallbacks] = useState<CallbackItem[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [issueCategory, setIssueCategory] = useState("guidance_escalation");
  const [summary, setSummary] = useState("");
  const [priority, setPriority] = useState("medium");
  const [noteInputs, setNoteInputs] = useState<Record<string, string>>({});

  async function loadAll() {
    const qs = statusFilter ? `?status=${statusFilter}` : "";
    const [c, cb] = await Promise.all([
      apiFetch<CaseItem[]>(`/api/v1/admin/cases${qs}`, { auth: true }),
      apiFetch<CallbackItem[]>("/api/v1/admin/callbacks", { auth: true }),
    ]);
    setCases(c);
    setCallbacks(cb);
  }

  useEffect(() => {
    loadAll();
  }, [statusFilter]);

  async function createCase(e: React.FormEvent) {
    e.preventDefault();
    await apiFetch("/api/v1/admin/cases", {
      method: "POST",
      auth: true,
      body: JSON.stringify({ issue_category: issueCategory, summary, priority }),
    });
    setSummary("");
    setShowCreate(false);
    await loadAll();
  }

  async function updateStatus(id: string, status: string) {
    await apiFetch(`/api/v1/admin/cases/${id}`, {
      method: "PATCH",
      auth: true,
      body: JSON.stringify({ status }),
    });
    await loadAll();
  }

  async function addNote(id: string) {
    const text = (noteInputs[id] || "").trim();
    if (!text) return;
    await apiFetch(`/api/v1/admin/cases/${id}/notes`, {
      method: "POST",
      auth: true,
      body: JSON.stringify({ note_text: text }),
    });
    setNoteInputs((prev) => ({ ...prev, [id]: "" }));
    await loadAll();
  }

  return (
    <AdminShell
      title="Support Cases & Callbacks"
      subtitle="Track unresolved inquiries, staff notes, and pending callback requests"
    >
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All Case Statuses</option>
          <option value="open">Open</option>
          <option value="in_progress">In Progress</option>
          <option value="awaiting_information">Awaiting Information</option>
          <option value="resolved">Resolved</option>
          <option value="closed">Closed</option>
        </select>

        <button
          type="button"
          onClick={() => setShowCreate((v) => !v)}
          className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-sm font-semibold text-white"
        >
          <Plus className="h-4 w-4" /> New Support Case
        </button>
      </div>

      {showCreate && (
        <form
          onSubmit={createCase}
          className="mb-6 space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          <div className="grid gap-4 sm:grid-cols-2">
            <input
              value={issueCategory}
              onChange={(e) => setIssueCategory(e.target.value)}
              placeholder="Issue Category"
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <select
              value={priority}
              onChange={(e) => setPriority(e.target.value)}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="urgent">Urgent</option>
            </select>
          </div>
          <textarea
            required
            rows={3}
            value={summary}
            onChange={(e) => setSummary(e.target.value)}
            placeholder="Case summary..."
            className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
          />
          <button type="submit" className="rounded-xl bg-navy-950 px-4 py-2 text-sm font-semibold text-white">
            Create Case
          </button>
        </form>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-8">
          {cases.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
              No support cases found.
            </div>
          ) : (
            cases.map((c) => (
              <div key={c.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-bold text-navy-900">{c.case_number}</span>
                    <StatusBadge status={c.status} />
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-xs capitalize text-slate-600">
                      {c.priority}
                    </span>
                  </div>
                  <select
                    value={c.status}
                    onChange={(e) => updateStatus(c.id, e.target.value)}
                    className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs"
                  >
                    <option value="open">Open</option>
                    <option value="in_progress">In Progress</option>
                    <option value="awaiting_information">Awaiting Info</option>
                    <option value="resolved">Resolved</option>
                    <option value="closed">Closed</option>
                  </select>
                </div>
                <p className="mt-2 text-sm text-slate-700">{c.summary}</p>

                {c.notes.length > 0 && (
                  <div className="mt-3 space-y-1.5 border-t border-slate-100 pt-3">
                    {c.notes.map((n) => (
                      <div key={n.id} className="rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-600">
                        {n.note_text}
                      </div>
                    ))}
                  </div>
                )}

                <div className="mt-3 flex gap-2">
                  <input
                    value={noteInputs[c.id] || ""}
                    onChange={(e) =>
                      setNoteInputs((prev) => ({ ...prev, [c.id]: e.target.value }))
                    }
                    placeholder="Add staff note..."
                    className="flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                  />
                  <button
                    type="button"
                    onClick={() => addNote(c.id)}
                    className="rounded-lg bg-navy-950 px-3 py-1.5 text-xs font-semibold text-white"
                  >
                    Add Note
                  </button>
                </div>
              </div>
            ))
          )}
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-4">
          <h2 className="text-base font-bold text-slate-900">Callback Requests</h2>
          {callbacks.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">No callback requests queued.</p>
          ) : (
            <ul className="mt-4 space-y-3">
              {callbacks.map((cb) => (
                <li key={cb.id} className="rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-900">{cb.phone_masked}</span>
                    <StatusBadge status={cb.status} />
                  </div>
                  <p className="mt-1 text-slate-600">{cb.reason}</p>
                  <p className="mt-1 text-slate-400">Window: {cb.preferred_window}</p>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </AdminShell>
  );
}

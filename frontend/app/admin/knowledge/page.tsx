"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, Plus, Search, Trash2 } from "lucide-react";
import { AdminShell } from "@/components/AdminShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";

interface KnowledgeDoc {
  id: string;
  title: string;
  category: string;
  raw_content: string;
  source_url: string | null;
  verification_status: string;
  is_published: boolean;
  chunk_count: number;
  last_verified_at: string | null;
}

export default function KnowledgeBasePage() {
  const [docs, setDocs] = useState<KnowledgeDoc[]>([]);
  const [filter, setFilter] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [searchHits, setSearchHits] = useState<{ title: string; score: number; content: string }[]>([]);
  const [showAdd, setShowAdd] = useState(false);

  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("guidance");
  const [sourceUrl, setSourceUrl] = useState("https://www.pacra.org.zm");
  const [rawContent, setRawContent] = useState("");

  async function loadDocs() {
    const qs = filter ? `?verification_status=${filter}` : "";
    const rows = await apiFetch<KnowledgeDoc[]>(`/api/v1/admin/knowledge/documents${qs}`, {
      auth: true,
    });
    setDocs(rows);
  }

  useEffect(() => {
    loadDocs();
  }, [filter]);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    await apiFetch("/api/v1/admin/knowledge/documents", {
      method: "POST",
      auth: true,
      body: JSON.stringify({
        title,
        category,
        source_url: sourceUrl,
        raw_content: rawContent,
        verification_status: "pending_review",
        is_published: false,
      }),
    });
    setTitle("");
    setRawContent("");
    setShowAdd(false);
    await loadDocs();
  }

  async function runSearch(e: React.FormEvent) {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    const res = await apiFetch<{ hits: { title: string; score: number; content: string }[] }>(
      "/api/v1/admin/knowledge/search",
      {
        method: "POST",
        auth: true,
        body: JSON.stringify({ query: searchQuery }),
      }
    );
    setSearchHits(res.hits);
  }

  async function patchDoc(id: string, body: Record<string, unknown>) {
    await apiFetch(`/api/v1/admin/knowledge/documents/${id}`, {
      method: "PATCH",
      auth: true,
      body: JSON.stringify(body),
    });
    await loadDocs();
  }

  async function deleteDoc(id: string) {
    await apiFetch(`/api/v1/admin/knowledge/documents/${id}`, {
      method: "DELETE",
      auth: true,
    });
    await loadDocs();
  }

  return (
    <AdminShell
      title="Knowledge Base & Verification"
      subtitle="Manage official PACRA/ZRA source documents, embeddings, and RAG verification status"
    >
      <div className="mb-6 grid gap-6 lg:grid-cols-12">
        <form
          onSubmit={runSearch}
          className="flex gap-2 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm lg:col-span-8"
        >
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Test RAG retrieval (e.g. 'limited company incorporation form 3')..."
              className="w-full rounded-xl border border-slate-300 py-2 pl-9 pr-3 text-sm"
            />
          </div>
          <button
            type="submit"
            className="rounded-xl bg-navy-950 px-4 py-2 text-sm font-semibold text-white"
          >
            Test Search
          </button>
        </form>

        <div className="flex items-center justify-between gap-2 lg:col-span-4">
          <select
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Statuses</option>
            <option value="verified">Verified</option>
            <option value="pending_review">Awaiting Verification</option>
            <option value="outdated">Outdated</option>
          </select>
          <button
            type="button"
            onClick={() => setShowAdd((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-sm font-semibold text-white"
          >
            <Plus className="h-4 w-4" /> Add Document
          </button>
        </div>
      </div>

      {searchHits.length > 0 && (
        <div className="mb-6 rounded-2xl border border-emerald-200 bg-emerald-50/50 p-5">
          <h2 className="text-sm font-bold text-emerald-950">RAG Search Matches</h2>
          <div className="mt-3 space-y-2">
            {searchHits.map((h, i) => (
              <div key={i} className="rounded-xl bg-white p-3 text-xs shadow-sm">
                <div className="flex justify-between font-semibold text-slate-900">
                  <span>{h.title}</span>
                  <span className="text-emerald-700">Score: {h.score}</span>
                </div>
                <p className="mt-1 text-slate-600">{h.content}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {showAdd && (
        <form
          onSubmit={handleCreate}
          className="mb-6 space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          <h2 className="text-base font-bold text-slate-900">Ingest Knowledge Document</h2>
          <div className="grid gap-4 sm:grid-cols-3">
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Document Title"
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              placeholder="Category"
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              value={sourceUrl}
              onChange={(e) => setSourceUrl(e.target.value)}
              placeholder="Official Source URL"
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <textarea
            required
            rows={4}
            value={rawContent}
            onChange={(e) => setRawContent(e.target.value)}
            placeholder="Paste official verified guidance text..."
            className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
          />
          <button type="submit" className="rounded-xl bg-navy-950 px-4 py-2 text-sm font-semibold text-white">
            Ingest &amp; Chunk
          </button>
        </form>
      )}

      <div className="space-y-4">
        {docs.map((doc) => (
          <div
            key={doc.id}
            className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:flex-row sm:items-center"
          >
            <div className="max-w-2xl">
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge status={doc.verification_status} />
                <span className="rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-600">
                  {doc.chunk_count} chunk(s)
                </span>
                <span className="text-xs text-slate-500">
                  {doc.is_published ? "Published" : "Unpublished"}
                </span>
              </div>
              <h3 className="mt-2 font-bold text-slate-900">{doc.title}</h3>
              <p className="mt-1 line-clamp-2 text-xs text-slate-600">{doc.raw_content}</p>
              {doc.source_url && (
                <p className="mt-1 text-xs text-emerald-700">{doc.source_url}</p>
              )}
            </div>

            <div className="flex flex-wrap gap-2">
              {doc.verification_status !== "verified" && (
                <button
                  type="button"
                  onClick={() => patchDoc(doc.id, { verification_status: "verified" })}
                  className="inline-flex items-center gap-1 rounded-lg border border-emerald-300 px-3 py-1.5 text-xs font-semibold text-emerald-700"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" /> Verify
                </button>
              )}
              <button
                type="button"
                onClick={() => patchDoc(doc.id, { is_published: !doc.is_published })}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700"
              >
                {doc.is_published ? "Unpublish" : "Publish"}
              </button>
              <button
                type="button"
                onClick={() => patchDoc(doc.id, { verification_status: "outdated" })}
                className="rounded-lg border border-orange-200 px-3 py-1.5 text-xs font-semibold text-orange-700"
              >
                Mark Outdated
              </button>
              <button
                type="button"
                onClick={() => deleteDoc(doc.id)}
                className="rounded-lg border border-rose-200 p-1.5 text-rose-600"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          </div>
        ))}
      </div>
    </AdminShell>
  );
}

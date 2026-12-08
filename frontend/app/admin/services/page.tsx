"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, Plus, Trash2 } from "lucide-react";
import { AdminShell } from "@/components/AdminShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";
import type { Institution } from "@/types";

interface AdminService {
  id: string;
  institution_id: string;
  institution_code: string;
  slug: string;
  name: string;
  category: string;
  description: string;
  verification_status: string;
  is_published: boolean;
  fees: { id: string; fee_name: string; amount: string | null; currency: string; verification_status: string }[];
}

export default function AdminServicesPage() {
  const [institutions, setInstitutions] = useState<Institution[]>([]);
  const [services, setServices] = useState<AdminService[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Create form state
  const [showForm, setShowForm] = useState(false);
  const [instId, setInstId] = useState("");
  const [name, setName] = useState("");
  const [slug, setSlug] = useState("");
  const [category, setCategory] = useState("Business Registration");
  const [description, setDescription] = useState("");

  async function loadAll() {
    setLoading(true);
    try {
      const [insts, svcs] = await Promise.all([
        apiFetch<Institution[]>("/api/v1/admin/institutions", { auth: true }),
        apiFetch<AdminService[]>("/api/v1/admin/services", { auth: true }),
      ]);
      setInstitutions(insts);
      setServices(svcs);
      if (insts.length > 0 && !instId) setInstId(insts[0].id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load services");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAll();
  }, []);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await apiFetch("/api/v1/admin/services", {
        method: "POST",
        auth: true,
        body: JSON.stringify({
          institution_id: instId,
          slug: slug || name.toLowerCase().replace(/[^a-z0-9]+/g, "-"),
          name,
          category,
          description,
          verification_status: "pending_review",
          is_published: false,
        }),
      });
      setName("");
      setSlug("");
      setDescription("");
      setShowForm(false);
      await loadAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to create service");
    }
  }

  async function togglePublish(svc: AdminService) {
    await apiFetch(`/api/v1/admin/services/${svc.id}`, {
      method: "PATCH",
      auth: true,
      body: JSON.stringify({ is_published: !svc.is_published }),
    });
    await loadAll();
  }

  async function markVerified(svc: AdminService) {
    await apiFetch(`/api/v1/admin/services/${svc.id}`, {
      method: "PATCH",
      auth: true,
      body: JSON.stringify({ verification_status: "verified" }),
    });
    await loadAll();
  }

  async function deleteService(id: string) {
    await apiFetch(`/api/v1/admin/services/${id}`, { method: "DELETE", auth: true });
    await loadAll();
  }

  return (
    <AdminShell
      title="Government Services Management"
      subtitle="Create, verify, and publish PACRA, ZRA, and future Zambian government services"
    >
      <div className="mb-6 flex items-center justify-between">
        <div className="text-sm text-slate-600">
          {institutions.length} institution(s) • {services.length} service record(s)
        </div>
        <button
          type="button"
          onClick={() => setShowForm((v) => !v)}
          className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
        >
          <Plus className="h-4 w-4" /> Add Service
        </button>
      </div>

      {error && (
        <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {showForm && (
        <form
          onSubmit={handleCreate}
          className="mb-6 space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          <h2 className="text-base font-bold text-slate-900">New Government Service</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-600">Institution</label>
              <select
                value={instId}
                onChange={(e) => setInstId(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              >
                {institutions.map((i) => (
                  <option key={i.id} value={i.id}>
                    {i.code} — {i.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Category</label>
              <input
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Service Name</label>
              <input
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">URL Slug</label>
              <input
                value={slug}
                onChange={(e) => setSlug(e.target.value)}
                placeholder="auto-generated-if-blank"
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600">Description</label>
            <textarea
              required
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <button
            type="submit"
            className="rounded-xl bg-navy-950 px-4 py-2 text-sm font-semibold text-white"
          >
            Create Service
          </button>
        </form>
      )}

      {loading ? (
        <div className="h-48 animate-pulse rounded-2xl bg-white" />
      ) : (
        <div className="space-y-4">
          {services.map((svc) => (
            <div
              key={svc.id}
              className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:flex-row sm:items-center"
            >
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded bg-navy-900 px-2 py-0.5 text-xs font-semibold text-white">
                    {svc.institution_code}
                  </span>
                  <StatusBadge status={svc.verification_status} />
                  <span
                    className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                      svc.is_published
                        ? "bg-emerald-100 text-emerald-800"
                        : "bg-slate-100 text-slate-600"
                    }`}
                  >
                    {svc.is_published ? "Published" : "Draft"}
                  </span>
                </div>
                <h3 className="mt-2 text-base font-bold text-slate-900">{svc.name}</h3>
                <p className="mt-1 text-xs text-slate-600">{svc.description}</p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                {svc.verification_status !== "verified" && (
                  <button
                    type="button"
                    onClick={() => markVerified(svc)}
                    className="inline-flex items-center gap-1 rounded-lg border border-emerald-300 px-3 py-1.5 text-xs font-semibold text-emerald-700 hover:bg-emerald-50"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Verify
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => togglePublish(svc)}
                  className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  {svc.is_published ? "Unpublish" : "Publish"}
                </button>
                <button
                  type="button"
                  onClick={() => deleteService(svc.id)}
                  className="rounded-lg border border-rose-200 p-1.5 text-rose-600 hover:bg-rose-50"
                  aria-label="Delete service"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </AdminShell>
  );
}

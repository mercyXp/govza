"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, CheckCircle2, ExternalLink, FileCheck2, Info } from "lucide-react";
import { Footer } from "@/components/Footer";
import { Navbar } from "@/components/Navbar";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";
import type { ServiceDetail } from "@/types";

export default function ServiceDetailPage() {
  const params = useParams<{ slug: string }>();
  const [service, setService] = useState<ServiceDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!params?.slug) return;
    apiFetch<ServiceDetail>(`/api/v1/public/services/${params.slug}`)
      .then(setService)
      .catch((e) => setError(e instanceof Error ? e.message : "Service not found"))
      .finally(() => setLoading(false));
  }, [params?.slug]);

  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-12 sm:px-6 lg:px-8">
        <Link
          href="/services"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="h-4 w-4" /> Back to services
        </Link>

        {loading && <div className="mt-6 h-64 animate-pulse rounded-2xl bg-slate-200/70" />}
        {error && (
          <div className="mt-6 rounded-2xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-700">
            {error}
          </div>
        )}

        {service && (
          <div className="mt-6 space-y-8">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
              <div className="flex flex-wrap items-center gap-2.5">
                <span className="rounded-md bg-navy-900 px-3 py-1 text-xs font-semibold text-white">
                  {service.institution.code} — {service.institution.name}
                </span>
                <StatusBadge status={service.verification_status} />
                {service.last_verified_at && (
                  <span className="text-xs text-slate-500">
                    Verified {new Date(service.last_verified_at).toLocaleDateString()}
                  </span>
                )}
              </div>
              <h1 className="mt-4 text-3xl font-bold text-slate-900">{service.name}</h1>
              <p className="mt-3 text-base leading-relaxed text-slate-600">{service.description}</p>

              {service.eligibility && (
                <div className="mt-5 rounded-xl bg-slate-50 p-4 text-sm text-slate-700">
                  <strong className="font-semibold text-slate-900">Eligibility: </strong>
                  {service.eligibility}
                </div>
              )}

              {service.official_website && (
                <div className="mt-5 flex flex-wrap gap-3">
                  <a
                    href={service.official_website}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
                  >
                    Visit Official Portal <ExternalLink className="h-4 w-4" />
                  </a>
                </div>
              )}
            </div>

            <div className="grid gap-8 lg:grid-cols-2">
              {/* Steps */}
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <h2 className="flex items-center gap-2 text-lg font-bold text-slate-900">
                  <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                  Step-by-Step Procedure
                </h2>
                <div className="mt-4 space-y-4">
                  {service.requirements.length === 0 ? (
                    <p className="text-sm text-slate-600">{service.procedure_summary}</p>
                  ) : (
                    service.requirements.map((req) => (
                      <div key={req.id} className="rounded-xl border border-slate-100 bg-slate-50 p-4">
                        <div className="text-xs font-bold uppercase text-emerald-700">
                          Step {req.step_number}
                        </div>
                        <h3 className="mt-1 font-semibold text-slate-900">{req.title}</h3>
                        <p className="mt-1 text-sm text-slate-600">{req.description}</p>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* Documents & Fees */}
              <div className="space-y-6">
                <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                  <h2 className="flex items-center gap-2 text-lg font-bold text-slate-900">
                    <FileCheck2 className="h-5 w-5 text-emerald-600" />
                    Required Documents
                  </h2>
                  <ul className="mt-4 space-y-3">
                    {service.documents.length === 0 ? (
                      <li className="text-sm text-slate-500">No specific document list attached.</li>
                    ) : (
                      service.documents.map((doc) => (
                        <li key={doc.id} className="rounded-xl border border-slate-100 bg-slate-50 p-3.5 text-sm">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold text-slate-900">{doc.document_name}</span>
                            <span className="text-xs text-slate-500">
                              {doc.is_mandatory ? "Mandatory" : "Conditional"}
                            </span>
                          </div>
                          {doc.description && <p className="mt-1 text-slate-600">{doc.description}</p>}
                          {doc.applicable_condition && (
                            <p className="mt-1 text-xs text-orange-700">Condition: {doc.applicable_condition}</p>
                          )}
                        </li>
                      ))
                    )}
                  </ul>
                </div>

                <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                  <h2 className="text-lg font-bold text-slate-900">Official Fees</h2>
                  <div className="mt-4 space-y-3">
                    {service.fees.length === 0 ? (
                      <p className="text-sm text-orange-700">
                        Fee not currently verified. Please confirm with the relevant institution.
                      </p>
                    ) : (
                      service.fees.map((fee) => (
                        <div key={fee.id} className="rounded-xl border border-slate-100 bg-slate-50 p-3.5 text-sm">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold text-slate-900">{fee.fee_name}</span>
                            <StatusBadge status={fee.verification_status} />
                          </div>
                          <p className="mt-1 font-mono text-sm font-semibold text-navy-900">
                            {fee.verification_status === "verified" && fee.amount !== null
                              ? `${fee.currency} ${Number(fee.amount).toLocaleString(undefined, { minimumFractionDigits: 2 })}`
                              : "Fee not currently verified. Please confirm with the relevant institution."}
                          </p>
                          {fee.fee_notes && <p className="mt-1 text-xs text-slate-600">{fee.fee_notes}</p>}
                        </div>
                      ))
                    )}
                  </div>
                </div>
              </div>
            </div>

            {service.notes_and_limitations && (
              <div className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-5 text-sm text-amber-900">
                <Info className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
                <p>{service.notes_and_limitations}</p>
              </div>
            )}
          </div>
        )}
      </main>
      <Footer />
    </div>
  );
}

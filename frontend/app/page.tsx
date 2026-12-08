"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Building2,
  CheckCircle2,
  FileText,
  Landmark,
  MessageSquareText,
  PhoneCall,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { Footer } from "@/components/Footer";
import { Navbar } from "@/components/Navbar";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";
import type { Institution, PublicServiceSummary, PublicStatus } from "@/types";

export default function HomePage() {
  const [status, setStatus] = useState<PublicStatus | null>(null);
  const [institutions, setInstitutions] = useState<Institution[]>([]);
  const [services, setServices] = useState<PublicServiceSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      apiFetch<PublicStatus>("/api/v1/public/status"),
      apiFetch<Institution[]>("/api/v1/public/institutions"),
      apiFetch<PublicServiceSummary[]>("/api/v1/public/services"),
    ])
      .then(([s, insts, svcs]) => {
        setStatus(s);
        setInstitutions(insts);
        setServices(svcs);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load data"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />

      {/* Hero Section */}
      <section className="relative overflow-hidden bg-navy-950 text-white">
        <div className="mx-auto grid max-w-7xl gap-12 px-4 py-16 sm:px-6 lg:grid-cols-12 lg:items-center lg:px-8 lg:py-24">
          <div className="lg:col-span-7">
            <div className="inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-1 text-xs font-semibold text-emerald-300">
              <Sparkles className="h-3.5 w-3.5" />
              Real-Time Voice AI for Zambia (PACRA &amp; ZRA)
            </div>
            <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-white sm:text-5xl lg:text-6xl">
              Government services.{" "}
              <span className="text-emerald-400">Just a phone call away.</span>
            </h1>
            <p className="mt-5 max-w-2xl text-lg leading-relaxed text-slate-300">
              Understand government requirements, find the right steps and get help navigating
              essential Zambian services through a simple voice conversation.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-4">
              {status?.voice_line_configured && status.phone_number ? (
                <a
                  href={`tel:${status.phone_number}`}
                  className="inline-flex items-center gap-2.5 rounded-xl bg-emerald-500 px-6 py-3.5 text-base font-semibold text-navy-950 shadow-lg shadow-emerald-500/20 transition hover:bg-emerald-400"
                >
                  <PhoneCall className="h-5 w-5" />
                  Call GovZa ({status.phone_number})
                </a>
              ) : (
                <Link
                  href="/how-it-works"
                  className="inline-flex items-center gap-2.5 rounded-xl bg-emerald-500 px-6 py-3.5 text-base font-semibold text-navy-950 shadow-lg shadow-emerald-500/20 transition hover:bg-emerald-400"
                >
                  <PhoneCall className="h-5 w-5" />
                  Call GovZa
                </Link>
              )}

              <Link
                href="/services"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-navy-900 px-6 py-3.5 text-base font-semibold text-white transition hover:border-slate-500 hover:bg-navy-800"
              >
                Explore services
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>

            {status && !status.voice_line_configured && (
              <p className="mt-4 inline-flex items-center gap-2 rounded-lg border border-orange-500/30 bg-orange-500/10 px-3 py-1.5 text-xs text-orange-200">
                <ShieldAlert className="h-4 w-4 text-orange-400" />
                Live PSTN phone number awaiting Twilio credentials; local simulator is available in the Admin Dashboard.
              </p>
            )}
          </div>

          {/* Sample Call Card */}
          <div className="lg:col-span-5">
            <div className="rounded-2xl border border-slate-800 bg-navy-900/90 p-6 shadow-2xl">
              <div className="flex items-center justify-between border-b border-slate-800 pb-4">
                <div className="flex items-center gap-2.5">
                  <span className="h-2.5 w-2.5 rounded-full bg-emerald-400" />
                  <span className="text-sm font-semibold text-white">Live Call Journey</span>
                </div>
                <span className="rounded bg-navy-800 px-2 py-0.5 text-xs text-slate-300">
                  Twilio ConversationRelay
                </span>
              </div>
              <div className="mt-4 space-y-3 text-sm">
                <div className="rounded-xl bg-navy-800/80 p-3 text-slate-200">
                  <span className="text-xs font-semibold uppercase tracking-wide text-orange-400">
                    Caller
                  </span>
                  <p className="mt-1">
                    &ldquo;Hello, I want to register a business in Zambia, but I don&apos;t know where to start.&rdquo;
                  </p>
                </div>
                <div className="rounded-xl border border-emerald-500/25 bg-emerald-500/10 p-3 text-slate-100">
                  <span className="text-xs font-semibold uppercase tracking-wide text-emerald-400">
                    GovZa Voice
                  </span>
                  <p className="mt-1">
                    &ldquo;I can help with PACRA registration. First, are you registering a Business Name
                    or incorporating a Private Limited Company?&rdquo;
                  </p>
                </div>
                <div className="flex flex-wrap gap-2 pt-1 text-xs text-slate-300">
                  <span className="rounded-md bg-navy-800 px-2.5 py-1">1. Clarifies eligibility</span>
                  <span className="rounded-md bg-navy-800 px-2.5 py-1">2. Verified fees</span>
                  <span className="rounded-md bg-navy-800 px-2.5 py-1">3. SMS checklist</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            How GovZa Voice works
          </h2>
          <p className="mt-2 text-slate-600">
            Designed for action—not generic Q&amp;A. Every call helps you finish real preparation steps.
          </p>
        </div>

        <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {[
            {
              step: "01",
              title: "Call GovZa",
              desc: "Dial the GovZa phone line from any mobile or landline—no browser forms required.",
              icon: PhoneCall,
            },
            {
              step: "02",
              title: "Explain what you need",
              desc: "Speak naturally in plain English—ask about companies, business names, or TPINs.",
              icon: MessageSquareText,
            },
            {
              step: "03",
              title: "Get verified guidance",
              desc: "GovZa checks verified PACRA and ZRA records and explains steps without invented fees.",
              icon: FileText,
            },
            {
              step: "04",
              title: "Receive SMS checklist",
              desc: "With your permission, GovZa texts your personalized checklist and official links.",
              icon: CheckCircle2,
            },
          ].map((item) => (
            <div
              key={item.step}
              className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold tracking-wider text-orange-600">
                  STEP {item.step}
                </span>
                <item.icon className="h-5 w-5 text-emerald-600" />
              </div>
              <h3 className="mt-4 text-lg font-semibold text-slate-900">{item.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Supported Institutions & Available Services */}
      <section className="border-y border-slate-200 bg-white py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
            <div>
              <h2 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
                Supported Institutions &amp; Services
              </h2>
              <p className="mt-2 text-slate-600">
                Focused deeply on PACRA business registration and ZRA tax compliance.
              </p>
            </div>
            <Link
              href="/services"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-emerald-700 hover:text-emerald-800"
            >
              View all services <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          {error && (
            <div className="mt-6 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
              Unable to load live services from backend ({error}). Ensure the FastAPI server is running.
            </div>
          )}

          {loading ? (
            <div className="mt-8 grid gap-6 md:grid-cols-2">
              <div className="h-40 animate-pulse rounded-2xl bg-slate-100" />
              <div className="h-40 animate-pulse rounded-2xl bg-slate-100" />
            </div>
          ) : (
            <>
              <div className="mt-8 grid gap-6 md:grid-cols-2">
                {institutions.map((inst) => (
                  <div
                    key={inst.id}
                    className="rounded-2xl border border-slate-200 bg-slate-50 p-6"
                  >
                    <div className="flex items-center gap-3">
                      <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-navy-900 text-emerald-400">
                        {inst.code === "PACRA" ? (
                          <Building2 className="h-5 w-5" />
                        ) : (
                          <Landmark className="h-5 w-5" />
                        )}
                      </span>
                      <div>
                        <span className="text-xs font-bold uppercase tracking-wider text-emerald-700">
                          {inst.code}
                        </span>
                        <h3 className="text-lg font-bold text-slate-900">{inst.name}</h3>
                      </div>
                    </div>
                    <p className="mt-3 text-sm leading-relaxed text-slate-600">{inst.description}</p>
                    {inst.official_website && (
                      <a
                        href={inst.official_website}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-3 inline-block text-xs font-semibold text-navy-800 underline"
                      >
                        Official portal: {inst.official_website}
                      </a>
                    )}
                  </div>
                ))}
              </div>

              <div className="mt-10 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
                {services.map((svc) => (
                  <Link
                    key={svc.id}
                    href={`/services/${svc.slug}`}
                    className="group flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:border-emerald-400 hover:shadow-md"
                  >
                    <div>
                      <div className="flex items-center justify-between gap-2">
                        <span className="rounded-md bg-navy-900 px-2.5 py-0.5 text-xs font-semibold text-white">
                          {svc.institution.code}
                        </span>
                        <StatusBadge status={svc.verification_status} />
                      </div>
                      <h3 className="mt-4 text-lg font-semibold text-slate-900 group-hover:text-emerald-700">
                        {svc.name}
                      </h3>
                      <p className="mt-2 line-clamp-3 text-sm text-slate-600">
                        {svc.plain_language_summary || svc.description}
                      </p>
                    </div>
                    <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-3 text-xs font-medium text-slate-500">
                      <span>{svc.category}</span>
                      <span className="inline-flex items-center gap-1 text-emerald-700">
                        View requirements <ArrowRight className="h-3.5 w-3.5" />
                      </span>
                    </div>
                  </Link>
                ))}
              </div>
            </>
          )}
        </div>
      </section>

      {/* Why Voice + Trust Banner */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="grid gap-8 rounded-3xl bg-navy-900 p-8 text-white lg:grid-cols-2 lg:p-12">
          <div>
            <h2 className="text-2xl font-bold sm:text-3xl">Why voice assistance matters</h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-300">
              Many entrepreneurs and citizens have mobile phones with voice access long before they
              feel comfortable navigating complex government portals, PDFs, or statutory forms.
              GovZa meets callers where they are with patient, structured conversation.
            </p>
          </div>
          <div className="rounded-2xl border border-slate-700 bg-navy-950/70 p-6">
            <div className="flex items-center gap-2 text-emerald-400">
              <ShieldCheck className="h-5 w-5" />
              <h3 className="font-semibold">Independent Guidance &amp; Privacy Commitment</h3>
            </div>
            <p className="mt-2 text-sm text-slate-300">
              {status?.disclaimer ||
                "GovZa Voice is an independent guidance service—not an official government portal."}
            </p>
            <ul className="mt-3 space-y-1.5 text-xs text-slate-400">
              <li>• Never asks for banking PINs, OTPs, passwords, or NRCs aloud.</li>
              <li>• Never fabricates unverified government fees or deadlines.</li>
              <li>• Sends SMS checklists only after explicit caller consent.</li>
            </ul>
          </div>
        </div>
      </section>

      <Footer />
    </div>
  );
}

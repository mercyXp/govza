"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Building2,
  CheckCircle2,
  ChevronRight,
  Clock,
  FileText,
  Landmark,
  MapPin,
  MessageSquareText,
  Mic,
  PhoneCall,
  ShieldAlert,
  ShieldCheck,
  Users,
  Zap,
} from "lucide-react";
import { Footer } from "@/components/Footer";
import { HowItWorksSection } from "@/components/HowItWorksSection";
import { GovZaLogoMark, Navbar } from "@/components/Navbar";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";
import type { Institution, PublicServiceSummary, PublicStatus } from "@/types";

const WAVEFORM_HEIGHTS = [14, 24, 38, 22, 46, 30, 52, 34, 48, 26, 40, 20, 32, 16];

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
      <section className="relative overflow-hidden bg-[#040c0a] text-white">
        {/* Fast-decoding eager background image + CSS gradient overlay (no costly backdrop-blur) */}
        <img
          src="/images/hero-bg.jpg"
          alt=""
          aria-hidden="true"
          loading="eager"
          decoding="async"
          className="pointer-events-none absolute inset-0 h-full w-full object-cover object-bottom opacity-55"
        />
        <div
          className="pointer-events-none absolute inset-0 bg-gradient-to-r from-[#040c0a]/95 via-[#040c0a]/75 to-[#041812]/55"
          aria-hidden="true"
        />

        <div className="relative mx-auto max-w-7xl px-4 pb-12 pt-14 sm:px-6 lg:px-8 lg:pb-14 lg:pt-20">
          <div className="grid items-center gap-12 lg:grid-cols-12">
            {/* Left Copy & CTAs */}
            <div className="lg:col-span-6">
              <h1 className="text-4xl font-extrabold leading-[1.1] tracking-tight text-white sm:text-5xl lg:text-[3.4rem]">
                Government &amp; Public Services{" "}
                <span className="block text-emerald-400">Just a phone call away</span>
              </h1>
              <p className="mt-5 max-w-xl text-base leading-relaxed text-slate-300 sm:text-lg">
                Understand government requirements, find the right steps and get help navigating
                essential Zambian services through a simple voice conversation.
              </p>

              <div className="mt-8 flex flex-wrap items-center gap-4">
                {status?.voice_line_configured && status.phone_number ? (
                  <a
                    href={`tel:${status.phone_number}`}
                    className="inline-flex items-center gap-2.5 rounded-full bg-emerald-500 px-7 py-3.5 text-sm font-bold text-[#04100d] shadow-lg shadow-emerald-500/25 transition hover:bg-emerald-400 sm:text-base"
                  >
                    <PhoneCall className="h-4 w-4" />
                    Call Now
                    <ArrowRight className="h-4 w-4" />
                  </a>
                ) : (
                  <Link
                    href="/how-it-works"
                    className="inline-flex items-center gap-2.5 rounded-full bg-emerald-500 px-7 py-3.5 text-sm font-bold text-[#04100d] shadow-lg shadow-emerald-500/25 transition hover:bg-emerald-400 sm:text-base"
                  >
                    <PhoneCall className="h-4 w-4" />
                    Call Now
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                )}

                <Link
                  href="/services"
                  className="inline-flex items-center gap-2 rounded-full border border-emerald-500/35 bg-[#071813]/95 px-6 py-3.5 text-sm font-semibold text-white transition hover:border-emerald-400 hover:bg-[#0b241c] sm:text-base"
                >
                  Explore Services
                  <ChevronRight className="h-4 w-4 text-emerald-400" />
                </Link>
              </div>

              {status && !status.voice_line_configured && (
                <p className="mt-5 inline-flex items-center gap-2 rounded-xl border border-orange-500/35 bg-orange-500/10 px-3.5 py-2 text-xs text-orange-200">
                  <ShieldAlert className="h-4 w-4 shrink-0 text-orange-400" />
                  Live PSTN phone number awaiting Twilio credentials; test via simulator in the Admin Dashboard.
                </p>
              )}
            </div>

            {/* Right Phone Mockup + Floating Action Cards */}
            <div className="relative flex flex-col items-center justify-center gap-6 sm:flex-row lg:col-span-6 lg:justify-end">
              {/* Tilted Smartphone Frame */}
              <div className="relative w-64 rounded-[2.4rem] border-[3px] border-slate-700/80 bg-gradient-to-b from-[#071b15] via-[#04110d] to-[#020806] p-4 shadow-[0_25px_70px_-15px_rgba(16,185,129,0.3)] sm:w-72 lg:-rotate-3">
                {/* Notch */}
                <div className="mx-auto mb-5 h-5 w-24 rounded-full bg-black/90" />

                <div className="flex flex-col items-center px-2 py-4 text-center">
                  <GovZaLogoMark className="h-14 w-14" />
                  <div className="mt-4 text-xl font-bold tracking-tight text-white">
                    GovZa Voice
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-300">
                    Connecting you to Government Services...
                  </p>

                  {/* Voice Waveform */}
                  <div className="my-6 flex h-14 items-center justify-center gap-1.5" aria-hidden="true">
                    {WAVEFORM_HEIGHTS.map((h, i) => (
                      <span
                        key={i}
                        className="w-1 rounded-full bg-gradient-to-t from-emerald-600 to-emerald-300"
                        style={{ height: `${h}px` }}
                      />
                    ))}
                  </div>

                  {/* Mic Button */}
                  <div className="flex h-14 w-14 items-center justify-center rounded-full border-2 border-emerald-400 bg-emerald-500/15 shadow-[0_0_25px_rgba(16,185,129,0.45)]">
                    <Mic className="h-6 w-6 text-emerald-300" />
                  </div>
                  <span className="mt-3 text-xs font-medium text-emerald-300/90">
                    Speak naturally...
                  </span>
                </div>
              </div>

              {/* Floating Feature Cards with Theme Accents */}
              <div className="flex w-full max-w-xs flex-col gap-3.5 sm:w-56">
                {[
                  {
                    icon: Landmark,
                    title: "Access Government Services",
                    boxCls: "border-emerald-500/30 hover:border-emerald-400/70",
                    iconCls: "bg-emerald-500/15 text-emerald-400",
                  },
                  {
                    icon: MessageSquareText,
                    title: "Make Enquiries Instantly",
                    boxCls: "border-sky-500/30 hover:border-sky-400/70",
                    iconCls: "bg-sky-500/15 text-sky-300",
                  },
                  {
                    icon: Zap,
                    title: "Get Help Anytime",
                    boxCls: "border-orange-500/30 hover:border-orange-400/70",
                    iconCls: "bg-orange-500/15 text-orange-400",
                  },
                ].map((card) => (
                  <div
                    key={card.title}
                    className={`flex items-center gap-3.5 rounded-2xl border bg-[#061813]/95 px-4 py-3.5 shadow-lg transition ${card.boxCls}`}
                  >
                    <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${card.iconCls}`}>
                      <card.icon className="h-5 w-5" />
                    </span>
                    <span className="text-sm font-semibold leading-snug text-white">
                      {card.title}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Bottom Hero Trust Strip */}
          <div className="mt-12 grid gap-4 rounded-2xl border border-emerald-500/20 bg-[#051410]/95 p-5 sm:grid-cols-2 lg:grid-cols-4">
            {[
              {
                icon: ShieldCheck,
                title: "Secure & Reliable",
                desc: "Your data is safe with us.",
                ringCls: "border-emerald-500/35 bg-emerald-500/10 text-emerald-400",
              },
              {
                icon: Clock,
                title: "Fast Access",
                desc: "Get help in seconds.",
                ringCls: "border-sky-500/35 bg-sky-500/10 text-sky-300",
              },
              {
                icon: Users,
                title: "Citizen Focused",
                desc: "Services built for you.",
                ringCls: "border-emerald-500/35 bg-emerald-500/10 text-emerald-400",
              },
              {
                icon: MapPin,
                title: "A Digital Zambia",
                desc: "Building a smarter tomorrow.",
                ringCls: "border-orange-500/40 bg-orange-500/10 text-orange-400",
              },
            ].map((item) => (
              <div key={item.title} className="flex items-center gap-3.5 px-2 py-1">
                <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full border ${item.ringCls}`}>
                  <item.icon className="h-5 w-5" />
                </span>
                <div>
                  <div className="text-sm font-bold text-white">{item.title}</div>
                  <div className="text-xs text-slate-400">{item.desc}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works (Connected Animated Flow) */}
      <HowItWorksSection />

      {/* Supported Institutions & Available Services */}
      <section id="supported-services" className="border-y border-slate-200 bg-white py-16">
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
                {institutions.map((inst) => {
                  const isZra = inst.code === "ZRA";
                  return (
                    <div
                      key={inst.id}
                      className={`rounded-2xl border p-6 transition ${
                        isZra
                          ? "border-orange-200/80 bg-gradient-to-br from-orange-50/50 to-slate-50"
                          : "border-emerald-200/80 bg-gradient-to-br from-emerald-50/50 to-slate-50"
                      }`}
                    >
                      <div className="flex items-center gap-3">
                        <span
                          className={`flex h-10 w-10 items-center justify-center rounded-xl bg-navy-900 ${
                            isZra ? "text-orange-400" : "text-emerald-400"
                          }`}
                        >
                          {inst.code === "PACRA" ? (
                            <Building2 className="h-5 w-5" />
                          ) : (
                            <Landmark className="h-5 w-5" />
                          )}
                        </span>
                        <div>
                          <span
                            className={`text-xs font-bold uppercase tracking-wider ${
                              isZra ? "text-orange-600" : "text-emerald-700"
                            }`}
                          >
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
                          className="mt-3 inline-block text-xs font-semibold text-navy-800 underline hover:text-emerald-700"
                        >
                          Official portal: {inst.official_website}
                        </a>
                      )}
                    </div>
                  );
                })}
              </div>

              <div className="mt-10 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
                {services.map((svc) => {
                  const isZra = svc.institution.code === "ZRA";
                  return (
                    <Link
                      key={svc.id}
                      href={`/services/${svc.slug}`}
                      className={`group flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:shadow-md ${
                        isZra ? "hover:border-orange-400" : "hover:border-emerald-400"
                      }`}
                    >
                      <div>
                        <div className="flex items-center justify-between gap-2">
                          <span
                            className={`rounded-md px-2.5 py-0.5 text-xs font-semibold text-white ${
                              isZra ? "bg-orange-600" : "bg-navy-900"
                            }`}
                          >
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
                        <span
                          className={`inline-flex items-center gap-1 ${
                            isZra ? "text-orange-600" : "text-emerald-700"
                          }`}
                        >
                          View requirements <ArrowRight className="h-3.5 w-3.5" />
                        </span>
                      </div>
                    </Link>
                  );
                })}
              </div>
            </>
          )}
        </div>
      </section>

      {/* Why Voice + Trust Banner */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="grid gap-8 rounded-3xl border border-navy-700 bg-gradient-to-br from-navy-950 via-navy-900 to-[#061813] p-8 text-white shadow-xl lg:grid-cols-2 lg:p-12">
          <div>
            <span className="inline-flex items-center rounded-full border border-orange-400/40 bg-orange-500/10 px-3 py-1 text-xs font-semibold text-orange-300">
              Independent Civic Guidance
            </span>
            <h2 className="mt-4 text-2xl font-bold sm:text-3xl">Why voice assistance matters</h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-300">
              Many entrepreneurs and citizens have mobile phones with voice access long before they
              feel comfortable navigating complex government portals, PDFs, or statutory forms.
              GovZa meets callers where they are with patient, structured conversation.
            </p>
          </div>
          <div className="rounded-2xl border border-emerald-500/25 bg-[#040c0a]/85 p-6">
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

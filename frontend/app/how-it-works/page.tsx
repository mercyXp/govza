"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { CheckCircle2, MessageSquare, PhoneCall, Smartphone } from "lucide-react";
import { Footer } from "@/components/Footer";
import { Navbar } from "@/components/Navbar";
import { apiFetch } from "@/lib/api";

export default function HowItWorksPage() {
  const [phone, setPhone] = useState("");
  const [passcode, setPasscode] = useState("");
  const [passcodeRequired, setPasscodeRequired] = useState(false);
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [resultMsg, setResultMsg] = useState<{ ok: boolean; text: string } | null>(null);

  useEffect(() => {
    apiFetch<{ outbound_passcode_required?: boolean }>("/api/v1/public/status")
      .then((s) => setPasscodeRequired(Boolean(s.outbound_passcode_required)))
      .catch(() => undefined);
  }, []);

  async function handleCallMe(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setResultMsg(null);
    try {
      const res = await apiFetch<{
        initiated: boolean;
        status: string;
        message: string;
      }>("/api/v1/public/call-me", {
        method: "POST",
        body: JSON.stringify({
          phone_number: phone,
          consent_granted: consent,
          passcode: passcode || undefined,
        }),
      });
      setResultMsg({ ok: res.initiated, text: res.message });
    } catch (err) {
      setResultMsg({
        ok: false,
        text: err instanceof Error ? err.message : "Could not trigger call",
      });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-14 sm:px-6 lg:px-8">
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
          How GovZa Voice Works
        </h1>
        <p className="mt-3 max-w-2xl text-slate-600">
          Built on Twilio Conversation Relay and a verified PACRA &amp; ZRA knowledge base, GovZa
          guides callers from confusion to an actionable SMS checklist in minutes.
        </p>

        {/* Hosted Outbound Call Trigger for Judges & Callers */}
        <section className="mt-8 rounded-2xl border border-emerald-200 bg-white p-6 shadow-sm sm:p-8">
          <div className="flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
            <div className="max-w-md">
              <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700">
                Judge &amp; Live Demo Access
              </span>
              <h2 className="mt-3 text-xl font-bold text-slate-900">
                Have GovZa Call Your Phone
              </h2>
              <p className="mt-1.5 text-sm text-slate-600">
                Enter your phone number (e.g. +260977123456 or +14155551234) and consent to receive
                a live Twilio Conversation Relay call from GovZa (capped at 5 minutes per demo call).
              </p>
            </div>

            <form onSubmit={handleCallMe} className="w-full max-w-md space-y-3">
              <input
                type="tel"
                required
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="+260977123456 or +1..."
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-emerald-500 focus:outline-none"
              />
              {passcodeRequired && (
                <input
                  type="password"
                  required
                  value={passcode}
                  onChange={(e) => setPasscode(e.target.value)}
                  placeholder="Demo passcode (provided to judges)"
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-emerald-500 focus:outline-none"
                />
              )}
              <label className="flex items-start gap-2 text-xs text-slate-600">
                <input
                  type="checkbox"
                  checked={consent}
                  onChange={(e) => setConsent(e.target.checked)}
                  className="mt-0.5"
                />
                I consent to receive a one-time automated voice demonstration call from GovZa Voice.
              </label>
              <button
                type="submit"
                disabled={busy || !consent}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-700 disabled:opacity-50"
              >
                <PhoneCall className="h-4 w-4" />
                {busy ? "Triggering Call..." : "Call My Phone Now"}
              </button>
              {resultMsg && (
                <div
                  className={`rounded-xl border p-3 text-xs ${
                    resultMsg.ok
                      ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                      : "border-amber-200 bg-amber-50 text-amber-900"
                  }`}
                >
                  {resultMsg.text}
                </div>
              )}
            </form>
          </div>
        </section>

        <div className="mt-10 grid gap-6 md:grid-cols-2">
          {[
            {
              icon: PhoneCall,
              title: "1. Call GovZa",
              body: "Dial the GovZa Twilio number (or trigger an outbound call above). GovZa answers with a warm greeting and listens naturally—even if you interrupt mid-sentence.",
            },
            {
              icon: MessageSquare,
              title: "2. Tell the assistant what you need",
              body: "Say things like 'I want to start a small business' or 'How do I get a TPIN?'. GovZa asks clarifying questions one at a time.",
            },
            {
              icon: CheckCircle2,
              title: "3. Get clear, verified guidance",
              body: "GovZa retrieves verified requirements, documents, and statutory fees—and honestly flags any unverified fees instead of guessing.",
            },
            {
              icon: Smartphone,
              title: "4. Receive your next steps by SMS",
              body: "After asking your consent and confirming your phone number, GovZa texts your personalized checklist and official PACRA/ZRA links.",
            },
          ].map((step) => (
            <div key={step.title} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <step.icon className="h-6 w-6 text-emerald-600" />
              <h2 className="mt-4 text-lg font-bold text-slate-900">{step.title}</h2>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{step.body}</p>
            </div>
          ))}
        </div>

        <div className="mt-12 rounded-2xl bg-navy-900 p-8 text-white">
          <h2 className="text-xl font-bold">Example SMS Checklist Delivered After a Call</h2>
          <pre className="mt-4 overflow-x-auto whitespace-pre-wrap rounded-xl bg-navy-950 p-4 font-mono text-xs text-emerald-300">
{`GovZa: Your PACRA Private Company Limited by Shares Incorporation checklist is ready.

1. Step 1: Name Clearance (Companies Form 1)
2. Step 3: Directors & Shareholders Details
3. Step 4: Registered Office & Share Capital
4. Step 5: Application for Incorporation (Form 3)

Documents: National Registration Card (NRC) or Passport, Cleared Company Name Notice, Completed Companies Form 3
Fees: Name Clearance (Companies Form 1): ZMW 120.00; Company Incorporation Base Fee: ZMW 1,266.67 (varies by share capital).
Official info: https://www.pacra.org.zm
GovZa provides guidance and does not submit your application.`}
          </pre>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              href="/services"
              className="rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-navy-950 hover:bg-emerald-400"
            >
              Browse Services
            </Link>
            <Link
              href="/admin/live-calls"
              className="rounded-lg border border-slate-600 px-4 py-2 text-sm font-semibold text-white hover:border-slate-400"
            >
              Try Simulator (Admin)
            </Link>
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}

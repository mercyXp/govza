import React from "react";
import { Footer } from "@/components/Footer";
import { Navbar } from "@/components/Navbar";

export default function PrivacyPage() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="mx-auto w-full max-w-4xl flex-1 px-4 py-14 sm:px-6 lg:px-8">
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">Privacy &amp; Data Policy</h1>
        <p className="mt-3 text-sm text-slate-500">
          Data minimization, explicit SMS consent, and zero sensitive credential collection.
        </p>

        <div className="mt-8 space-y-6 rounded-2xl border border-slate-200 bg-white p-6 sm:p-8">
          <section>
            <h2 className="text-lg font-bold text-slate-900">1. What Data We Collect</h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              During a call, GovZa stores call metadata (Twilio Call SID, call duration, masked
              caller number), conversation transcripts, retrieved knowledge sources, tool execution
              records, and—only when you consent—your destination phone number for SMS checklists
              and saved journey progress.
            </p>
          </section>

          <section>
            <h2 className="text-lg font-bold text-slate-900">2. What We Never Collect</h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              GovZa never requests passwords, banking PINs, OTP codes, card security codes, or
              sensitive identity numbers such as NRC numbers or TPINs aloud over an ordinary phone call.
              Raw call audio is not recorded or stored by default.
            </p>
          </section>

          <section>
            <h2 className="text-lg font-bold text-slate-900">3. Retention &amp; Consent</h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              Conversation and SMS logs are retained for up to 90 days (configurable by administrators)
              for quality assurance and support case resolution. SMS messages are sent strictly upon
              explicit caller consent—never for unsolicited marketing.
            </p>
          </section>
        </div>
      </main>
      <Footer />
    </div>
  );
}

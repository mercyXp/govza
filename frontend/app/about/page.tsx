import React from "react";
import { Footer } from "@/components/Footer";
import { Navbar } from "@/components/Navbar";

export default function AboutPage() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="mx-auto w-full max-w-4xl flex-1 px-4 py-14 sm:px-6 lg:px-8">
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">About GovZa Voice</h1>
        <p className="mt-4 text-base leading-relaxed text-slate-700">
          GovZa Voice was created to make Zambian public-service guidance accessible to everyone
          with a phone—especially first-time entrepreneurs, traders, and citizens who find
          government portals and administrative jargon intimidating.
        </p>

        <div className="mt-8 grid gap-6 sm:grid-cols-2">
          <div className="rounded-2xl border border-slate-200 bg-white p-6">
            <h2 className="text-lg font-bold text-slate-900">Independent Guidance Platform</h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              GovZa Voice is an independent civic-tech assistant and is not affiliated with or
              endorsed by PACRA, ZRA, or any Zambian government ministry. It never claims to submit
              applications or process statutory payments on behalf of callers.
            </p>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-6">
            <h2 className="text-lg font-bold text-slate-900">Grounded &amp; Transparent</h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              Every requirement, document list, and fee in GovZa carries a source URL and
              verification status. When information is unverified or outside our scope, GovZa
              explicitly says so and directs callers to official portals.
            </p>
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}

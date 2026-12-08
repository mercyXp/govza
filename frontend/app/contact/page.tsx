import React from "react";
import { Mail, Phone, ShieldCheck } from "lucide-react";
import { Footer } from "@/components/Footer";
import { Navbar } from "@/components/Navbar";

export default function ContactPage() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="mx-auto w-full max-w-4xl flex-1 px-4 py-14 sm:px-6 lg:px-8">
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">Contact &amp; Official Channels</h1>
        <p className="mt-3 text-slate-600">
          For official statutory filings, payments, or status checks, always contact PACRA or ZRA directly.
        </p>

        <div className="mt-8 grid gap-6 md:grid-cols-2">
          <div className="rounded-2xl border border-slate-200 bg-white p-6">
            <h2 className="text-lg font-bold text-slate-900">PACRA Official Contact</h2>
            <p className="mt-2 text-sm text-slate-600">
              Patents and Companies Registration Agency — Lusaka, Zambia
            </p>
            <ul className="mt-4 space-y-2 text-sm text-slate-700">
              <li className="flex items-center gap-2"><Phone className="h-4 w-4 text-emerald-600" /> +260 211 255151</li>
              <li className="flex items-center gap-2"><Mail className="h-4 w-4 text-emerald-600" /> info@pacra.org.zm</li>
              <li>Website: https://www.pacra.org.zm</li>
            </ul>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-6">
            <h2 className="text-lg font-bold text-slate-900">ZRA Official Contact</h2>
            <p className="mt-2 text-sm text-slate-600">
              Zambia Revenue Authority — Revenue House, Lusaka
            </p>
            <ul className="mt-4 space-y-2 text-sm text-slate-700">
              <li className="flex items-center gap-2"><Phone className="h-4 w-4 text-emerald-600" /> 4111 (Toll-Free Call Centre)</li>
              <li className="flex items-center gap-2"><Mail className="h-4 w-4 text-emerald-600" /> advice@zra.org.zm</li>
              <li>Website: https://www.zra.org.zm</li>
            </ul>
          </div>
        </div>

        <div className="mt-8 rounded-2xl border border-slate-200 bg-slate-100 p-6 text-sm text-slate-700">
          <div className="flex items-center gap-2 font-semibold text-slate-900">
            <ShieldCheck className="h-4 w-4 text-emerald-600" />
            GovZa Support &amp; Callback Escalations
          </div>
          <p className="mt-2">
            If GovZa created a support case or callback request during your call, authorized staff review
            it through the GovZa Admin Dashboard.
          </p>
        </div>
      </main>
      <Footer />
    </div>
  );
}

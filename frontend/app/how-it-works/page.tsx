import React from "react";
import Link from "next/link";
import { CheckCircle2, MessageSquare, PhoneCall, Smartphone } from "lucide-react";
import { Footer } from "@/components/Footer";
import { Navbar } from "@/components/Navbar";

export default function HowItWorksPage() {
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

        <div className="mt-10 grid gap-6 md:grid-cols-2">
          {[
            {
              icon: PhoneCall,
              title: "1. Call GovZa",
              body: "Dial the GovZa Twilio number. GovZa answers with a warm greeting and listens naturally—even if you interrupt mid-sentence to ask a question.",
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
              body: "After asking your consent and confirming your +260 phone number, GovZa texts your personalized checklist and official PACRA/ZRA links.",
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

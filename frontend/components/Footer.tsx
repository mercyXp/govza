import Link from "next/link";
import { PhoneCall } from "lucide-react";

export function Footer() {
  return (
    <footer className="border-t border-slate-800 bg-navy-950 text-slate-300">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-8 md:grid-cols-4">
          <div className="md:col-span-2">
            <div className="flex items-center gap-2.5">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-500 text-navy-950">
                <PhoneCall className="h-4 w-4" />
              </span>
              <span className="text-base font-bold text-white">GovZa Voice</span>
            </div>
            <p className="mt-3 max-w-md text-sm leading-relaxed text-slate-400">
              Government services, made easier through conversation. GovZa Voice is an independent
              guidance assistant for Zambian citizens and small-business owners. It does not submit
              government applications or collect statutory fees.
            </p>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Explore
            </h3>
            <ul className="mt-3 space-y-2 text-sm">
              <li>
                <Link href="/services" className="hover:text-white">
                  Supported Services
                </Link>
              </li>
              <li>
                <Link href="/how-it-works" className="hover:text-white">
                  How It Works
                </Link>
              </li>
              <li>
                <Link href="/about" className="hover:text-white">
                  About GovZa
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Trust & Support
            </h3>
            <ul className="mt-3 space-y-2 text-sm">
              <li>
                <Link href="/privacy" className="hover:text-white">
                  Privacy & Data Policy
                </Link>
              </li>
              <li>
                <Link href="/contact" className="hover:text-white">
                  Contact & Escalation
                </Link>
              </li>
              <li>
                <Link href="/admin" className="hover:text-white">
                  Admin Console
                </Link>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-start justify-between gap-4 border-t border-slate-800 pt-6 text-xs text-slate-500 sm:flex-row sm:items-center">
          <p>
            © {new Date().getFullYear()} GovZa Voice. Open-source MIT License. Built for Twilio Voice AI Hackathon.
          </p>
          <p>Always verify current statutory tariffs on pacra.org.zm and zra.org.zm.</p>
        </div>
      </div>
    </footer>
  );
}

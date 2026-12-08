import Link from "next/link";
import { GovZaLogoMark } from "@/components/Navbar";

export function Footer() {
  return (
    <footer className="border-t border-emerald-500/15 bg-[#040c0a] text-slate-300">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-8 md:grid-cols-4">
          <div className="md:col-span-2">
            <div className="flex items-center gap-2.5">
              <GovZaLogoMark className="h-8 w-8" />
              <span className="text-base font-bold text-white">
                GovZa <span className="text-emerald-400">Voice</span>
              </span>
            </div>
            <p className="mt-3 max-w-md text-sm leading-relaxed text-slate-400">
              Government services, made easier through conversation. GovZa Voice is an independent
              guidance assistant for Zambian citizens and small-business owners. It does not submit
              government applications or collect statutory fees.
            </p>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
              Explore
            </h3>
            <ul className="mt-3 space-y-2 text-sm">
              <li>
                <Link href="/services" className="transition hover:text-white">
                  Supported Services
                </Link>
              </li>
              <li>
                <Link href="/how-it-works" className="transition hover:text-white">
                  How It Works
                </Link>
              </li>
              <li>
                <Link href="/about" className="transition hover:text-white">
                  About GovZa
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-orange-400">
              Trust &amp; Support
            </h3>
            <ul className="mt-3 space-y-2 text-sm">
              <li>
                <Link href="/privacy" className="transition hover:text-white">
                  Privacy &amp; Data Policy
                </Link>
              </li>
              <li>
                <Link href="/contact" className="transition hover:text-white">
                  Contact &amp; Escalation
                </Link>
              </li>
              <li>
                <Link href="/admin" className="transition hover:text-white">
                  Admin Console
                </Link>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-start justify-between gap-4 border-t border-emerald-500/15 pt-6 text-xs text-slate-500 sm:flex-row sm:items-center">
          <p>
            © {new Date().getFullYear()} GovZa Voice. Open-source MIT License. Built for Twilio Voice AI Hackathon.
          </p>
          <p>Always verify current statutory tariffs on pacra.org.zm and zra.org.zm.</p>
        </div>
      </div>
    </footer>
  );
}

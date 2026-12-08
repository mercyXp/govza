import Link from "next/link";
import { ChevronRight, Mail } from "lucide-react";
import { GovZaLogoMark } from "@/components/Navbar";

export function Footer() {
  return (
    <footer className="border-t border-slate-800/80 bg-[#050b14] text-slate-300">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-10 sm:grid-cols-2 lg:grid-cols-12 lg:gap-8">
          {/* Brand Column (no social icons) */}
          <div className="lg:col-span-4">
            <div className="flex items-center gap-2.5">
              <GovZaLogoMark className="h-9 w-9 shrink-0" />
              <span className="text-lg font-bold tracking-tight text-white">
                GovZa <span className="text-emerald-400">Voice</span>
              </span>
            </div>
            <p className="mt-4 max-w-sm text-sm leading-relaxed text-slate-400">
              Government services, made easier through conversation. GovZa Voice is an independent
              guidance assistant for Zambian citizens and small-business owners. It does not submit
              government applications or collect statutory fees.
            </p>
          </div>

          {/* Explore Column */}
          <div className="lg:col-span-2 lg:border-l lg:border-slate-800/80 lg:pl-7">
            <h3 className="text-xs font-bold uppercase tracking-wider text-white">Explore</h3>
            <div className="mt-2 h-0.5 w-7 rounded-full bg-emerald-400" aria-hidden="true" />
            <ul className="mt-4 space-y-3 text-sm">
              {[
                { href: "/services", label: "Supported Services" },
                { href: "/how-it-works", label: "How It Works" },
                { href: "/about", label: "About GovZa" },
              ].map((link) => (
                <li key={link.href}>
                  <Link
                    href={link.href}
                    className="group flex items-center justify-between gap-2 text-slate-300 transition hover:text-emerald-300"
                  >
                    <span>{link.label}</span>
                    <ChevronRight className="h-3.5 w-3.5 shrink-0 text-slate-500 transition group-hover:translate-x-0.5 group-hover:text-emerald-400" />
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Trust & Support Column */}
          <div className="lg:col-span-2 lg:border-l lg:border-slate-800/80 lg:pl-7">
            <h3 className="text-xs font-bold uppercase tracking-wider text-white">
              Trust &amp; Support
            </h3>
            <div className="mt-2 h-0.5 w-7 rounded-full bg-orange-400" aria-hidden="true" />
            <ul className="mt-4 space-y-3 text-sm">
              {[
                { href: "/privacy", label: "Privacy & Data Policy" },
                { href: "/contact", label: "Contact & Escalation" },
                { href: "/admin", label: "Admin Console" },
              ].map((link) => (
                <li key={link.href}>
                  <Link
                    href={link.href}
                    className="group flex items-center justify-between gap-2 text-slate-300 transition hover:text-emerald-300"
                  >
                    <span>{link.label}</span>
                    <ChevronRight className="h-3.5 w-3.5 shrink-0 text-slate-500 transition group-hover:translate-x-0.5 group-hover:text-emerald-400" />
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Subscribe Column (honest unimplemented placeholder) */}
          <div className="lg:col-span-4 lg:border-l lg:border-slate-800/80 lg:pl-7">
            <h3 className="text-base font-bold text-white">Subscribe to Updates</h3>
            <p className="mt-2 text-sm text-slate-400">
              Get the latest updates and service improvements.
            </p>

            <div className="mt-4 flex w-full items-center gap-2 rounded-full border border-slate-700/80 bg-[#0b1523] p-1.5">
              <Mail className="ml-2.5 h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
              <input
                type="email"
                disabled
                readOnly
                placeholder="Not yet implemented"
                aria-label="Subscribe email (not yet implemented)"
                className="min-w-0 flex-1 appearance-none bg-transparent text-xs text-slate-300 placeholder-slate-400 focus:outline-none disabled:cursor-not-allowed sm:text-sm"
              />
              <button
                type="button"
                disabled
                title="Newsletter subscription is not yet implemented"
                className="shrink-0 cursor-not-allowed rounded-full bg-emerald-500/75 px-4 py-2 text-xs font-bold text-[#04100d] opacity-80 sm:px-5 sm:text-sm"
              >
                Subscribe
              </button>
            </div>
            <p className="mt-2 text-[11px] text-slate-500">
              Newsletter updates are not yet implemented.
            </p>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-start justify-between gap-4 border-t border-slate-800/80 pt-6 text-xs text-slate-500 sm:flex-row sm:items-center">
          <p>
            © {new Date().getFullYear()} GovZa Voice. Open-source MIT License. Built for Twilio Voice AI Hackathon.
          </p>
          <p>Always verify current statutory tariffs on pacra.org.zm and zra.org.zm.</p>
        </div>
      </div>
    </footer>
  );
}

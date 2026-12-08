"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Menu, PhoneCall, ShieldCheck, X } from "lucide-react";

const NAV_LINKS = [
  { href: "/services", label: "Services" },
  { href: "/how-it-works", label: "How It Works" },
  { href: "/about", label: "About" },
  { href: "/privacy", label: "Privacy" },
  { href: "/contact", label: "Contact" },
];

export function Navbar() {
  const [open, setOpen] = useState(false);

  return (
    <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-navy-950/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6 lg:px-8">
        <Link href="/" className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-500 text-navy-950 shadow-sm">
            <PhoneCall className="h-5 w-5" />
          </span>
          <div>
            <span className="text-lg font-bold tracking-tight text-white">GovZa</span>
            <span className="ml-1.5 rounded bg-emerald-500/15 px-1.5 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-emerald-400">
              Voice
            </span>
          </div>
        </Link>

        <nav className="hidden items-center gap-6 md:flex">
          {NAV_LINKS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="text-sm font-medium text-slate-300 transition hover:text-white"
            >
              {item.label}
            </Link>
          ))}
        </nav>

        <div className="hidden items-center gap-3 md:flex">
          <Link
            href="/admin"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-slate-500 hover:text-white"
          >
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
            Admin Dashboard
          </Link>
          <Link
            href="/how-it-works"
            className="rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-navy-950 transition hover:bg-emerald-400"
          >
            Call GovZa
          </Link>
        </div>

        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          className="rounded-lg p-2 text-slate-300 hover:bg-navy-800 md:hidden"
          aria-label="Toggle navigation"
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {open && (
        <div className="border-t border-slate-800 bg-navy-900 px-4 py-4 md:hidden">
          <div className="flex flex-col gap-3">
            {NAV_LINKS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setOpen(false)}
                className="rounded-md px-2 py-1.5 text-sm font-medium text-slate-200 hover:bg-navy-800"
              >
                {item.label}
              </Link>
            ))}
            <div className="mt-2 flex flex-col gap-2 border-t border-slate-800 pt-3">
              <Link
                href="/admin"
                onClick={() => setOpen(false)}
                className="rounded-lg border border-slate-700 px-3 py-2 text-center text-sm font-medium text-slate-200"
              >
                Admin Dashboard
              </Link>
              <Link
                href="/how-it-works"
                onClick={() => setOpen(false)}
                className="rounded-lg bg-emerald-500 px-3 py-2 text-center text-sm font-semibold text-navy-950"
              >
                Call GovZa
              </Link>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}

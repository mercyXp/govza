"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Menu, ShieldCheck, X } from "lucide-react";

const NAV_LINKS = [
  { href: "/services", label: "Services" },
  { href: "/how-it-works", label: "How It Works" },
  { href: "/about", label: "About" },
  { href: "/privacy", label: "Privacy" },
  { href: "/contact", label: "Contact" },
];

export function GovZaLogoMark({ className = "h-9 w-9" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 48 48"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      {/* Speech bubble ring */}
      <path
        d="M24 5C13.507 5 5 13.059 5 23c0 4.544 1.773 8.693 4.7 11.863L7.5 42.5l8.18-3.03A19.6 19.6 0 0 0 24 41c10.493 0 19-8.059 19-18S34.493 5 24 5Z"
        stroke="#10b981"
        strokeWidth="3.2"
        strokeLinecap="round"
        strokeLinejoin="round"
        fill="#061a14"
      />
      {/* Civic building pediment & pillars */}
      <path d="M13.5 19.5 22 14.5l8.5 5H13.5Z" fill="#ffffff" />
      <rect x="14.5" y="21" width="2.2" height="7" rx="0.5" fill="#ffffff" />
      <rect x="18.6" y="21" width="2.2" height="7" rx="0.5" fill="#ffffff" />
      <rect x="22.7" y="21" width="2.2" height="7" rx="0.5" fill="#ffffff" />
      <rect x="26.8" y="21" width="2.2" height="7" rx="0.5" fill="#ffffff" />
      <rect x="13" y="29" width="18" height="2.2" rx="1" fill="#ffffff" />
      {/* Soundwaves */}
      <path
        d="M33 19.5c1.5 1.8 1.5 5.2 0 7M36.5 17c2.3 3.1 2.3 8.9 0 12"
        stroke="#34d399"
        strokeWidth="2.4"
        strokeLinecap="round"
      />
    </svg>
  );
}

export function Navbar() {
  const [open, setOpen] = useState(false);

  return (
    <header className="sticky top-0 z-40 border-b border-emerald-500/15 bg-[#040c0a]/95 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6 lg:px-8">
        <Link href="/" className="flex items-center gap-2.5">
          <GovZaLogoMark className="h-9 w-9 shrink-0" />
          <div className="flex items-baseline gap-1.5">
            <span className="text-lg font-bold tracking-tight text-white">GovZa</span>
            <span className="text-lg font-bold tracking-tight text-emerald-400">Voice</span>
          </div>
        </Link>

        <nav className="hidden items-center gap-7 md:flex">
          {NAV_LINKS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="text-sm font-medium text-slate-300 transition hover:text-emerald-300"
            >
              {item.label}
            </Link>
          ))}
        </nav>

        <div className="hidden items-center md:flex">
          <Link
            href="/admin"
            className="inline-flex items-center gap-2 rounded-xl border border-emerald-500/35 bg-[#071813] px-4 py-2 text-xs font-semibold text-slate-100 transition hover:border-emerald-400 hover:bg-emerald-500/15 hover:text-white"
          >
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
            Admin Dashboard
          </Link>
        </div>

        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          className="rounded-lg p-2 text-slate-300 hover:bg-emerald-500/10 md:hidden"
          aria-label="Toggle navigation"
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {open && (
        <div className="border-t border-emerald-500/15 bg-[#040c0a] px-4 py-4 md:hidden">
          <div className="flex flex-col gap-3">
            {NAV_LINKS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setOpen(false)}
                className="rounded-md px-2 py-1.5 text-sm font-medium text-slate-200 hover:bg-emerald-500/10"
              >
                {item.label}
              </Link>
            ))}
            <div className="mt-2 border-t border-emerald-500/15 pt-3">
              <Link
                href="/admin"
                onClick={() => setOpen(false)}
                className="flex items-center justify-center gap-2 rounded-xl border border-emerald-500/35 bg-[#071813] px-3 py-2 text-sm font-semibold text-slate-100"
              >
                <ShieldCheck className="h-4 w-4 text-emerald-400" />
                Admin Dashboard
              </Link>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}

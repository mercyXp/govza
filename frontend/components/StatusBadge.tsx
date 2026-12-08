import React from "react";

const STYLES: Record<string, string> = {
  verified: "bg-emerald-50 text-emerald-700 border-emerald-200",
  resolved: "bg-emerald-50 text-emerald-700 border-emerald-200",
  completed: "bg-emerald-50 text-emerald-700 border-emerald-200",
  delivered: "bg-emerald-50 text-emerald-700 border-emerald-200",
  sent: "bg-emerald-50 text-emerald-700 border-emerald-200",
  in_progress: "bg-sky-50 text-sky-700 border-sky-200",
  open: "bg-amber-50 text-amber-800 border-amber-200",
  pending_review: "bg-amber-50 text-amber-800 border-amber-200",
  awaiting_information: "bg-amber-50 text-amber-800 border-amber-200",
  unverified: "bg-orange-50 text-orange-800 border-orange-200",
  unconfigured: "bg-slate-100 text-slate-700 border-slate-300",
  outdated: "bg-rose-50 text-rose-700 border-rose-200",
  failed: "bg-rose-50 text-rose-700 border-rose-200",
  escalated: "bg-orange-50 text-orange-800 border-orange-200",
};

export function StatusBadge({ status }: { status: string }) {
  const key = (status || "").toLowerCase();
  const cls = STYLES[key] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${cls}`}
    >
      {status.replace(/_/g, " ")}
    </span>
  );
}

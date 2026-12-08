"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { PhoneCall, RefreshCw, Send, Square, Zap } from "lucide-react";
import { AdminShell } from "@/components/AdminShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";

interface LiveCall {
  id: string;
  conversation_id: string;
  twilio_call_sid: string | null;
  from_number_masked: string;
  status: string;
  is_simulated: boolean;
  duration_seconds: number;
  current_intent: string | null;
  agent_state: string;
  started_at: string;
}

interface SimTurnMsg {
  role: "user" | "assistant";
  text: string;
  tools?: string[];
}

export default function LiveCallsPage() {
  const [liveCalls, setLiveCalls] = useState<LiveCall[]>([]);
  const [loading, setLoading] = useState(true);

  // Simulator state (explicitly marked as simulated local test)
  const [simPhone, setSimPhone] = useState("+260977123456");
  const [convId, setConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<SimTurnMsg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [simError, setSimError] = useState<string | null>(null);

  async function refreshLive() {
    try {
      const rows = await apiFetch<LiveCall[]>("/api/v1/admin/calls/live", { auth: true });
      setLiveCalls(rows);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refreshLive();
    const timer = setInterval(refreshLive, 5000);
    return () => clearInterval(timer);
  }, []);

  async function startSimulator() {
    setBusy(true);
    setSimError(null);
    try {
      const res = await apiFetch<{ conversation_id: string; greeting: string }>(
        "/api/v1/agent/simulate/start",
        {
          method: "POST",
          auth: true,
          body: JSON.stringify({ caller_phone: simPhone }),
        }
      );
      setConvId(res.conversation_id);
      setMessages([{ role: "assistant", text: res.greeting }]);
      await refreshLive();
    } catch (e) {
      setSimError(e instanceof Error ? e.message : "Failed to start simulator");
    } finally {
      setBusy(false);
    }
  }

  async function sendTurn(e: React.FormEvent) {
    e.preventDefault();
    if (!convId || !input.trim()) return;
    const utterance = input.trim();
    setInput("");
    setMessages((prev) => [...prev, { role: "user", text: utterance }]);
    setBusy(true);
    setSimError(null);
    try {
      const res = await apiFetch<{
        reply: string;
        tool_calls: { tool: string }[];
        should_end_call: boolean;
      }>("/api/v1/agent/simulate/turn", {
        method: "POST",
        auth: true,
        body: JSON.stringify({ conversation_id: convId, utterance }),
      });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.reply,
          tools: res.tool_calls?.map((t) => t.tool),
        },
      ]);
      if (res.should_end_call) {
        await endSimulator();
      } else {
        await refreshLive();
      }
    } catch (e) {
      setSimError(e instanceof Error ? e.message : "Turn failed");
    } finally {
      setBusy(false);
    }
  }

  async function endSimulator() {
    if (!convId) return;
    setBusy(true);
    try {
      await apiFetch("/api/v1/agent/simulate/end", {
        method: "POST",
        auth: true,
        body: JSON.stringify({ conversation_id: convId }),
      });
      setConvId(null);
      await refreshLive();
    } finally {
      setBusy(false);
    }
  }

  return (
    <AdminShell
      title="Live Calls & Agent Simulator"
      subtitle="Monitor active Twilio calls and test the GovZa Voice agent locally"
    >
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Active Calls Table */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-6">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-900">Active Calls</h2>
            <button
              type="button"
              onClick={refreshLive}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <RefreshCw className="h-3.5 w-3.5" /> Refresh
            </button>
          </div>

          {loading ? (
            <div className="mt-4 h-40 animate-pulse rounded-xl bg-slate-100" />
          ) : liveCalls.length === 0 ? (
            <div className="mt-6 rounded-xl border border-dashed border-slate-200 p-8 text-center text-sm text-slate-500">
              No active calls in progress right now.
            </div>
          ) : (
            <div className="mt-4 space-y-3">
              {liveCalls.map((c) => (
                <div
                  key={c.id}
                  className="flex items-center justify-between rounded-xl border border-slate-200 p-4 text-sm"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-slate-900">{c.from_number_masked}</span>
                      {c.is_simulated && (
                        <span className="rounded bg-orange-100 px-2 py-0.5 text-[11px] font-semibold text-orange-800">
                          SIMULATED
                        </span>
                      )}
                    </div>
                    <div className="mt-1 text-xs text-slate-500">
                      State: {c.agent_state} • Intent: {c.current_intent || "detecting"} •{" "}
                      {c.duration_seconds}s
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge status={c.status} />
                    <Link
                      href={`/admin/calls/${c.conversation_id}`}
                      className="text-xs font-semibold text-emerald-700 hover:underline"
                    >
                      Inspect
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Local Development Simulator */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-6">
          <div className="flex items-center justify-between border-b border-slate-100 pb-4">
            <div>
              <span className="inline-flex items-center gap-1 rounded bg-orange-100 px-2 py-0.5 text-[11px] font-bold uppercase text-orange-800">
                <Zap className="h-3 w-3" /> Local Test Simulator (Not a live PSTN call)
              </span>
              <h2 className="mt-1 text-base font-bold text-slate-900">
                Test Voice Agent Conversation Logic
              </h2>
            </div>
          </div>

          {simError && (
            <div className="mt-3 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
              {simError}
            </div>
          )}

          {!convId ? (
            <div className="mt-5 space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-600">
                  Simulated Caller Phone (+260)
                </label>
                <input
                  type="text"
                  value={simPhone}
                  onChange={(e) => setSimPhone(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <button
                type="button"
                disabled={busy}
                onClick={startSimulator}
                className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700"
              >
                <PhoneCall className="h-4 w-4" /> Start Simulated Call
              </button>
            </div>
          ) : (
            <div className="mt-4 flex flex-col gap-3">
              <div className="max-h-80 space-y-2.5 overflow-y-auto rounded-xl border border-slate-200 bg-slate-50 p-3">
                {messages.map((m, idx) => (
                  <div
                    key={idx}
                    className={`rounded-xl p-3 text-sm ${
                      m.role === "user"
                        ? "ml-8 bg-navy-900 text-white"
                        : "mr-8 border border-slate-200 bg-white text-slate-800"
                    }`}
                  >
                    <p>{m.text}</p>
                    {m.tools && m.tools.length > 0 && (
                      <div className="mt-1.5 flex flex-wrap gap-1">
                        {m.tools.map((t, i) => (
                          <span
                            key={i}
                            className="rounded bg-emerald-50 px-1.5 py-0.5 font-mono text-[10px] text-emerald-700"
                          >
                            {t}()
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>

              <form onSubmit={sendTurn} className="flex gap-2">
                <input
                  type="text"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder="Speak as caller (e.g. I want to register a limited company)..."
                  className="flex-1 rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
                <button
                  type="submit"
                  disabled={busy}
                  className="inline-flex items-center gap-1 rounded-xl bg-navy-950 px-4 py-2 text-sm font-semibold text-white"
                >
                  <Send className="h-4 w-4" /> Send
                </button>
                <button
                  type="button"
                  onClick={endSimulator}
                  className="inline-flex items-center gap-1 rounded-xl border border-rose-300 px-3 py-2 text-sm font-semibold text-rose-700"
                >
                  <Square className="h-3.5 w-3.5" /> End
                </button>
              </form>
            </div>
          )}
        </div>
      </div>
    </AdminShell>
  );
}

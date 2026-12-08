"use client";

import React, { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { Save } from "lucide-react";
import { AdminShell } from "@/components/AdminShell";
import { apiFetch } from "@/lib/api";

interface AgentFormValues {
  ai_provider: string;
  ai_model: string;
  greeting: string;
  voice: string;
  tts_provider: string;
  transcription_provider: string;
  language: string;
  max_turns: number;
  escalation_enabled: boolean;
  sms_require_consent: boolean;
  custom_instructions: string;
}

export default function AgentSettingsPage() {
  const { register, handleSubmit, reset } = useForm<AgentFormValues>();
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<AgentFormValues>("/api/v1/admin/settings/agent", { auth: true })
      .then((cfg) => reset(cfg))
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load settings"));
  }, [reset]);

  async function onSubmit(values: AgentFormValues) {
    setSavedMsg(null);
    setError(null);
    try {
      await apiFetch("/api/v1/admin/settings/agent", {
        method: "PUT",
        auth: true,
        body: JSON.stringify({ ...values, max_turns: Number(values.max_turns) }),
      });
      setSavedMsg("AI Agent configuration saved.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Save failed (requires Super Admin)");
    }
  }

  return (
    <AdminShell
      title="AI Agent Configuration"
      subtitle="Configure LLM provider, model, greeting, Twilio Conversation Relay voice, and guardrails"
    >
      <form
        onSubmit={handleSubmit(onSubmit)}
        className="max-w-3xl space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        {savedMsg && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">
            {savedMsg}
          </div>
        )}
        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
            {error}
          </div>
        )}

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600">AI Provider</label>
            <select {...register("ai_provider")} className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm">
              <option value="openai">OpenAI</option>
              <option value="gemini">Google Gemini</option>
              <option value="anthropic">Anthropic Claude</option>
              <option value="openai_compatible">OpenAI-Compatible</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600">Model</label>
            <input {...register("ai_model")} className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600">TTS Provider</label>
            <input {...register("tts_provider")} className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600">Voice</label>
            <input {...register("voice")} className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600">Language</label>
            <input {...register("language")} className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600">Max Turns</label>
            <input type="number" {...register("max_turns")} className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm" />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold uppercase text-slate-600">Welcome Greeting</label>
          <textarea rows={3} {...register("greeting")} className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm" />
        </div>

        <div>
          <label className="block text-xs font-semibold uppercase text-slate-600">Custom Instructions</label>
          <textarea rows={4} {...register("custom_instructions")} className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm" />
        </div>

        <div className="flex flex-wrap gap-6 text-sm">
          <label className="flex items-center gap-2">
            <input type="checkbox" {...register("escalation_enabled")} />
            Enable escalation to support cases
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" {...register("sms_require_consent")} />
            Require explicit SMS consent
          </label>
        </div>

        <button
          type="submit"
          className="inline-flex items-center gap-2 rounded-xl bg-navy-950 px-5 py-2.5 text-sm font-semibold text-white hover:bg-navy-800"
        >
          <Save className="h-4 w-4 text-emerald-400" /> Save Agent Settings
        </button>
      </form>
    </AdminShell>
  );
}

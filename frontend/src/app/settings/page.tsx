"use client";

import React, { useEffect, useState } from "react";
import { KeyRound, Save, Sliders } from "lucide-react";
import { apiFetch, AppSettings } from "@/lib/api";
import { useToast } from "@/components/ToastProvider";

export default function SettingsPage() {
  const { addToast } = useToast();
  const [settings, setSettings] = useState<AppSettings | null>(null);
  const [apiKeyInput, setApiKeyInput] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    apiFetch<AppSettings>("/api/settings").then(setSettings);
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!settings) return;
    setSaving(true);
    try {
      const payload: Record<string, unknown> = {
        mode: settings.mode,
        openai_base_url: settings.openai_base_url,
        openai_model: settings.openai_model,
        openai_embedding_model: settings.openai_embedding_model,
        high_confidence_threshold: Number(settings.high_confidence_threshold),
        medium_confidence_threshold: Number(settings.medium_confidence_threshold),
        auto_escalate_conflicts: settings.auto_escalate_conflicts,
      };
      if (apiKeyInput.trim()) {
        payload.openai_api_key = apiKeyInput.trim();
      }
      const updated = await apiFetch<AppSettings>("/api/settings", {
        method: "PUT",
        body: JSON.stringify(payload),
      });
      setSettings(updated);
      setApiKeyInput("");
      addToast(`Settings saved (${updated.mode === "llm" ? "Live AI Mode" : "Demo Mode"}).`, "success");
    } catch (err: unknown) {
      addToast(err instanceof Error ? err.message : "Failed to save settings", "error");
    } finally {
      setSaving(false);
    }
  };

  if (!settings) {
    return <div className="p-8 text-sm text-[#887985]">Loading settings...</div>;
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-[#302632]">AI &amp; Threshold Settings</h1>
        <p className="text-sm text-[#887985] mt-0.5">
          Switch between Demo Mode (offline) and Live AI Mode, or adjust human-review confidence thresholds.
        </p>
      </div>

      <form onSubmit={handleSave} className="space-y-6">
        <div className="card-surface p-6 space-y-4">
          <div className="flex items-center gap-2">
            <KeyRound className="w-4 h-4 text-[#D978A4]" />
            <h2 className="text-base font-bold text-[#302632]">AI Mode</h2>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <button
              type="button"
              onClick={() => setSettings({ ...settings, mode: "demo" })}
              className={`p-4 rounded-xl border text-left ${
                settings.mode === "demo"
                  ? "border-[#D978A4] bg-[#FFF0F5]"
                  : "border-[#F1E2E9] bg-white"
              }`}
            >
              <div className="text-sm font-bold text-[#302632]">Demo Mode (No API Key)</div>
              <p className="text-xs text-[#887985] mt-1">
                Finds exact supporting quotations offline without calling external servers.
              </p>
            </button>

            <button
              type="button"
              onClick={() => setSettings({ ...settings, mode: "llm" })}
              className={`p-4 rounded-xl border text-left ${
                settings.mode === "llm"
                  ? "border-[#D978A4] bg-[#FFF0F5]"
                  : "border-[#F1E2E9] bg-white"
              }`}
            >
              <div className="text-sm font-bold text-[#302632]">Live AI Mode</div>
              <p className="text-xs text-[#887985] mt-1">
                Uses your OpenAI-compatible API key while still checking every quotation.
              </p>
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 text-xs">
            <div>
              <label className="font-semibold text-[#302632] block mb-1">API Base URL</label>
              <input
                type="text"
                value={settings.openai_base_url}
                onChange={(e) => setSettings({ ...settings, openai_base_url: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-[#F1E2E9]"
              />
            </div>
            <div>
              <label className="font-semibold text-[#302632] block mb-1">Model Name</label>
              <input
                type="text"
                value={settings.openai_model}
                onChange={(e) => setSettings({ ...settings, openai_model: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-[#F1E2E9]"
              />
            </div>
            <div className="sm:col-span-2">
              <label className="font-semibold text-[#302632] block mb-1">
                API Key ({settings.has_api_key ? `Configured: ${settings.api_key_preview}` : "Not configured"})
              </label>
              <input
                type="password"
                value={apiKeyInput}
                onChange={(e) => setApiKeyInput(e.target.value)}
                placeholder="Enter optional OpenAI-compatible key"
                className="w-full px-3 py-2 rounded-xl border border-[#F1E2E9]"
              />
            </div>
          </div>
        </div>

        <div className="card-surface p-6 space-y-4">
          <div className="flex items-center gap-2">
            <Sliders className="w-4 h-4 text-[#D978A4]" />
            <h2 className="text-base font-bold text-[#302632]">Review Thresholds</h2>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div>
              <label className="font-semibold text-[#302632] block mb-1">
                High Confidence Cutoff: {settings.high_confidence_threshold}%
              </label>
              <input
                type="range"
                min={65}
                max={98}
                value={settings.high_confidence_threshold}
                onChange={(e) =>
                  setSettings({ ...settings, high_confidence_threshold: Number(e.target.value) })
                }
                className="w-full accent-[#D978A4]"
              />
            </div>
            <div>
              <label className="font-semibold text-[#302632] block mb-1">
                Medium Confidence Cutoff: {settings.medium_confidence_threshold}%
              </label>
              <input
                type="range"
                min={30}
                max={80}
                value={settings.medium_confidence_threshold}
                onChange={(e) =>
                  setSettings({ ...settings, medium_confidence_threshold: Number(e.target.value) })
                }
                className="w-full accent-[#D978A4]"
              />
            </div>
          </div>

          <label className="flex items-center gap-2 text-xs text-[#302632]">
            <input
              type="checkbox"
              checked={settings.auto_escalate_conflicts}
              onChange={(e) =>
                setSettings({ ...settings, auto_escalate_conflicts: e.target.checked })
              }
              className="accent-[#D978A4]"
            />
            Automatically send conflicting clauses to Human Review
          </label>
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl btn-pink disabled:opacity-50 text-sm font-semibold shadow-sm"
          >
            <Save className="w-4 h-4" />
            {saving ? "Saving..." : "Save Settings"}
          </button>
        </div>
      </form>
    </div>
  );
}

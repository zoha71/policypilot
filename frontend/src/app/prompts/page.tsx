"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ChevronDown, ChevronUp, Edit3, History, Save, X } from "lucide-react";
import { apiFetch, PromptRecord } from "@/lib/api";
import { useToast } from "@/components/ToastProvider";

export default function PromptLibraryPage() {
  const { addToast } = useToast();
  const [prompts, setPrompts] = useState<PromptRecord[]>([]);
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [historyId, setHistoryId] = useState<number | null>(null);
  const [changeNote, setChangeNote] = useState("");
  const [form, setForm] = useState({
    role_block: "",
    context_block: "",
    task_block: "",
    constraints_block: "",
    examples_block: "",
    format_block: "",
  });

  const loadPrompts = async (keepId?: number) => {
    const list = await apiFetch<PromptRecord[]>("/api/prompts");
    setPrompts(list);
    if (!keepId && list.length > 0 && expandedId === null) {
      setExpandedId(list[0].id);
    }
  };

  useEffect(() => {
    loadPrompts();
  }, []);

  const startEdit = (p: PromptRecord) => {
    setExpandedId(p.id);
    setEditingId(p.id);
    setForm({
      role_block: p.role_block,
      context_block: p.context_block,
      task_block: p.task_block,
      constraints_block: p.constraints_block,
      examples_block: p.examples_block,
      format_block: p.format_block,
    });
    setChangeNote("");
  };

  const savePrompt = async (p: PromptRecord) => {
    try {
      const updated = await apiFetch<PromptRecord>(`/api/prompts/${p.id}`, {
        method: "PUT",
        body: JSON.stringify({
          ...form,
          change_note: changeNote || "Updated prompt building blocks",
        }),
      });
      addToast(`Saved "${updated.name}" (v${updated.version}).`, "success");
      setEditingId(null);
      await loadPrompts(p.id);
    } catch (err: unknown) {
      addToast(err instanceof Error ? err.message : "Could not save prompt", "error");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#302632]">Prompt Library</h1>
        <p className="text-sm text-[#887985] mt-0.5">
          Reusable AI prompts structured using the six building blocks: Role, Context, Task, Constraints, Examples, and Format.
        </p>
      </div>

      <div className="space-y-3">
        {prompts.map((p) => {
          const isExpanded = expandedId === p.id;
          const isEditing = editingId === p.id;
          const showHistory = historyId === p.id;

          return (
            <div key={p.id} className="card-surface overflow-hidden">
              {/* Accordion Header */}
              <button
                type="button"
                onClick={() => setExpandedId(isExpanded ? null : p.id)}
                className="w-full px-6 py-4 flex items-center justify-between gap-4 text-left hover:bg-[#FFF7FA]/70"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2.5">
                    <span className="text-sm font-bold text-[#302632]">{p.name}</span>
                    <span className="px-2 py-0.5 rounded-full text-[11px] font-medium bg-[#FFF0F5] text-[#C65F91] border border-[#F8C8DC]">
                      v{p.version}
                    </span>
                  </div>
                  <p className="text-xs text-[#887985] mt-0.5">{p.description}</p>
                </div>
                {isExpanded ? (
                  <ChevronUp className="w-4 h-4 text-[#D978A4] shrink-0" />
                ) : (
                  <ChevronDown className="w-4 h-4 text-[#887985] shrink-0" />
                )}
              </button>

              {/* Expandable Body */}
              {isExpanded && (
                <div className="px-6 pb-6 pt-2 border-t border-[#F1E2E9] space-y-5">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <span className="text-xs text-[#887985]">Last updated: {p.updated_at}</span>
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() => setHistoryId(showHistory ? null : p.id)}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl border border-[#F1E2E9] hover:bg-[#FFF7FA] text-xs font-medium text-[#302632]"
                      >
                        <History className="w-3.5 h-3.5 text-[#D978A4]" />
                        History ({p.versions.length})
                      </button>
                      <Link
                        href="/ask"
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl btn-baby text-xs font-semibold"
                      >
                        Use in Ask PolicyPilot
                      </Link>
                      {!isEditing ? (
                        <button
                          type="button"
                          onClick={() => startEdit(p)}
                          className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl btn-pink text-xs font-semibold"
                        >
                          <Edit3 className="w-3.5 h-3.5" /> Edit Prompt
                        </button>
                      ) : (
                        <button
                          type="button"
                          onClick={() => setEditingId(null)}
                          className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl border border-[#F1E2E9] text-xs font-medium text-[#302632]"
                        >
                          <X className="w-3.5 h-3.5" /> Cancel
                        </button>
                      )}
                    </div>
                  </div>

                  {showHistory && (
                    <div className="p-4 rounded-xl bg-[#FFF7FA] border border-[#F1E2E9] space-y-2">
                      <div className="text-xs font-semibold text-[#302632]">Version History</div>
                      {p.versions.map((ver) => (
                        <div key={ver.id} className="p-2.5 rounded-lg bg-white border border-[#F1E2E9] text-xs flex justify-between gap-3">
                          <div>
                            <strong className="text-[#C65F91]">v{ver.version}</strong> — {ver.change_note}
                          </div>
                          <span className="text-[#887985] shrink-0">{ver.created_at}</span>
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Six Building Blocks */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
                    {[
                      { key: "role_block", label: "Role" },
                      { key: "context_block", label: "Context" },
                      { key: "task_block", label: "Task" },
                      { key: "constraints_block", label: "Constraints" },
                      { key: "examples_block", label: "Examples" },
                      { key: "format_block", label: "Format" },
                    ].map((blk) => (
                      <div key={blk.key} className="p-4 rounded-xl bg-[#FFF7FA] border border-[#F1E2E9] space-y-1.5">
                        <div className="text-xs font-semibold text-[#C65F91]">{blk.label}</div>
                        {isEditing ? (
                          <textarea
                            rows={3}
                            value={(form as Record<string, string>)[blk.key]}
                            onChange={(e) => setForm((prev) => ({ ...prev, [blk.key]: e.target.value }))}
                            className="w-full p-2.5 rounded-xl border border-[#F1E2E9] bg-white text-xs text-[#302632]"
                          />
                        ) : (
                          <p className="text-xs text-[#302632] whitespace-pre-wrap leading-relaxed">
                            {(p as unknown as Record<string, string>)[blk.key]}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>

                  {isEditing && (
                    <div className="p-4 rounded-xl bg-[#FFF0F5] border border-[#F8C8DC] space-y-3">
                      <input
                        type="text"
                        value={changeNote}
                        onChange={(e) => setChangeNote(e.target.value)}
                        placeholder="Short note explaining what changed in this version..."
                        className="w-full px-3 py-2 rounded-xl border border-[#F8C8DC] bg-white text-xs"
                      />
                      <button
                        type="button"
                        onClick={() => savePrompt(p)}
                        className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl btn-pink text-xs font-semibold"
                      >
                        <Save className="w-3.5 h-3.5" /> Save New Version
                      </button>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

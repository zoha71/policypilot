"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Check, Download, Edit3, Search, SearchX, X } from "lucide-react";
import { apiFetch, QARecord } from "@/lib/api";
import { ReviewStatusBadge, VerdictBadge } from "@/components/StatusBadge";
import { useToast } from "@/components/ToastProvider";

function HumanReviewContent() {
  const { addToast } = useToast();
  const searchParams = useSearchParams();
  const initialTab = searchParams.get("tab") === "history" ? "history" : "review";

  const [activeTab, setActiveTab] = useState<"review" | "history">(initialTab);
  const [reviewItems, setReviewItems] = useState<QARecord[]>([]);
  const [historyItems, setHistoryItems] = useState<QARecord[]>([]);
  const [reviewFilter, setReviewFilter] = useState<string>("Pending Review");
  const [historyFilter, setHistoryFilter] = useState<string>("All");
  const [historySearch, setHistorySearch] = useState<string>("");
  const [loading, setLoading] = useState(true);

  const [comments, setComments] = useState<Record<number, string>>({});
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editedText, setEditedText] = useState<string>("");

  const loadReviews = async () => {
    setLoading(true);
    try {
      const list = await apiFetch<QARecord[]>(
        `/api/reviews?status=${encodeURIComponent(reviewFilter)}`
      );
      setReviewItems(list);
    } catch (err: unknown) {
      addToast(err instanceof Error ? err.message : "Could not load reviews", "error");
    } finally {
      setLoading(false);
    }
  };

  const loadHistory = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (historyFilter !== "All") params.set("verdict", historyFilter);
      if (historySearch.trim()) params.set("search", historySearch.trim());
      const list = await apiFetch<QARecord[]>(`/api/qa/logs?${params.toString()}`);
      setHistoryItems(list);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (activeTab === "review") loadReviews();
    else loadHistory();
  }, [activeTab, reviewFilter, historyFilter, historySearch]);

  const handleAction = async (
    qaId: number,
    decision: "Approve Answer" | "Reject Answer" | "Edit Answer" | "Mark as Not Found"
  ) => {
    try {
      await apiFetch(`/api/reviews/${qaId}/action`, {
        method: "POST",
        body: JSON.stringify({
          decision,
          comments: comments[qaId] || "",
          edited_answer: decision === "Edit Answer" ? editedText : undefined,
        }),
      });
      addToast(`Saved decision: ${decision}`, "success");
      setEditingId(null);
      setEditedText("");
      await loadReviews();
    } catch (err: unknown) {
      addToast(err instanceof Error ? err.message : "Action failed", "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#302632]">Human Review</h1>
          <p className="text-sm text-[#887985] mt-0.5">
            Verify uncertain answers before they are accepted, or browse the complete question history.
          </p>
        </div>

        {/* Two Simple Tabs */}
        <div className="flex gap-2">
          <button
            onClick={() => setActiveTab("review")}
            className={`px-4 py-2 rounded-xl text-xs font-semibold border transition-colors ${
              activeTab === "review"
                ? "bg-[#D978A4] text-white border-[#D978A4]"
                : "bg-white text-[#302632] border-[#F1E2E9] hover:bg-[#FFF7FA]"
            }`}
          >
            Questions Needing Review
          </button>
          <button
            onClick={() => setActiveTab("history")}
            className={`px-4 py-2 rounded-xl text-xs font-semibold border transition-colors ${
              activeTab === "history"
                ? "bg-[#D978A4] text-white border-[#D978A4]"
                : "bg-white text-[#302632] border-[#F1E2E9] hover:bg-[#FFF7FA]"
            }`}
          >
            Question History
          </button>
        </div>
      </div>

      {activeTab === "review" ? (
        <div className="space-y-4">
          <div className="flex flex-wrap gap-2">
            {["Pending Review", "Approved", "Edited & Approved", "Rejected", "Marked Not Found", "All"].map(
              (st) => (
                <button
                  key={st}
                  onClick={() => setReviewFilter(st)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-medium border ${
                    reviewFilter === st
                      ? "bg-[#FFF0F5] text-[#C65F91] border-[#F8C8DC]"
                      : "bg-white text-[#887985] border-[#F1E2E9] hover:bg-[#FFF7FA]"
                  }`}
                >
                  {st}
                </button>
              )
            )}
          </div>

          {loading ? (
            <div className="card-surface p-10 text-center text-sm text-[#887985]">Loading review items...</div>
          ) : reviewItems.length === 0 ? (
            <div className="card-surface p-10 text-center text-sm text-[#887985]">
              No questions in &ldquo;{reviewFilter}&rdquo;.
            </div>
          ) : (
            <div className="space-y-4">
              {reviewItems.map((item) => (
                <div key={item.id} className="card-surface p-6 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-[#F1E2E9]">
                    <div className="text-xs text-[#887985]">
                      Source: <strong className="text-[#302632]">{item.doc_name}</strong> · {item.created_at}
                    </div>
                    <ReviewStatusBadge status={item.review_status} />
                  </div>

                  <div>
                    <div className="text-[11px] font-semibold uppercase text-[#887985]">User Question</div>
                    <p className="text-base font-semibold text-[#302632] mt-0.5">{item.question}</p>
                  </div>

                  <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">
                    <strong>Reason for Review:</strong>{" "}
                    {item.verification_notes || "Missing evidence, low confidence, or conflicting details."}
                  </div>

                  <div className="space-y-1">
                    <div className="text-[11px] font-semibold uppercase text-[#887985]">AI Answer</div>
                    <p className="text-sm text-[#302632]">{item.final_answer || item.answer}</p>
                  </div>

                  <div className="p-4 rounded-xl bg-[#FFF0F5] border border-[#F8C8DC] space-y-1">
                    <div className="text-[11px] font-semibold uppercase text-[#C65F91]">
                      Supporting Quote (if available)
                    </div>
                    {item.supporting_quote ? (
                      <p className="text-xs text-[#302632] italic">
                        &ldquo;{item.supporting_quote}&rdquo;{" "}
                        {item.page_number ? `(Page ${item.page_number})` : ""}
                      </p>
                    ) : (
                      <p className="text-xs text-[#887985]">No supporting quotation found.</p>
                    )}
                  </div>

                  {editingId === item.id && (
                    <div className="p-4 rounded-xl bg-[#FFF7FA] border border-[#F8C8DC] space-y-2.5">
                      <label className="text-xs font-semibold text-[#302632] block">
                        Edit Verified Answer
                      </label>
                      <textarea
                        rows={3}
                        value={editedText}
                        onChange={(e) => setEditedText(e.target.value)}
                        className="w-full p-3 rounded-xl border border-[#F1E2E9] bg-white text-sm"
                      />
                      <div className="flex gap-2">
                        <button
                          onClick={() => handleAction(item.id, "Edit Answer")}
                          className="px-4 py-1.5 rounded-xl btn-pink text-xs font-semibold"
                        >
                          Save &amp; Approve
                        </button>
                        <button
                          onClick={() => setEditingId(null)}
                          className="px-4 py-1.5 rounded-xl border border-[#F1E2E9] bg-white text-xs font-medium"
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  )}

                  <div className="pt-2 border-t border-[#F1E2E9] space-y-3">
                    <input
                      type="text"
                      value={comments[item.id] ?? item.reviewer_comments ?? ""}
                      onChange={(e) => setComments((prev) => ({ ...prev, [item.id]: e.target.value }))}
                      placeholder="Optional reviewer note..."
                      className="w-full px-3.5 py-2 rounded-xl border border-[#F1E2E9] text-xs"
                    />
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap gap-2">
                        <button
                          onClick={() => handleAction(item.id, "Approve Answer")}
                          className="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold"
                        >
                          <Check className="w-3.5 h-3.5" /> Approve
                        </button>
                        <button
                          onClick={() => handleAction(item.id, "Reject Answer")}
                          className="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold"
                        >
                          <X className="w-3.5 h-3.5" /> Reject
                        </button>
                        <button
                          onClick={() => {
                            setEditingId(item.id);
                            setEditedText(item.final_answer || item.answer);
                          }}
                          className="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-xl btn-pink text-xs font-semibold"
                        >
                          <Edit3 className="w-3.5 h-3.5" /> Edit Answer
                        </button>
                        <button
                          onClick={() => handleAction(item.id, "Mark as Not Found")}
                          className="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-xl btn-baby text-xs font-semibold"
                        >
                          <SearchX className="w-3.5 h-3.5 text-[#C65F91]" /> Mark as Not Found
                        </button>
                      </div>

                      {item.reviewed_at && (
                        <span className="text-[11px] text-[#887985]">
                          Reviewed: {item.reviewed_at}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      ) : (
        /* TAB 2: Question History */
        <div className="space-y-4">
          <div className="card-surface p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-3">
            <div className="flex flex-wrap gap-1.5">
              {["All", "Correct", "Partly Correct", "Wrong", "Unverifiable", "Pending Review"].map(
                (f) => (
                  <button
                    key={f}
                    onClick={() => setHistoryFilter(f)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-medium border ${
                      historyFilter === f
                        ? "bg-[#FFF0F5] text-[#C65F91] border-[#F8C8DC]"
                        : "bg-white text-[#887985] border-[#F1E2E9]"
                    }`}
                  >
                    {f}
                  </button>
                )
              )}
            </div>
            <div className="flex items-center gap-2">
              <div className="relative">
                <Search className="w-3.5 h-3.5 text-[#887985] absolute left-3 top-2.5" />
                <input
                  type="text"
                  value={historySearch}
                  onChange={(e) => setHistorySearch(e.target.value)}
                  placeholder="Search history..."
                  className="pl-8 pr-3 py-1.5 rounded-xl border border-[#F1E2E9] text-xs w-52"
                />
              </div>
              <a
                href="/api/qa/export-csv"
                download="policypilot_audit_log.csv"
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl btn-pink text-xs font-semibold"
              >
                <Download className="w-3.5 h-3.5" /> Export CSV
              </a>
            </div>
          </div>

          <div className="card-surface overflow-hidden">
            {loading ? (
              <div className="p-10 text-center text-sm text-[#887985]">Loading question history...</div>
            ) : historyItems.length === 0 ? (
              <div className="p-10 text-center text-sm text-[#887985]">No question history found.</div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#FFF7FA] text-[#887985] font-semibold border-b border-[#F1E2E9]">
                    <tr>
                      <th className="px-4 py-3">Question</th>
                      <th className="px-4 py-3">Answer</th>
                      <th className="px-4 py-3">Supporting Quote</th>
                      <th className="px-4 py-3">Verdict</th>
                      <th className="px-4 py-3">Review Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#F1E2E9]">
                    {historyItems.map((row) => (
                      <tr key={row.id} className="align-top hover:bg-[#FFF7FA]/50">
                        <td className="px-4 py-3 font-medium text-[#302632] min-w-[200px]">
                          {row.question}
                        </td>
                        <td className="px-4 py-3 text-[#302632] min-w-[220px]">
                          {row.final_answer || row.answer}
                        </td>
                        <td className="px-4 py-3 text-[#887985] italic min-w-[220px]">
                          {row.supporting_quote ? `"${row.supporting_quote}"` : "—"}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap">
                          <VerdictBadge verdict={row.verdict} />
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap">
                          <ReviewStatusBadge status={row.review_status} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default function HumanReviewPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm text-[#887985]">Loading review center...</div>}>
      <HumanReviewContent />
    </Suspense>
  );
}

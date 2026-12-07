"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { AlertCircle, CheckCircle2, FileText, Quote, Send } from "lucide-react";
import { apiFetch, DocumentRecord, QARecord } from "@/lib/api";
import { useToast } from "@/components/ToastProvider";

const SUGGESTED_QUESTIONS = [
  "How many paid annual privilege leaves are allowed per year?",
  "What is the notice period for a confirmed full-time employee in Grades L1 to L6?",
  "Are employees allowed to work remotely under the hybrid policy?",
  "What is the reimbursement procedure and approval timeline?",
  "What happens if an employee breaches confidentiality?",
  "Who is responsible for data protection (DPO)?",
  "What are the contractor and vendor payment terms?",
  "What is the mandatory employee retirement age?",
  "Can I sue the company and should I sign this contract?",
];

function AskContent() {
  const { addToast } = useToast();
  const searchParams = useSearchParams();
  const initialDocId = searchParams.get("docId");

  const [docs, setDocs] = useState<DocumentRecord[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<number | null>(
    initialDocId ? Number(initialDocId) : null
  );
  const [question, setQuestion] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [messages, setMessages] = useState<QARecord[]>([]);

  useEffect(() => {
    apiFetch<DocumentRecord[]>("/api/documents").then((list) => {
      setDocs(list);
      if (!selectedDocId && list.length > 0) {
        setSelectedDocId(list[0].id);
      }
    });
    apiFetch<QARecord[]>("/api/qa/logs").then((logs) => {
      setMessages(logs.slice(0, 6));
    });
  }, []);

  const submitQuestion = async (qText?: string) => {
    const query = (qText ?? question).trim();
    if (!selectedDocId) {
      addToast("Please upload or choose a document first.", "error");
      return;
    }
    if (query.length < 2) {
      addToast("Please type a question.", "error");
      return;
    }
    setSubmitting(true);
    try {
      const res = await apiFetch<QARecord>("/api/qa/ask", {
        method: "POST",
        body: JSON.stringify({ doc_id: selectedDocId, question: query }),
      });
      setMessages((prev) => [res, ...prev]);
      if (!qText) setQuestion("");
      if (res.review_status === "Pending Review") {
        addToast("Uncertain or missing answer sent to Human Review.", "info");
      }
    } catch (err: unknown) {
      addToast(err instanceof Error ? err.message : "Could not answer question", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const getFriendlyStatus = (item: QARecord) => {
    if (item.answer === "Not found in document.") {
      return { text: "Not Found in Document (Sent for Review)", tone: "bg-amber-50 text-amber-800 border-amber-200", ok: false };
    }
    if (item.review_status === "Pending Review") {
      return { text: "Needs Human Review", tone: "bg-amber-50 text-amber-800 border-amber-200", ok: false };
    }
    if (item.verdict === "Correct") {
      return { text: "Correctly Supported", tone: "bg-emerald-50 text-emerald-700 border-emerald-200", ok: true };
    }
    return { text: item.verification_status, tone: "bg-[#FFF0F5] text-[#C65F91] border-[#F8C8DC]", ok: false };
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Header + Document Dropdown */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#302632]">Ask PolicyPilot</h1>
          <p className="text-sm text-[#887985] mt-0.5">
            Ask a question about your policy document. Every answer shows its exact supporting quotation.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <label className="text-xs font-medium text-[#887985]">Document:</label>
          <select
            value={selectedDocId ?? ""}
            onChange={(e) => setSelectedDocId(Number(e.target.value))}
            className="px-3 py-2 rounded-xl border border-[#F1E2E9] bg-white text-sm text-[#302632] focus:outline-none focus:border-[#D978A4]"
          >
            {docs.map((d) => (
              <option key={d.id} value={d.id}>
                {d.original_name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Chat Input & Suggested Questions */}
      <div className="card-surface p-5 space-y-4">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            submitQuestion();
          }}
          className="flex flex-col sm:flex-row gap-3"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a question about your policy (e.g., How many paid leaves are allowed annually?)"
            className="flex-1 px-4 py-3 rounded-xl border border-[#F1E2E9] bg-[#FFF7FA]/40 text-sm text-[#302632] focus:outline-none focus:border-[#D978A4]"
          />
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl btn-pink disabled:opacity-50 text-sm font-semibold shadow-sm shrink-0"
          >
            <Send className="w-4 h-4" />
            {submitting ? "Finding Answer..." : "Send"}
          </button>
        </form>

        <div className="space-y-2">
          <div className="text-xs font-medium text-[#887985]">Suggested Example Questions:</div>
          <div className="flex flex-wrap gap-2">
            {SUGGESTED_QUESTIONS.map((sq) => (
              <button
                key={sq}
                type="button"
                disabled={submitting}
                onClick={() => submitQuestion(sq)}
                className="text-left px-3 py-1.5 rounded-full bg-[#FFF7FA] hover:bg-[#FFF0F5] border border-[#F1E2E9] hover:border-[#F8C8DC] text-xs text-[#302632] transition-colors"
              >
                {sq}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Conversation Area (Clean Answer Cards) */}
      <div className="space-y-4">
        {messages.length === 0 ? (
          <div className="card-surface p-10 text-center text-sm text-[#887985]">
            Ask a question above to see verified answers with exact supporting quotations.
          </div>
        ) : (
          messages.map((item) => {
            const st = getFriendlyStatus(item);
            return (
              <div key={item.id} className="card-surface p-6 space-y-4">
                {/* 1. Question */}
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="text-[11px] font-semibold uppercase tracking-wide text-[#887985]">
                      Question
                    </div>
                    <h3 className="text-base font-semibold text-[#302632] mt-0.5">{item.question}</h3>
                  </div>
                  <span
                    className={`shrink-0 inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-medium border ${st.tone}`}
                  >
                    {st.ok ? <CheckCircle2 className="w-3.5 h-3.5" /> : <AlertCircle className="w-3.5 h-3.5" />}
                    {st.text}
                  </span>
                </div>

                {/* 2. AI Answer */}
                <div className="space-y-1">
                  <div className="text-[11px] font-semibold uppercase tracking-wide text-[#887985]">
                    AI Answer
                  </div>
                  <p className="text-sm text-[#302632] leading-relaxed">
                    {item.final_answer || item.answer}
                  </p>
                </div>

                {/* 3. Exact Supporting Quotation (directly below the AI Answer) */}
                <div className="p-4 rounded-xl bg-[#FFF0F5] border border-[#F8C8DC] space-y-1.5">
                  <div className="text-[11px] font-semibold uppercase tracking-wide text-[#C65F91] flex items-center gap-1.5">
                    <Quote className="w-3.5 h-3.5" /> Supporting Evidence
                  </div>
                  {item.evidence && item.evidence.length > 0 ? (
                    <div className="space-y-2">
                      {item.evidence.map((ev, i) => (
                        <p key={i} className="text-sm text-[#302632] italic leading-relaxed">
                          &ldquo;{ev.quote}&rdquo;
                        </p>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs text-[#887985]">
                      No supporting quotation was found in this document.
                    </p>
                  )}
                </div>

                {/* 4-7. Source Document, Page Number, Confidence Score, Review Link */}
                <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-[#F1E2E9] text-xs text-[#887985]">
                  <div className="flex flex-wrap items-center gap-4">
                    <span className="inline-flex items-center gap-1.5 text-[#302632] font-medium">
                      <FileText className="w-3.5 h-3.5 text-[#D978A4]" />
                      {item.doc_name}
                      {item.page_number ? ` — Page ${item.page_number}` : ""}
                    </span>
                    <span>
                      Confidence Score: <strong className="text-[#302632]">{item.confidence}%</strong>
                    </span>
                  </div>

                  <div className="flex items-center gap-3">
                    {item.supporting_quote && (
                      <Link
                        href={`/documents?docId=${item.doc_id}&page=${item.page_number || 1}&highlight=${encodeURIComponent(
                          item.supporting_quote.slice(0, 60)
                        )}`}
                        className="text-xs font-semibold text-[#D978A4] hover:text-[#C65F91]"
                      >
                        View in Document →
                      </Link>
                    )}
                    {item.review_status === "Pending Review" && (
                      <Link
                        href="/reviews"
                        className="px-3 py-1 rounded-lg btn-baby text-xs font-semibold"
                      >
                        Sent to Human Review
                      </Link>
                    )}
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}

export default function AskPolicyPilotPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm text-[#887985]">Loading chat...</div>}>
      <AskContent />
    </Suspense>
  );
}

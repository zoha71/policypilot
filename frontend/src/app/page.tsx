"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  CheckSquare,
  FileText,
  MessageCircleQuestion,
  Scale,
  Upload,
} from "lucide-react";
import { apiFetch, DocumentRecord, QARecord } from "@/lib/api";
import { ReviewStatusBadge } from "@/components/StatusBadge";

interface DashboardPayload {
  summary: {
    total_documents: number;
    clauses_identified: number;
    questions_answered: number;
    pending_human_reviews: number;
  };
  recent_documents: DocumentRecord[];
  recent_questions: QARecord[];
  pending_reviews: QARecord[];
}

export default function DashboardPage() {
  const [data, setData] = useState<DashboardPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    apiFetch<DashboardPayload>("/api/dashboard")
      .then(setData)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-10 w-72 bg-[#FFF7FA] rounded-xl" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((n) => (
            <div key={n} className="h-24 card-surface" />
          ))}
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="card-surface p-6 text-rose-700 bg-rose-50 border-rose-200 text-sm">
        Could not load dashboard: {error || "Unknown error"}
      </div>
    );
  }

  const cards = [
    { label: "Uploaded Documents", value: data.summary.total_documents, icon: FileText },
    { label: "Clauses Identified", value: data.summary.clauses_identified, icon: Scale },
    { label: "Questions Answered", value: data.summary.questions_answered, icon: MessageCircleQuestion },
    { label: "Pending Human Reviews", value: data.summary.pending_human_reviews, icon: CheckSquare },
  ];

  const friendlyStatus = (q: QARecord) => {
    if (q.review_status === "Pending Review") return "Needs Human Review";
    if (q.verdict === "Correct" || q.verification_status === "Verified") return "Correctly Supported";
    return q.verification_status;
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="space-y-1.5">
        <h1 className="text-2xl sm:text-3xl font-bold text-[#302632]">Welcome to PolicyPilot</h1>
        <p className="text-sm text-[#887985]">
          Your AI assistant for understanding policy documents with verified answers.
        </p>
      </div>

      {/* Four Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <div key={c.label} className="card-surface p-5 flex items-center justify-between">
              <div>
                <div className="text-xs font-medium text-[#887985]">{c.label}</div>
                <div className="text-2xl font-bold text-[#302632] mt-1">{c.value}</div>
              </div>
              <div className="w-10 h-10 rounded-xl bg-[#FFF0F5] border border-[#F8C8DC] flex items-center justify-center">
                <Icon className="w-5 h-5 text-[#D978A4]" />
              </div>
            </div>
          );
        })}
      </div>

      {/* Three Simple Quick-Action Buttons */}
      <div className="flex flex-wrap gap-3">
        <Link
          href="/documents"
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl btn-pink text-sm font-semibold shadow-sm"
        >
          <Upload className="w-4 h-4" />
          Upload Document
        </Link>
        <Link
          href="/ask"
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl btn-baby text-sm font-semibold"
        >
          <MessageCircleQuestion className="w-4 h-4 text-[#C65F91]" />
          Ask a Question
        </Link>
        <Link
          href="/reviews"
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-white border border-[#F1E2E9] hover:bg-[#FFF7FA] text-[#302632] text-sm font-semibold"
        >
          <CheckSquare className="w-4 h-4 text-[#D978A4]" />
          Review Pending Answers
        </Link>
      </div>

      {/* A. Recent Documents & B. Recent Questions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-[#302632]">Recent Documents</h2>
            <Link href="/documents" className="text-xs font-semibold text-[#D978A4] hover:text-[#C65F91]">
              View all →
            </Link>
          </div>
          {data.recent_documents.length === 0 ? (
            <p className="text-sm text-[#887985]">No documents uploaded yet.</p>
          ) : (
            <div className="divide-y divide-[#F1E2E9]">
              {data.recent_documents.map((doc) => (
                <div key={doc.id} className="py-3 flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <Link
                      href={`/documents?docId=${doc.id}`}
                      className="text-sm font-medium text-[#302632] hover:text-[#C65F91] truncate block"
                    >
                      {doc.original_name}
                    </Link>
                    <div className="text-xs text-[#887985] mt-0.5">{doc.uploaded_at}</div>
                  </div>
                  <span className="shrink-0 px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
                    {doc.status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card-surface p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-[#302632]">Recent Questions</h2>
            <Link href="/reviews?tab=history" className="text-xs font-semibold text-[#D978A4] hover:text-[#C65F91]">
              Question History →
            </Link>
          </div>
          {data.recent_questions.length === 0 ? (
            <p className="text-sm text-[#887985]">No questions asked yet.</p>
          ) : (
            <div className="divide-y divide-[#F1E2E9]">
              {data.recent_questions.slice(0, 4).map((q) => (
                <div key={q.id} className="py-3 space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-medium text-[#302632] line-clamp-1">{q.question}</p>
                    <span className="shrink-0 text-[11px] font-medium px-2.5 py-0.5 rounded-full bg-[#FFF0F5] text-[#C65F91] border border-[#F8C8DC]">
                      {friendlyStatus(q)}
                    </span>
                  </div>
                  <p className="text-xs text-[#887985] line-clamp-1">{q.answer}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* C. Pending Human Reviews */}
      <div className="card-surface p-6 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-[#302632]">Pending Human Reviews</h2>
            <p className="text-xs text-[#887985]">
              Questions with missing evidence, low confidence, or conflicting policy details
            </p>
          </div>
          <Link href="/reviews" className="text-xs font-semibold text-[#D978A4] hover:text-[#C65F91]">
            Open Review Queue →
          </Link>
        </div>

        {data.pending_reviews.length === 0 ? (
          <p className="text-sm text-[#887985] py-3">No questions are waiting for human review.</p>
        ) : (
          <div className="divide-y divide-[#F1E2E9]">
            {data.pending_reviews.map((rev) => (
              <div key={rev.id} className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div className="space-y-0.5">
                  <p className="text-sm font-medium text-[#302632]">{rev.question}</p>
                  <p className="text-xs text-[#887985]">{rev.doc_name}</p>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <ReviewStatusBadge status={rev.review_status} />
                  <Link
                    href="/reviews"
                    className="px-3 py-1 rounded-lg btn-baby text-xs font-semibold"
                  >
                    Review
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

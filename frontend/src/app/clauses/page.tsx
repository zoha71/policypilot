"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Search } from "lucide-react";
import { apiFetch, ClauseRecord, DocumentRecord } from "@/lib/api";
import { RiskBadge } from "@/components/StatusBadge";

const PRIMARY_CATEGORIES = [
  "All",
  "Payment Clauses",
  "Termination Clauses",
  "Liability Clauses",
  "Other Clauses",
];

const IMPORTANT_SET = new Set([
  "Payment Clauses",
  "Termination Clauses",
  "Liability Clauses",
]);

export default function ClauseExplorerPage() {
  const [docs, setDocs] = useState<DocumentRecord[]>([]);
  const [allClauses, setAllClauses] = useState<ClauseRecord[]>([]);
  const [docFilter, setDocFilter] = useState<string>("All");
  const [categoryTab, setCategoryTab] = useState<string>("All");
  const [search, setSearch] = useState<string>("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch<DocumentRecord[]>("/api/documents").then(setDocs);
  }, []);

  useEffect(() => {
    setLoading(true);
    const params = new URLSearchParams();
    if (docFilter !== "All") params.set("doc_id", docFilter);
    if (search.trim()) params.set("search", search.trim());

    apiFetch<ClauseRecord[]>(`/api/clauses?${params.toString()}`)
      .then(setAllClauses)
      .finally(() => setLoading(false));
  }, [docFilter, search]);

  const filteredClauses = allClauses.filter((cl) => {
    if (categoryTab === "All") return true;
    if (categoryTab === "Other Clauses") return !IMPORTANT_SET.has(cl.category);
    return cl.category === categoryTab;
  });

  const countFor = (tab: string) => {
    if (tab === "All") return allClauses.length;
    if (tab === "Other Clauses") return allClauses.filter((c) => !IMPORTANT_SET.has(c.category)).length;
    return allClauses.filter((c) => c.category === tab).length;
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#302632]">Clause Explorer</h1>
        <p className="text-sm text-[#887985] mt-0.5">
          Browse extracted payment, termination, liability, and other important clauses from your documents.
        </p>
      </div>

      {/* Category Filter Pills */}
      <div className="flex flex-wrap gap-2">
        {PRIMARY_CATEGORIES.map((tab) => (
          <button
            key={tab}
            onClick={() => setCategoryTab(tab)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold border transition-colors ${
              categoryTab === tab
                ? "bg-[#D978A4] text-white border-[#D978A4]"
                : "bg-white text-[#302632] border-[#F1E2E9] hover:bg-[#FFF7FA]"
            }`}
          >
            {tab} ({countFor(tab)})
          </button>
        ))}
      </div>

      {/* Simple Search & Document Filter */}
      <div className="card-surface p-4 flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-[#887985] absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search clauses by keyword or title..."
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-[#F1E2E9] text-sm focus:outline-none focus:border-[#D978A4]"
          />
        </div>
        <select
          value={docFilter}
          onChange={(e) => setDocFilter(e.target.value)}
          className="px-3 py-2 rounded-xl border border-[#F1E2E9] bg-white text-sm text-[#302632]"
        >
          <option value="All">All Documents</option>
          {docs.map((d) => (
            <option key={d.id} value={d.id}>
              {d.original_name}
            </option>
          ))}
        </select>
      </div>

      {/* Clause List */}
      {loading ? (
        <div className="card-surface p-10 text-center text-sm text-[#887985]">Loading clauses...</div>
      ) : filteredClauses.length === 0 ? (
        <div className="card-surface p-10 text-center text-sm text-[#887985]">
          No clauses found matching your search.
        </div>
      ) : (
        <div className="space-y-3">
          {filteredClauses.map((cl) => (
            <div key={cl.id} className="card-surface p-5 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-bold text-[#302632]">{cl.title}</h3>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-[#FFF0F5] text-[#C65F91] border border-[#F8C8DC]">
                    {cl.category}
                  </span>
                  <RiskBadge risk={cl.risk_level} />
                  <span className="text-xs text-[#887985]">
                    {cl.page_number ? `Page ${cl.page_number}` : "Page N/A"}
                  </span>
                </div>
              </div>

              <p className="text-sm text-[#302632] leading-relaxed">{cl.original_text}</p>

              <div className="flex items-center justify-between pt-1 text-xs text-[#887985]">
                <span>{cl.doc_name}</span>
                <Link
                  href={`/documents?docId=${cl.doc_id}&page=${cl.page_number || 1}&highlight=${encodeURIComponent(
                    cl.title
                  )}`}
                  className="font-semibold text-[#D978A4] hover:text-[#C65F91]"
                >
                  Open in Document →
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

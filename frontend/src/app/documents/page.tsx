"use client";

import React, { Suspense, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import {
  CheckCircle2,
  Eye,
  FileText,
  MessageCircleQuestion,
  Search,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { apiFetch, ClauseRecord, DocumentRecord, PageContent } from "@/lib/api";
import { RiskBadge } from "@/components/StatusBadge";
import { useToast } from "@/components/ToastProvider";

function DocumentsContent() {
  const { addToast } = useToast();
  const searchParams = useSearchParams();
  const initialDocId = searchParams.get("docId");
  const initialPage = searchParams.get("page");
  const initialHighlight = searchParams.get("highlight") || "";

  const [docs, setDocs] = useState<DocumentRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<DocumentRecord | null>(null);

  const [selectedDocId, setSelectedDocId] = useState<number | null>(
    initialDocId ? Number(initialDocId) : null
  );
  const [activeDoc, setActiveDoc] = useState<DocumentRecord | null>(null);
  const [pages, setPages] = useState<PageContent[]>([]);
  const [clauses, setClauses] = useState<ClauseRecord[]>([]);
  const [selectedPageIdx, setSelectedPageIdx] = useState<number>(0);
  const [highlightText, setHighlightText] = useState<string>(initialHighlight);
  const [viewerTab, setViewerTab] = useState<"text" | "clauses">("text");
  const [loadingDetail, setLoadingDetail] = useState(false);

  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const loadDocs = async () => {
    setLoading(true);
    try {
      const list = await apiFetch<DocumentRecord[]>("/api/documents");
      setDocs(list);
      if (!selectedDocId && list.length > 0) {
        setSelectedDocId(list[0].id);
      }
    } catch (err: unknown) {
      addToast(err instanceof Error ? err.message : "Could not load documents", "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDocs();
  }, []);

  useEffect(() => {
    if (!selectedDocId) return;
    setLoadingDetail(true);
    apiFetch<{ document: DocumentRecord; pages: PageContent[]; clauses: ClauseRecord[] }>(
      `/api/documents/${selectedDocId}`
    )
      .then((res) => {
        setActiveDoc(res.document);
        setPages(res.pages);
        setClauses(res.clauses);
        if (initialPage) {
          const idx = res.pages.findIndex((p) => String(p.page) === initialPage);
          setSelectedPageIdx(idx >= 0 ? idx : 0);
        } else {
          setSelectedPageIdx(0);
        }
      })
      .finally(() => setLoadingDetail(false));
  }, [selectedDocId, initialPage]);

  const handleUpload = async (file: File) => {
    const ext = file.name.split(".").pop()?.toLowerCase() || "";
    if (!["pdf", "docx", "txt"].includes(ext)) {
      addToast("Please upload a PDF, DOCX, or TXT file.", "error");
      return;
    }
    if (file.size > 25 * 1024 * 1024) {
      addToast("File must be smaller than 25 MB.", "error");
      return;
    }

    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const uploaded = await apiFetch<DocumentRecord>("/api/documents/upload", {
        method: "POST",
        body: formData,
      });
      addToast(
        `Uploaded "${uploaded.original_name}" (${uploaded.clause_count} clauses found).`,
        "success"
      );
      await loadDocs();
      setSelectedDocId(uploaded.id);
    } catch (err: unknown) {
      addToast(err instanceof Error ? err.message : "Upload failed", "error");
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const confirmDelete = async () => {
    if (!deleteTarget) return;
    try {
      await apiFetch(`/api/documents/${deleteTarget.id}`, { method: "DELETE" });
      addToast(`Deleted "${deleteTarget.original_name}".`, "success");
      const deletedId = deleteTarget.id;
      setDeleteTarget(null);
      const list = await apiFetch<DocumentRecord[]>("/api/documents");
      setDocs(list);
      if (selectedDocId === deletedId) {
        setSelectedDocId(list[0]?.id ?? null);
      }
    } catch (err: unknown) {
      addToast(err instanceof Error ? err.message : "Delete failed", "error");
    }
  };

  const renderHighlighted = (text: string, query: string) => {
    const clean = query.trim();
    if (!clean || clean.length < 3) return text;
    const escaped = clean.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const parts = text.split(new RegExp(`(${escaped})`, "gi"));
    return parts.map((part, idx) =>
      part.toLowerCase() === clean.toLowerCase() ? (
        <mark key={idx} className="bg-[#F8C8DC] text-[#302632] px-1 rounded font-medium">
          {part}
        </mark>
      ) : (
        <React.Fragment key={idx}>{part}</React.Fragment>
      )
    );
  };

  const currentPage = pages[selectedPageIdx] || null;

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-[#302632]">Documents</h1>
        <p className="text-sm text-[#887985] mt-0.5">
          Upload policy or contract documents, read extracted text, and inspect identified clauses.
        </p>
      </div>

      {/* Simple 4-Step Workflow Diagram */}
      <div className="soft-panel p-4">
        <div className="text-xs font-semibold text-[#887985] mb-3">How PolicyPilot Works</div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
          {[
            "1. Upload and extract document.",
            "2. Segment document and identify important clauses.",
            "3. Answer questions using exact quotations.",
            "4. Verify answers and send uncertain cases to human reviewers.",
          ].map((step) => (
            <div key={step} className="bg-white rounded-xl border border-[#F1E2E9] p-3 text-[#302632] font-medium">
              {step}
            </div>
          ))}
        </div>
      </div>

      {/* Drag-and-Drop Upload Area */}
      <div
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          const f = e.dataTransfer.files?.[0];
          if (f) handleUpload(f);
        }}
        className="card-surface p-8 border-2 border-dashed border-[#F8C8DC] bg-[#FFF7FA] text-center"
      >
        <div className="w-12 h-12 rounded-2xl bg-[#FFF0F5] border border-[#F8C8DC] text-[#D978A4] flex items-center justify-center mx-auto mb-3">
          <UploadCloud className="w-6 h-6" />
        </div>
        <h2 className="text-base font-semibold text-[#302632]">
          {uploading ? "Reading and organizing document..." : "Drop a policy document here"}
        </h2>
        <p className="text-xs text-[#887985] mt-1">Supports PDF, DOCX, and TXT files (up to 25 MB).</p>
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.docx,.txt"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) handleUpload(f);
          }}
        />
        <button
          disabled={uploading}
          onClick={() => fileInputRef.current?.click()}
          className="mt-4 px-5 py-2.5 rounded-xl btn-pink disabled:opacity-50 text-sm font-semibold shadow-sm"
        >
          {uploading ? "Processing..." : "Choose File"}
        </button>
      </div>

      {/* Uploaded Documents List */}
      <div className="card-surface overflow-hidden">
        <div className="px-6 py-4 border-b border-[#F1E2E9]">
          <h2 className="text-base font-semibold text-[#302632]">Uploaded Documents ({docs.length})</h2>
        </div>

        {loading ? (
          <div className="p-8 text-center text-sm text-[#887985]">Loading documents...</div>
        ) : docs.length === 0 ? (
          <div className="p-8 text-center text-sm text-[#887985]">No documents uploaded yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-[#FFF7FA] text-xs font-semibold text-[#887985] border-b border-[#F1E2E9]">
                <tr>
                  <th className="px-6 py-3">Document Name</th>
                  <th className="px-4 py-3">Upload Date</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Pages / Clauses</th>
                  <th className="px-6 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F1E2E9]">
                {docs.map((doc) => (
                  <tr
                    key={doc.id}
                    className={selectedDocId === doc.id ? "bg-[#FFF7FA]" : "hover:bg-[#FFF7FA]/60"}
                  >
                    <td className="px-6 py-3.5">
                      <div className="flex items-center gap-2.5">
                        <FileText className="w-4 h-4 text-[#D978A4] shrink-0" />
                        <div>
                          <div className="font-medium text-[#302632]">{doc.original_name}</div>
                          {doc.is_sample === 1 && (
                            <span className="text-[11px] text-[#C65F91]">Sample 30-page IT policy</span>
                          )}
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3.5 text-xs text-[#887985]">{doc.uploaded_at}</td>
                    <td className="px-4 py-3.5">
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
                        <CheckCircle2 className="w-3 h-3" /> {doc.status}
                      </span>
                    </td>
                    <td className="px-4 py-3.5 text-xs text-[#302632]">
                      {doc.page_count > 0 ? `${doc.page_count} pages` : doc.file_type} · {doc.clause_count} clauses
                    </td>
                    <td className="px-6 py-3.5">
                      <div className="flex items-center justify-end gap-2">
                        <button
                          onClick={() => setSelectedDocId(doc.id)}
                          className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg btn-baby text-xs font-semibold"
                        >
                          <Eye className="w-3.5 h-3.5 text-[#C65F91]" /> View
                        </button>
                        <Link
                          href={`/ask?docId=${doc.id}`}
                          className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg btn-pink text-xs font-semibold"
                        >
                          <MessageCircleQuestion className="w-3.5 h-3.5" /> Ask
                        </Link>
                        <button
                          onClick={() => setDeleteTarget(doc)}
                          className="p-1.5 rounded-lg text-[#887985] hover:text-rose-600 hover:bg-rose-50"
                          title="Delete document"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Extracted Document Text & Clauses Viewer */}
      {activeDoc && (
        <div className="card-surface p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-[#F1E2E9]">
            <div>
              <h2 className="text-base font-bold text-[#302632]">{activeDoc.original_name}</h2>
              <p className="text-xs text-[#887985]">
                {activeDoc.page_count > 0 ? `${activeDoc.page_count} pages` : activeDoc.file_type} ·{" "}
                {clauses.length} clauses extracted
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setViewerTab("text")}
                className={`px-4 py-1.5 rounded-xl text-xs font-semibold border ${
                  viewerTab === "text"
                    ? "bg-[#FFF0F5] text-[#C65F91] border-[#F8C8DC]"
                    : "bg-white text-[#887985] border-[#F1E2E9]"
                }`}
              >
                Extracted Text
              </button>
              <button
                onClick={() => setViewerTab("clauses")}
                className={`px-4 py-1.5 rounded-xl text-xs font-semibold border ${
                  viewerTab === "clauses"
                    ? "bg-[#FFF0F5] text-[#C65F91] border-[#F8C8DC]"
                    : "bg-white text-[#887985] border-[#F1E2E9]"
                }`}
              >
                Extracted Clauses ({clauses.length})
              </button>
            </div>
          </div>

          {loadingDetail ? (
            <div className="py-8 text-center text-sm text-[#887985]">Loading document contents...</div>
          ) : viewerTab === "text" ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                {pages.length > 1 ? (
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-xs font-medium text-[#887985] mr-1">Page:</span>
                    {pages.map((p, idx) => (
                      <button
                        key={idx}
                        onClick={() => setSelectedPageIdx(idx)}
                        className={`px-2.5 py-1 rounded-lg text-xs font-medium border ${
                          idx === selectedPageIdx
                            ? "bg-[#D978A4] text-white border-[#D978A4]"
                            : "bg-white text-[#302632] border-[#F1E2E9] hover:bg-[#FFF7FA]"
                        }`}
                      >
                        {p.page ?? idx + 1}
                      </button>
                    ))}
                  </div>
                ) : (
                  <span className="text-xs text-[#887985]">Full extracted text</span>
                )}

                <div className="relative">
                  <Search className="w-3.5 h-3.5 text-[#887985] absolute left-3 top-2.5" />
                  <input
                    type="text"
                    value={highlightText}
                    onChange={(e) => setHighlightText(e.target.value)}
                    placeholder="Find text in document..."
                    className="pl-8 pr-3 py-1.5 rounded-xl border border-[#F1E2E9] text-xs w-60 focus:outline-none focus:border-[#D978A4]"
                  />
                </div>
              </div>

              <div className="p-5 rounded-xl bg-[#FFF7FA] border border-[#F1E2E9] text-sm leading-relaxed text-[#302632] whitespace-pre-wrap max-h-[480px] overflow-y-auto">
                {currentPage ? renderHighlighted(currentPage.text, highlightText) : "No extracted text."}
              </div>
            </div>
          ) : (
            <div className="space-y-3 max-h-[520px] overflow-y-auto pr-1">
              {clauses.map((cl) => (
                <div key={cl.id} className="p-4 rounded-xl border border-[#F1E2E9] bg-[#FFF7FA]/50 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-semibold text-sm text-[#302632]">{cl.title}</div>
                    <div className="flex items-center gap-2">
                      <span className="px-2.5 py-0.5 rounded-full text-xs bg-[#FFF0F5] text-[#C65F91] border border-[#F8C8DC]">
                        {cl.category}
                      </span>
                      <RiskBadge risk={cl.risk_level} />
                      <span className="text-xs text-[#887985]">
                        {cl.page_number ? `Page ${cl.page_number}` : "Page N/A"}
                      </span>
                    </div>
                  </div>
                  <p className="text-xs text-[#302632] leading-relaxed">{cl.original_text}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Confirmation Modal */}
      {deleteTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#302632]/30 p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-[#F1E2E9] space-y-4">
            <h3 className="text-lg font-bold text-[#302632]">Delete Document?</h3>
            <p className="text-sm text-[#887985]">
              Are you sure you want to delete <strong className="text-[#302632]">{deleteTarget.original_name}</strong>?
              All extracted clauses and question records for this document will also be removed.
            </p>
            <div className="flex justify-end gap-2.5">
              <button
                onClick={() => setDeleteTarget(null)}
                className="px-4 py-2 rounded-xl border border-[#F1E2E9] text-sm font-medium text-[#302632] hover:bg-[#FFF7FA]"
              >
                Cancel
              </button>
              <button
                onClick={confirmDelete}
                className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-sm font-semibold"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function DocumentsPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm text-[#887985]">Loading documents...</div>}>
      <DocumentsContent />
    </Suspense>
  );
}

"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  CheckCircle2,
  Download,
  Play,
  Plus,
  Repeat,
  ShieldAlert,
  Trash2,
  XCircle,
} from "lucide-react";
import {
  apiFetch,
  AppSettings,
  DocumentRecord,
  ReliabilityBatch,
  TestCaseRecord,
  TestRunRecord,
} from "@/lib/api";
import { VerdictBadge } from "@/components/StatusBadge";
import { useToast } from "@/components/ToastProvider";

type TabId = "testing" | "comparison" | "responsible" | "improvements" | "report";

interface ToolComp {
  id: number;
  tool_name: string;
  accuracy: string;
  context_window: string;
  speed: string;
  cost: string;
  privacy: string;
  integration: string;
  strengths: string;
  weaknesses: string;
}

interface ManualEntry {
  id: number;
  tool_name: string;
  question: string;
  observed_answer: string;
  cited_quote: string;
  verdict: string;
  latency_ms: number | null;
}

interface RaiCheck {
  id: number;
  dimension: string;
  title: string;
  status: "Pass" | "Needs Attention" | "Fail" | "Pending";
  criteria: string;
  notes: string;
  mitigation: string;
}

interface ImprovementRecord {
  id: number;
  iteration_number: number;
  title: string;
  previous_version: string;
  changed_feature: string;
  new_version: string;
  time_without_ai_sec: number | null;
  time_with_ai_sec: number | null;
  quality_before: number | null;
  quality_after: number | null;
  measured_results: string;
  what_improved: string;
  remaining_limitations: string;
}

interface ReportSummary {
  stats: {
    documents: number;
    clauses: number;
    qa_logs: number;
    pending_reviews: number;
    tool_entries_count: number;
  };
  latest_test_run: {
    run_mode: string;
    total_cases: number;
    passed_cases: number;
    accuracy: number;
    hallucination_rate: number;
  } | null;
  latest_reliability: {
    batch_id: string;
    runs: number;
    unique_answers: number;
    avg_ms: number;
  } | null;
}

const TABS: { id: TabId; label: string }[] = [
  { id: "testing", label: "Testing & Evaluation" },
  { id: "comparison", label: "Tool Comparison" },
  { id: "responsible", label: "Responsible AI" },
  { id: "improvements", label: "Improvement Log" },
  { id: "report", label: "Case Study Report" },
];

function TestingReportsContent() {
  const { addToast } = useToast();
  const searchParams = useSearchParams();
  const qTab = searchParams.get("tab") as TabId | null;

  const [activeTab, setActiveTab] = useState<TabId>(
    qTab && TABS.some((t) => t.id === qTab) ? qTab : "testing"
  );

  // Tab 1: Testing & Evaluation
  const [docs, setDocs] = useState<DocumentRecord[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<number | null>(null);
  const [settings, setSettings] = useState<AppSettings | null>(null);
  const [cases, setCases] = useState<TestCaseRecord[]>([]);
  const [runs, setRuns] = useState<TestRunRecord[]>([]);
  const [relBatches, setRelBatches] = useState<ReliabilityBatch[]>([]);
  const [runningSuite, setRunningSuite] = useState(false);
  const [runningRel, setRunningRel] = useState(false);
  const [relQuestion, setRelQuestion] = useState(
    "What is the notice period for a confirmed full-time employee in Grades L1 to L6?"
  );

  // Tab 2: Tool Comparison
  const [tools, setTools] = useState<ToolComp[]>([]);
  const [manualEntries, setManualEntries] = useState<ManualEntry[]>([]);
  const [toolForm, setToolForm] = useState({
    tool_name: "ChatGPT (General Chat Tool)",
    question: "",
    observed_answer: "",
    cited_quote: "",
    verdict: "Correct" as "Correct" | "Partly Correct" | "Wrong" | "Unverifiable",
    latency_ms: "",
  });

  // Tab 3: Responsible AI
  const [raiChecks, setRaiChecks] = useState<RaiCheck[]>([]);
  const [raiRec, setRaiRec] = useState("GO");
  const [raiDrafts, setRaiDrafts] = useState<Record<number, { status: RaiCheck["status"]; notes: string }>>({});

  // Tab 4: Improvements
  const [improvements, setImprovements] = useState<ImprovementRecord[]>([]);
  const [impForm, setImpForm] = useState({
    title: "",
    previous_version: "v2.0",
    changed_feature: "",
    new_version: "v2.1",
    time_without_ai_sec: "",
    time_with_ai_sec: "",
    quality_before: "",
    quality_after: "",
    measured_results: "",
    what_improved: "",
    remaining_limitations: "",
  });

  // Tab 5: Report Summary
  const [reportSummary, setReportSummary] = useState<ReportSummary | null>(null);

  const loadAll = async () => {
    const [docList, overview, st, toolRes, raiRes, impList, repSum] = await Promise.all([
      apiFetch<DocumentRecord[]>("/api/documents"),
      apiFetch<{ test_cases: TestCaseRecord[]; test_runs: TestRunRecord[]; reliability_batches: ReliabilityBatch[] }>("/api/testing/overview"),
      apiFetch<AppSettings>("/api/settings"),
      apiFetch<{ tools: ToolComp[]; manual_entries: ManualEntry[] }>("/api/tools"),
      apiFetch<{ checks: RaiCheck[]; recommendation: string }>("/api/responsible-ai"),
      apiFetch<ImprovementRecord[]>("/api/improvements"),
      apiFetch<ReportSummary>("/api/report/summary"),
    ]);

    setDocs(docList);
    if (!selectedDocId && docList.length > 0) setSelectedDocId(docList[0].id);
    setCases(overview.test_cases);
    setRuns(overview.test_runs);
    setRelBatches(overview.reliability_batches);
    setSettings(st);
    setTools(toolRes.tools);
    setManualEntries(toolRes.manual_entries);
    setRaiChecks(raiRes.checks);
    setRaiRec(raiRes.recommendation);
    const drafts: Record<number, { status: RaiCheck["status"]; notes: string }> = {};
    raiRes.checks.forEach((c) => {
      drafts[c.id] = { status: c.status, notes: c.notes };
    });
    setRaiDrafts(drafts);
    setImprovements(impList);
    setReportSummary(repSum);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleRunSuite = async () => {
    if (!selectedDocId) return;
    setRunningSuite(true);
    try {
      const res = await apiFetch<TestRunRecord>("/api/testing/run", {
        method: "POST",
        body: JSON.stringify({ doc_id: selectedDocId }),
      });
      addToast(`Completed ${res.total_cases} test cases (${res.accuracy}% accuracy).`, "success");
      await loadAll();
    } catch (err: unknown) {
      addToast(err instanceof Error ? err.message : "Test run failed", "error");
    } finally {
      setRunningSuite(false);
    }
  };

  const handleRunReliability = async () => {
    if (!selectedDocId) return;
    setRunningRel(true);
    try {
      const res = await apiFetch<ReliabilityBatch>("/api/testing/reliability", {
        method: "POST",
        body: JSON.stringify({ doc_id: selectedDocId, question: relQuestion, runs: 10 }),
      });
      addToast(`Completed 10-run reliability test (${res.consistency_pct}% consistent).`, "success");
      await loadAll();
    } catch (err: unknown) {
      addToast(err instanceof Error ? err.message : "Reliability test failed", "error");
    } finally {
      setRunningRel(false);
    }
  };

  const handleAddToolEntry = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/api/tools/entries", {
        method: "POST",
        body: JSON.stringify({
          ...toolForm,
          latency_ms: toolForm.latency_ms ? Number(toolForm.latency_ms) : null,
        }),
      });
      addToast("Saved tool comparison observation.", "success");
      setToolForm({ ...toolForm, question: "", observed_answer: "", cited_quote: "", latency_ms: "" });
      await loadAll();
    } catch (err: unknown) {
      addToast(err instanceof Error ? err.message : "Failed to save", "error");
    }
  };

  const handleDeleteToolEntry = async (id: number) => {
    await apiFetch(`/api/tools/entries/${id}`, { method: "DELETE" });
    await loadAll();
  };

  const handleSaveRai = async (id: number) => {
    const draft = raiDrafts[id];
    if (!draft) return;
    await apiFetch(`/api/responsible-ai/${id}`, {
      method: "PUT",
      body: JSON.stringify(draft),
    });
    addToast("Saved Responsible AI check.", "success");
    await loadAll();
  };

  const handleAddImprovement = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/api/improvements", {
        method: "POST",
        body: JSON.stringify({
          ...impForm,
          time_without_ai_sec: impForm.time_without_ai_sec ? Number(impForm.time_without_ai_sec) : null,
          time_with_ai_sec: impForm.time_with_ai_sec ? Number(impForm.time_with_ai_sec) : null,
          quality_before: impForm.quality_before ? Number(impForm.quality_before) : null,
          quality_after: impForm.quality_after ? Number(impForm.quality_after) : null,
        }),
      });
      addToast("Recorded improvement measurement.", "success");
      setImpForm({
        title: "",
        previous_version: "v2.0",
        changed_feature: "",
        new_version: "v2.1",
        time_without_ai_sec: "",
        time_with_ai_sec: "",
        quality_before: "",
        quality_after: "",
        measured_results: "",
        what_improved: "",
        remaining_limitations: "",
      });
      await loadAll();
    } catch (err: unknown) {
      addToast(err instanceof Error ? err.message : "Failed to save iteration", "error");
    }
  };

  const latestRun = runs[0] || null;
  const latestRel = relBatches[0] || null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#302632]">Testing &amp; Reports</h1>
        <p className="text-sm text-[#887985] mt-0.5">
          Evaluate answer accuracy, compare AI tools, review responsible AI safeguards, track improvements, and download your PDF report.
        </p>
      </div>

      {/* Five Simple Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-[#F1E2E9] pb-3">
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold border transition-colors ${
              activeTab === t.id
                ? "bg-[#D978A4] text-white border-[#D978A4]"
                : "bg-white text-[#302632] border-[#F1E2E9] hover:bg-[#FFF7FA]"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* TAB 1: Testing & Evaluation */}
      {activeTab === "testing" && (
        <div className="space-y-6">
          <div className="card-surface p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="text-sm font-semibold text-[#302632]">
                {cases.length}-Case Evaluation Suite
              </div>
              <p className="text-xs text-[#887985]">
                Mode:{" "}
                <strong className="text-[#302632]">
                  {settings?.mode === "llm" ? "Live AI Mode" : "Demo Mode (Local Deterministic)"}
                </strong>
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2.5">
              <select
                value={selectedDocId ?? ""}
                onChange={(e) => setSelectedDocId(Number(e.target.value))}
                className="px-3 py-2 rounded-xl border border-[#F1E2E9] bg-white text-xs"
              >
                {docs.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.original_name}
                  </option>
                ))}
              </select>
              <button
                disabled={runningSuite}
                onClick={handleRunSuite}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl btn-pink disabled:opacity-50 text-xs font-semibold"
              >
                <Play className="w-3.5 h-3.5" />
                {runningSuite ? "Running Tests..." : `Run ${cases.length} Tests`}
              </button>
            </div>
          </div>

          {latestRun && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="card-surface p-4">
                <div className="text-xs text-[#887985]">Calculated Accuracy</div>
                <div className="text-xl font-bold text-[#302632] mt-1">{latestRun.accuracy}%</div>
              </div>
              <div className="card-surface p-4">
                <div className="text-xs text-[#887985]">Evidence Validity</div>
                <div className="text-xl font-bold text-emerald-700 mt-1">
                  {latestRun.evidence_validity_rate}%
                </div>
              </div>
              <div className="card-surface p-4">
                <div className="text-xs text-[#887985]">Passed Cases</div>
                <div className="text-xl font-bold text-[#302632] mt-1">
                  {latestRun.passed_cases} / {latestRun.total_cases}
                </div>
              </div>
              <div className="card-surface p-4">
                <div className="text-xs text-[#887985]">Hallucination Rate</div>
                <div className="text-xl font-bold text-[#302632] mt-1">
                  {latestRun.hallucination_rate}%
                </div>
              </div>
            </div>
          )}

          <div className="card-surface overflow-hidden">
            <div className="overflow-x-auto max-h-[480px]">
              <table className="w-full text-left text-xs">
                <thead className="bg-[#FFF7FA] text-[#887985] font-semibold border-b border-[#F1E2E9] sticky top-0">
                  <tr>
                    <th className="px-4 py-3">ID</th>
                    <th className="px-4 py-3">Question</th>
                    <th className="px-4 py-3">Expected Answer</th>
                    <th className="px-4 py-3">Actual Answer</th>
                    <th className="px-4 py-3">Supporting Quote</th>
                    <th className="px-4 py-3">Verdict</th>
                    <th className="px-4 py-3">Result</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#F1E2E9]">
                  {(latestRun
                    ? latestRun.results
                    : cases.map((c) => ({
                        test_code: c.test_code,
                        question: c.question,
                        expected_answer: c.expected_answer,
                        actual_answer: "Not run yet",
                        supporting_quote: "—",
                        actual_verdict: c.expected_verdict,
                        passed: null as boolean | null,
                      }))
                  ).map((row) => (
                    <tr key={row.test_code} className="align-top hover:bg-[#FFF7FA]/40">
                      <td className="px-4 py-3 font-mono font-semibold text-[#C65F91] whitespace-nowrap">
                        {row.test_code}
                      </td>
                      <td className="px-4 py-3 font-medium text-[#302632] min-w-[180px]">{row.question}</td>
                      <td className="px-4 py-3 text-[#887985] min-w-[170px]">{row.expected_answer}</td>
                      <td className="px-4 py-3 text-[#302632] min-w-[200px]">{row.actual_answer}</td>
                      <td className="px-4 py-3 text-[#887985] italic min-w-[180px]">
                        {row.supporting_quote ? `"${row.supporting_quote}"` : "—"}
                      </td>
                      <td className="px-4 py-3 whitespace-nowrap">
                        <VerdictBadge verdict={row.actual_verdict} />
                      </td>
                      <td className="px-4 py-3 whitespace-nowrap">
                        {row.passed === null ? (
                          <span className="text-[#887985]">Pending</span>
                        ) : row.passed ? (
                          <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold">
                            <CheckCircle2 className="w-3.5 h-3.5" /> Pass
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-rose-700 font-semibold">
                            <XCircle className="w-3.5 h-3.5" /> Fail
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* 10-Run Reliability Test */}
          <div className="card-surface p-5 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <h3 className="text-sm font-bold text-[#302632]">10-Run Reliability Test</h3>
                <p className="text-xs text-[#887985]">
                  Run the same question 10 times to measure answer consistency and response speed.
                </p>
              </div>
              <button
                disabled={runningRel}
                onClick={handleRunReliability}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl btn-baby text-xs font-semibold shrink-0"
              >
                <Repeat className="w-3.5 h-3.5 text-[#C65F91]" />
                {runningRel ? "Running 10 Times..." : "Run 10-Run Reliability Test"}
              </button>
            </div>
            <input
              type="text"
              value={relQuestion}
              onChange={(e) => setRelQuestion(e.target.value)}
              className="w-full px-3.5 py-2 rounded-xl border border-[#F1E2E9] text-xs"
            />
            {latestRel && (
              <div className="space-y-3">
                <div className="p-3 rounded-xl bg-[#FFF0F5] border border-[#F8C8DC] text-xs text-[#302632] flex flex-wrap gap-4">
                  <span>Consistency: <strong>{latestRel.consistency_pct}%</strong></span>
                  <span>Average Speed: <strong>{latestRel.avg_response_time_ms} ms</strong></span>
                  <span>Mode: <strong>{latestRel.mode_used}</strong></span>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-[#FFF7FA] text-[#887985] border-b border-[#F1E2E9]">
                      <tr>
                        <th className="px-3 py-2">Run</th>
                        <th className="px-3 py-2">Generated Answer</th>
                        <th className="px-3 py-2">Verdict</th>
                        <th className="px-3 py-2">Time</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#F1E2E9]">
                      {latestRel.entries.map((e) => (
                        <tr key={e.run_number}>
                          <td className="px-3 py-2 font-mono font-semibold text-[#C65F91]">#{e.run_number}</td>
                          <td className="px-3 py-2 text-[#302632]">{e.generated_answer}</td>
                          <td className="px-3 py-2"><VerdictBadge verdict={e.verdict} /></td>
                          <td className="px-3 py-2 text-[#887985]">{e.response_time_ms} ms</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: Tool Comparison */}
      {activeTab === "comparison" && (
        <div className="space-y-6">
          <div className="card-surface overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-[#FFF7FA] text-[#887985] font-semibold border-b border-[#F1E2E9]">
                  <tr>
                    <th className="px-4 py-3">Criteria</th>
                    {tools.map((t) => (
                      <th key={t.id} className="px-4 py-3 text-[#302632]">{t.tool_name}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#F1E2E9]">
                  {[
                    { label: "Accuracy", key: "accuracy" },
                    { label: "Context Window", key: "context_window" },
                    { label: "Speed", key: "speed" },
                    { label: "Cost", key: "cost" },
                    { label: "Privacy", key: "privacy" },
                    { label: "Integration", key: "integration" },
                  ].map((row) => (
                    <tr key={row.label} className="align-top">
                      <td className="px-4 py-3 font-semibold text-[#302632]">{row.label}</td>
                      {tools.map((t) => (
                        <td key={t.id} className="px-4 py-3 text-[#887985]">
                          {(t as unknown as Record<string, string>)[row.key]}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="card-surface p-5 space-y-4">
            <h3 className="text-sm font-bold text-[#302632]">Record Actual Manual Test Results</h3>
            <form onSubmit={handleAddToolEntry} className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              <select
                value={toolForm.tool_name}
                onChange={(e) => setToolForm({ ...toolForm, tool_name: e.target.value })}
                className="px-3 py-2 rounded-xl border border-[#F1E2E9] bg-white"
              >
                <option value="ChatGPT (General Chat Tool)">ChatGPT (General Chat Tool)</option>
                <option value="NotebookLM (Document-Grounded Tool)">NotebookLM (Document-Grounded Tool)</option>
              </select>
              <input
                required
                type="text"
                value={toolForm.question}
                onChange={(e) => setToolForm({ ...toolForm, question: e.target.value })}
                placeholder="Question tested..."
                className="px-3 py-2 rounded-xl border border-[#F1E2E9]"
              />
              <textarea
                required
                rows={2}
                value={toolForm.observed_answer}
                onChange={(e) => setToolForm({ ...toolForm, observed_answer: e.target.value })}
                placeholder="Observed answer from the tool..."
                className="px-3 py-2 rounded-xl border border-[#F1E2E9]"
              />
              <textarea
                rows={2}
                value={toolForm.cited_quote}
                onChange={(e) => setToolForm({ ...toolForm, cited_quote: e.target.value })}
                placeholder="Supporting quote provided (if any)..."
                className="px-3 py-2 rounded-xl border border-[#F1E2E9]"
              />
              <div className="flex gap-2">
                <select
                  value={toolForm.verdict}
                  onChange={(e) =>
                    setToolForm({ ...toolForm, verdict: e.target.value as typeof toolForm.verdict })
                  }
                  className="px-3 py-2 rounded-xl border border-[#F1E2E9] bg-white"
                >
                  <option value="Correct">Correct</option>
                  <option value="Partly Correct">Partly Correct</option>
                  <option value="Wrong">Wrong</option>
                  <option value="Unverifiable">Unverifiable</option>
                </select>
                <input
                  type="number"
                  value={toolForm.latency_ms}
                  onChange={(e) => setToolForm({ ...toolForm, latency_ms: e.target.value })}
                  placeholder="Response time (ms)"
                  className="px-3 py-2 rounded-xl border border-[#F1E2E9] flex-1"
                />
              </div>
              <div className="flex justify-end">
                <button type="submit" className="inline-flex items-center gap-1 px-4 py-2 rounded-xl btn-pink font-semibold">
                  <Plus className="w-3.5 h-3.5" /> Add Observed Result
                </button>
              </div>
            </form>

            {manualEntries.length > 0 && (
              <div className="divide-y divide-[#F1E2E9] pt-2">
                {manualEntries.map((en) => (
                  <div key={en.id} className="py-2.5 flex items-center justify-between gap-3 text-xs">
                    <div>
                      <strong className="text-[#302632]">{en.tool_name}</strong> — {en.question}
                      <div className="text-[#887985] mt-0.5">{en.observed_answer}</div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <VerdictBadge verdict={en.verdict} />
                      <button onClick={() => handleDeleteToolEntry(en.id)} className="text-[#887985] hover:text-rose-600">
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 3: Responsible AI */}
      {activeTab === "responsible" && (
        <div className="space-y-5">
          <div className="p-4 rounded-xl bg-[#FFF0F5] border border-[#F8C8DC] flex items-start gap-3">
            <ShieldAlert className="w-5 h-5 text-[#C65F91] shrink-0 mt-0.5" />
            <p className="text-sm font-semibold text-[#302632]">
              PolicyPilot is an informational document retrieval assistant, not a legal advice system.
            </p>
          </div>

          <div className="card-surface p-5 flex items-center justify-between">
            <div>
              <div className="text-xs text-[#887985]">Overall Readiness Status</div>
              <div className="text-xl font-bold text-[#302632]">{raiRec}</div>
            </div>
            <span className="px-3 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
              Human Oversight Active
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {raiChecks.map((chk) => {
              const draft = raiDrafts[chk.id] || { status: chk.status, notes: chk.notes };
              return (
                <div key={chk.id} className="card-surface p-5 space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <div>
                      <span className="text-[11px] font-semibold uppercase text-[#C65F91]">
                        {chk.dimension}
                      </span>
                      <h3 className="text-sm font-bold text-[#302632]">{chk.title}</h3>
                    </div>
                    <select
                      value={draft.status}
                      onChange={(e) =>
                        setRaiDrafts((prev) => ({
                          ...prev,
                          [chk.id]: { ...draft, status: e.target.value as RaiCheck["status"] },
                        }))
                      }
                      className="px-2.5 py-1 rounded-xl border border-[#F1E2E9] bg-white text-xs font-medium"
                    >
                      <option value="Pass">Pass</option>
                      <option value="Needs Attention">Needs Attention</option>
                      <option value="Fail">Fail</option>
                      <option value="Pending">Pending</option>
                    </select>
                  </div>
                  <p className="text-xs text-[#887985]">{chk.criteria}</p>
                  <textarea
                    rows={2}
                    value={draft.notes}
                    onChange={(e) =>
                      setRaiDrafts((prev) => ({
                        ...prev,
                        [chk.id]: { ...draft, notes: e.target.value },
                      }))
                    }
                    className="w-full p-2.5 rounded-xl border border-[#F1E2E9] bg-[#FFF7FA] text-xs"
                  />
                  <div className="flex justify-end">
                    <button
                      onClick={() => handleSaveRai(chk.id)}
                      className="px-3 py-1.5 rounded-xl btn-baby text-xs font-semibold"
                    >
                      Save
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* TAB 4: Improvement Log */}
      {activeTab === "improvements" && (
        <div className="space-y-5">
          <div className="space-y-4">
            {improvements.map((it) => (
              <div key={it.id} className="card-surface p-5 space-y-2.5">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[#FFF0F5] text-[#C65F91] border border-[#F8C8DC]">
                      Iteration {it.iteration_number}
                    </span>
                    <h3 className="text-sm font-bold text-[#302632]">{it.title}</h3>
                  </div>
                  <span className="text-xs text-[#887985]">
                    {it.previous_version} → {it.new_version}
                  </span>
                </div>
                <p className="text-xs text-[#302632]"><strong>Change:</strong> {it.changed_feature}</p>
                <p className="text-xs text-[#887985]"><strong>Measured Results:</strong> {it.measured_results}</p>
                <div className="flex flex-wrap gap-3 text-xs pt-1">
                  <span className="px-3 py-1 rounded-lg bg-[#FFF7FA] border border-[#F1E2E9]">
                    Without AI: <strong>{it.time_without_ai_sec !== null ? `${it.time_without_ai_sec}s` : "Pending"}</strong>
                  </span>
                  <span className="px-3 py-1 rounded-lg bg-[#FFF7FA] border border-[#F1E2E9]">
                    With AI: <strong>{it.time_with_ai_sec !== null ? `${it.time_with_ai_sec}s` : "Pending"}</strong>
                  </span>
                  <span className="px-3 py-1 rounded-lg bg-[#FFF7FA] border border-[#F1E2E9]">
                    Quality Before: <strong>{it.quality_before !== null ? `${it.quality_before}%` : "Pending"}</strong>
                  </span>
                  <span className="px-3 py-1 rounded-lg bg-[#FFF7FA] border border-[#F1E2E9]">
                    Quality After: <strong>{it.quality_after !== null ? `${it.quality_after}%` : "Pending"}</strong>
                  </span>
                </div>
              </div>
            ))}
          </div>

          <div className="card-surface p-5 space-y-4">
            <h3 className="text-sm font-bold text-[#302632]">Record New Before &amp; After Measurement</h3>
            <form onSubmit={handleAddImprovement} className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              <input
                required
                type="text"
                value={impForm.title}
                onChange={(e) => setImpForm({ ...impForm, title: e.target.value })}
                placeholder="Experiment title..."
                className="px-3 py-2 rounded-xl border border-[#F1E2E9]"
              />
              <input
                required
                type="text"
                value={impForm.changed_feature}
                onChange={(e) => setImpForm({ ...impForm, changed_feature: e.target.value })}
                placeholder="What changed..."
                className="px-3 py-2 rounded-xl border border-[#F1E2E9]"
              />
              <input
                type="number"
                step="0.1"
                value={impForm.time_without_ai_sec}
                onChange={(e) => setImpForm({ ...impForm, time_without_ai_sec: e.target.value })}
                placeholder="Time without AI (seconds)"
                className="px-3 py-2 rounded-xl border border-[#F1E2E9]"
              />
              <input
                type="number"
                step="0.1"
                value={impForm.time_with_ai_sec}
                onChange={(e) => setImpForm({ ...impForm, time_with_ai_sec: e.target.value })}
                placeholder="Time with AI (seconds)"
                className="px-3 py-2 rounded-xl border border-[#F1E2E9]"
              />
              <input
                type="number"
                step="0.1"
                value={impForm.quality_before}
                onChange={(e) => setImpForm({ ...impForm, quality_before: e.target.value })}
                placeholder="Quality before (%)"
                className="px-3 py-2 rounded-xl border border-[#F1E2E9]"
              />
              <input
                type="number"
                step="0.1"
                value={impForm.quality_after}
                onChange={(e) => setImpForm({ ...impForm, quality_after: e.target.value })}
                placeholder="Quality after (%)"
                className="px-3 py-2 rounded-xl border border-[#F1E2E9]"
              />
              <input
                required
                type="text"
                value={impForm.measured_results}
                onChange={(e) => setImpForm({ ...impForm, measured_results: e.target.value })}
                placeholder="Measured result summary..."
                className="px-3 py-2 rounded-xl border border-[#F1E2E9]"
              />
              <input
                required
                type="text"
                value={impForm.what_improved}
                onChange={(e) => setImpForm({ ...impForm, what_improved: e.target.value })}
                placeholder="What improved..."
                className="px-3 py-2 rounded-xl border border-[#F1E2E9]"
              />
              <input
                required
                type="text"
                value={impForm.remaining_limitations}
                onChange={(e) => setImpForm({ ...impForm, remaining_limitations: e.target.value })}
                placeholder="Remaining limitations..."
                className="px-3 py-2 rounded-xl border border-[#F1E2E9] sm:col-span-2"
              />
              <div className="sm:col-span-2 flex justify-end">
                <button type="submit" className="inline-flex items-center gap-1 px-4 py-2 rounded-xl btn-pink font-semibold">
                  <Plus className="w-3.5 h-3.5" /> Save Measurement
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* TAB 5: Case Study Report */}
      {activeTab === "report" && (
        <div className="card-surface p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-[#F1E2E9]">
            <div>
              <h2 className="text-lg font-bold text-[#302632]">Case Study Report (2–3 Page PDF)</h2>
              <p className="text-xs text-[#887985] mt-0.5">
                Includes Problem Statement, Problem Canvas, Workflow, Prompt Engineering, Implementation, Tool Comparison, Testing Results, Responsible AI, Improvements, Conclusion, and AI Use Disclosure.
              </p>
            </div>
            <a
              href="/api/report/pdf"
              download="PolicyPilot_Case_Study_Report.pdf"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl btn-pink text-sm font-semibold shadow-sm shrink-0"
            >
              <Download className="w-4 h-4" /> Download PDF Report
            </a>
          </div>

          {reportSummary && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div className="p-4 rounded-xl bg-[#FFF7FA] border border-[#F1E2E9] space-y-1">
                <div className="font-bold text-[#C65F91]">Application Data Included</div>
                <p className="text-[#302632]">
                  {reportSummary.stats.documents} document(s), {reportSummary.stats.clauses} extracted clauses,{" "}
                  {reportSummary.stats.qa_logs} question records ({reportSummary.stats.pending_reviews} pending review).
                </p>
              </div>
              <div className="p-4 rounded-xl bg-[#FFF7FA] border border-[#F1E2E9] space-y-1">
                <div className="font-bold text-[#C65F91]">Testing &amp; Reliability Data</div>
                <p className="text-[#302632]">
                  {reportSummary.latest_test_run
                    ? `${reportSummary.latest_test_run.passed_cases}/${reportSummary.latest_test_run.total_cases} passed (${reportSummary.latest_test_run.accuracy}% accuracy) in ${reportSummary.latest_test_run.run_mode}.`
                    : "Pending Measurement — run the evaluation suite in Tab 1."}
                </p>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function TestingAndReportsPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm text-[#887985]">Loading testing &amp; reports...</div>}>
      <TestingReportsContent />
    </Suspense>
  );
}

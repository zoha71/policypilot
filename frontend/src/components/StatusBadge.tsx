import React from "react";

export function RiskBadge({ risk }: { risk: string }) {
  const styles: Record<string, string> = {
    High: "bg-rose-50 text-rose-700 border-rose-200",
    Medium: "bg-amber-50 text-amber-700 border-amber-200",
    Low: "bg-emerald-50 text-emerald-700 border-emerald-200",
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${
        styles[risk] || "bg-[#FFF7FA] text-[#887985] border-[#F1E2E9]"
      }`}
    >
      {risk} Risk
    </span>
  );
}

export function VerdictBadge({ verdict }: { verdict: string }) {
  const styles: Record<string, string> = {
    Correct: "bg-emerald-50 text-emerald-700 border-emerald-200",
    "Partly Correct": "bg-amber-50 text-amber-700 border-amber-200",
    Wrong: "bg-rose-50 text-rose-700 border-rose-200",
    Unverifiable: "bg-[#FFF7FA] text-[#887985] border-[#F1E2E9]",
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${
        styles[verdict] || "bg-[#FFF7FA] text-[#887985] border-[#F1E2E9]"
      }`}
    >
      {verdict}
    </span>
  );
}

export function ReviewStatusBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    "Pending Review": "bg-amber-50 text-amber-700 border-amber-200",
    Approved: "bg-emerald-50 text-emerald-700 border-emerald-200",
    "Edited & Approved": "bg-emerald-50 text-emerald-700 border-emerald-200",
    Rejected: "bg-rose-50 text-rose-700 border-rose-200",
    "Marked Not Found": "bg-[#FFF7FA] text-[#887985] border-[#F1E2E9]",
    "More Info Requested": "bg-amber-50 text-amber-700 border-amber-200",
    "Not Required": "bg-emerald-50 text-emerald-700 border-emerald-200",
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${
        styles[status] || "bg-[#FFF7FA] text-[#887985] border-[#F1E2E9]"
      }`}
    >
      {status === "Not Required" ? "Verified" : status}
    </span>
  );
}

export function ConfidencePill({ confidence }: { confidence: number }) {
  let cls = "bg-rose-50 text-rose-700 border-rose-200";
  if (confidence >= 85) {
    cls = "bg-emerald-50 text-emerald-700 border-emerald-200";
  } else if (confidence >= 60) {
    cls = "bg-amber-50 text-amber-700 border-amber-200";
  }
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${cls}`}>
      {confidence}% Confidence
    </span>
  );
}

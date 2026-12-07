export interface DocumentRecord {
  id: number;
  filename: string;
  original_name: string;
  file_type: string;
  file_size: number;
  page_count: number;
  clause_count: number;
  status: string;
  is_sample: number;
  uploaded_at: string;
  injection_warnings?: string[];
}

export interface PageContent {
  page: number | null;
  text: string;
}

export interface ClauseRecord {
  id: number;
  doc_id: number;
  doc_name?: string;
  clause_code: string;
  title: string;
  category: string;
  original_text: string;
  page_number: number | null;
  risk_level: "High" | "Medium" | "Low";
  explanation: string;
  extraction_status: string;
  keywords: string;
  created_at: string;
}

export interface EvidenceItem {
  quote: string;
  document: string;
  page: number | null;
  clause_id: string | null;
}

export interface QARecord {
  id: number;
  question_code: string;
  doc_id: number;
  doc_name: string;
  question: string;
  answer: string;
  supporting_quote: string;
  evidence: EvidenceItem[];
  page_number: number | null;
  clause_id: string | null;
  confidence: number;
  verdict: "Correct" | "Partly Correct" | "Wrong" | "Unverifiable";
  verification_status: string;
  verification_notes: string;
  review_required: number | boolean;
  review_status: string;
  reviewer_decision?: string | null;
  reviewer_comments?: string | null;
  final_answer?: string | null;
  reviewed_at?: string | null;
  mode_used: string;
  response_time_ms: number;
  pipeline_trace?: Record<string, string>;
  structured_json?: Record<string, unknown>;
  clause_excerpt?: string | null;
  clause_title?: string | null;
  created_at: string;
}

export interface PromptVersionRecord {
  id: number;
  prompt_id: number;
  version: string;
  role_block: string;
  context_block: string;
  task_block: string;
  constraints_block: string;
  examples_block: string;
  format_block: string;
  full_text: string;
  change_note: string;
  created_at: string;
}

export interface PromptRecord {
  id: number;
  code: string;
  name: string;
  description: string;
  version: string;
  role_block: string;
  context_block: string;
  task_block: string;
  constraints_block: string;
  examples_block: string;
  format_block: string;
  full_text: string;
  sample_input: string;
  sample_output: string;
  updated_at: string;
  versions: PromptVersionRecord[];
}

export interface TestCaseRecord {
  id: number;
  test_code: string;
  category: string;
  question: string;
  expected_answer: string;
  expected_keywords: string;
  expected_verdict: string;
  expected_quote_hint: string;
  test_type: string;
}

export interface TestResultRow {
  test_code: string;
  category: string;
  test_type: string;
  question: string;
  expected_answer: string;
  actual_answer: string;
  supporting_quote: string;
  page_number: number | null;
  expected_verdict: string;
  actual_verdict: string;
  confidence: number;
  verification_status: string;
  review_required: boolean;
  hallucinated: boolean;
  passed: boolean;
  response_time_ms: number;
}

export interface TestRunRecord {
  id: number;
  run_mode: string;
  doc_id: number;
  doc_name: string;
  total_cases: number;
  passed_cases: number;
  accuracy: number;
  correctness_rate: number;
  evidence_validity_rate: number;
  hallucination_rate: number;
  missing_detection_rate: number;
  escalation_rate: number;
  results: TestResultRow[];
  created_at: string;
}

export interface ReliabilityBatch {
  batch_id: string;
  question: string;
  runs: number;
  consistency_pct: number;
  avg_response_time_ms: number;
  mode_used: string;
  created_at?: string;
  entries: {
    batch_id: string;
    run_number: number;
    question: string;
    generated_answer: string;
    supporting_quote: string;
    verdict: string;
    confidence: number;
    response_time_ms: number;
    mode_used: string;
    created_at: string;
  }[];
}

export interface AppSettings {
  mode: "demo" | "llm";
  openai_base_url: string;
  openai_model: string;
  openai_embedding_model: string;
  high_confidence_threshold: number;
  medium_confidence_threshold: number;
  auto_escalate_conflicts: boolean;
  has_api_key: boolean;
  api_key_preview: string;
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const errJson = await res.json();
      detail = errJson.detail || errJson.message || detail;
    } catch {
      // ignore non-JSON body
    }
    throw new Error(detail);
  }
  return res.json();
}


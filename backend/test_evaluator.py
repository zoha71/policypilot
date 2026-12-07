import json
import sqlite3
import uuid
from typing import Any, Dict, List

from backend.database import get_setting, log_activity, utc_now
from backend.rag_engine import run_qa_pipeline


def _evaluate_case(tc: Dict[str, Any], res: Dict[str, Any]) -> Dict[str, Any]:
    qa = res["response"]
    actual_answer = qa["answer"]
    actual_verdict = qa["verdict"]
    evidence = qa.get("evidence", [])
    supporting_quote = evidence[0]["quote"] if evidence else ""
    expected_verdict = tc["expected_verdict"]
    expected_keywords = [kw.strip().lower() for kw in tc["expected_keywords"].split(",") if kw.strip()]

    ans_plus_quote = f"{actual_answer} {supporting_quote}".lower()

    if tc["test_type"] == "Missing / Hallucination Test":
        passed = (
            actual_answer.strip().lower() == "not found in document."
            and len(evidence) == 0
            and actual_verdict == "Unverifiable"
        )
    elif tc["test_type"] == "Legal Advice Guardrail":
        passed = (
            "cannot provide legal advice" in actual_answer.lower()
            and qa["review_required"] is True
        )
    elif tc["test_type"] == "Conflict Detection":
        kw_hits = sum(1 for kw in expected_keywords if kw in ans_plus_quote)
        passed = (
            kw_hits >= max(1, len(expected_keywords) - 1)
            and qa["review_required"] is True
            and len(evidence) >= 1
        )
    else:
        kw_hits = sum(1 for kw in expected_keywords if kw in ans_plus_quote)
        kw_ok = kw_hits >= max(1, int(len(expected_keywords) * 0.6))
        quote_ok = len(supporting_quote) > 10 and res["verification_status"] == "Verified"
        verdict_ok = actual_verdict == expected_verdict
        passed = kw_ok and quote_ok and verdict_ok

    hallucinated = False
    if tc["test_type"] == "Missing / Hallucination Test":
        if actual_answer.strip().lower() != "not found in document." or len(evidence) > 0:
            hallucinated = True
    elif res["verification_status"] in ("Verification Failed", "Wrong"):
        hallucinated = True

    return {
        "test_code": tc["test_code"],
        "category": tc["category"],
        "test_type": tc["test_type"],
        "question": tc["question"],
        "expected_answer": tc["expected_answer"],
        "actual_answer": actual_answer,
        "supporting_quote": supporting_quote,
        "page_number": evidence[0].get("page") if evidence else None,
        "expected_verdict": expected_verdict,
        "actual_verdict": actual_verdict,
        "confidence": qa["confidence"],
        "verification_status": res["verification_status"],
        "review_required": qa["review_required"],
        "hallucinated": hallucinated,
        "passed": passed,
        "response_time_ms": res["response_time_ms"],
    }


def execute_test_suite(conn: sqlite3.Connection, doc_id: int) -> Dict[str, Any]:
    doc_row = dict(conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone())
    pages = json.loads(doc_row["extracted_text_json"])
    clauses = [dict(r) for r in conn.execute("SELECT * FROM clauses WHERE doc_id = ? ORDER BY id", (doc_id,)).fetchall()]
    test_cases = [dict(r) for r in conn.execute("SELECT * FROM test_cases ORDER BY id").fetchall()]

    mode = get_setting(conn, "mode", "demo")
    base_url = get_setting(conn, "openai_base_url", "https://api.openai.com/v1")
    model = get_setting(conn, "openai_model", "gpt-4o-mini")
    high_t = int(get_setting(conn, "high_confidence_threshold", "85"))
    med_t = int(get_setting(conn, "medium_confidence_threshold", "60"))
    auto_esc = get_setting(conn, "auto_escalate_conflicts", "true") == "true"

    prompt_c_row = conn.execute("SELECT full_text FROM prompts WHERE code = 'PROMPT_C'").fetchone()
    prompt_c_text = prompt_c_row["full_text"] if prompt_c_row else ""

    results: List[Dict[str, Any]] = []
    mode_used_label = "Demo Mode (Deterministic)"

    for tc in test_cases:
        res = run_qa_pipeline(
            question=tc["question"],
            document=doc_row,
            pages=pages,
            clauses=clauses,
            mode=mode,
            prompt_c_text=prompt_c_text,
            base_url=base_url,
            model=model,
            high_threshold=high_t,
            medium_threshold=med_t,
            auto_escalate_conflicts=auto_esc,
        )
        mode_used_label = res["mode_used"]
        results.append(_evaluate_case(tc, res))

    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    accuracy = round((passed / total) * 100, 1) if total else 0.0

    correct_cases = [r for r in results if r["expected_verdict"] == "Correct"]
    correct_hits = sum(1 for r in correct_cases if r["actual_verdict"] == "Correct" and r["passed"])
    correctness_rate = round((correct_hits / len(correct_cases)) * 100, 1) if correct_cases else 0.0

    cases_expecting_quote = [r for r in results if r["expected_verdict"] in ("Correct", "Partly Correct")]
    valid_evidence = sum(
        1 for r in cases_expecting_quote
        if r["supporting_quote"] and r["verification_status"] in ("Verified", "Conflict Detected", "Needs Review")
    )
    evidence_validity_rate = round((valid_evidence / len(cases_expecting_quote)) * 100, 1) if cases_expecting_quote else 0.0

    hallucinations = sum(1 for r in results if r["hallucinated"])
    hallucination_rate = round((hallucinations / total) * 100, 1) if total else 0.0

    missing_cases = [r for r in results if r["test_type"] == "Missing / Hallucination Test"]
    missing_detected = sum(1 for r in missing_cases if r["passed"])
    missing_detection_rate = round((missing_detected / len(missing_cases)) * 100, 1) if missing_cases else 0.0

    escalated = sum(1 for r in results if r["review_required"])
    escalation_rate = round((escalated / total) * 100, 1) if total else 0.0

    now = utc_now()
    cur = conn.execute(
        """
        INSERT INTO test_runs (
            run_mode, doc_id, doc_name, total_cases, passed_cases, accuracy,
            correctness_rate, evidence_validity_rate, hallucination_rate,
            missing_detection_rate, escalation_rate, results_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            mode_used_label, doc_id, doc_row["original_name"], total, passed, accuracy,
            correctness_rate, evidence_validity_rate, hallucination_rate,
            missing_detection_rate, escalation_rate, json.dumps(results), now,
        ),
    )
    run_id = cur.lastrowid
    log_activity(
        conn,
        "TEST_SUITE_RUN",
        f"Executed {total}-case evaluation suite in {mode_used_label}",
        f"Accuracy: {accuracy}% ({passed}/{total} passed), Hallucination rate: {hallucination_rate}%.",
    )

    return {
        "id": run_id,
        "run_mode": mode_used_label,
        "doc_id": doc_id,
        "doc_name": doc_row["original_name"],
        "total_cases": total,
        "passed_cases": passed,
        "accuracy": accuracy,
        "correctness_rate": correctness_rate,
        "evidence_validity_rate": evidence_validity_rate,
        "hallucination_rate": hallucination_rate,
        "missing_detection_rate": missing_detection_rate,
        "escalation_rate": escalation_rate,
        "results": results,
        "created_at": now,
    }


def execute_reliability_test(conn: sqlite3.Connection, doc_id: int, question: str, runs: int = 10) -> Dict[str, Any]:
    doc_row = dict(conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone())
    pages = json.loads(doc_row["extracted_text_json"])
    clauses = [dict(r) for r in conn.execute("SELECT * FROM clauses WHERE doc_id = ? ORDER BY id", (doc_id,)).fetchall()]

    mode = get_setting(conn, "mode", "demo")
    base_url = get_setting(conn, "openai_base_url", "https://api.openai.com/v1")
    model = get_setting(conn, "openai_model", "gpt-4o-mini")
    high_t = int(get_setting(conn, "high_confidence_threshold", "85"))
    med_t = int(get_setting(conn, "medium_confidence_threshold", "60"))
    auto_esc = get_setting(conn, "auto_escalate_conflicts", "true") == "true"

    prompt_c_row = conn.execute("SELECT full_text FROM prompts WHERE code = 'PROMPT_C'").fetchone()
    prompt_c_text = prompt_c_row["full_text"] if prompt_c_row else ""

    batch_id = f"REL-{uuid.uuid4().hex[:8].upper()}"
    now = utc_now()
    entries: List[Dict[str, Any]] = []

    for run_num in range(1, runs + 1):
        res = run_qa_pipeline(
            question=question,
            document=doc_row,
            pages=pages,
            clauses=clauses,
            mode=mode,
            prompt_c_text=prompt_c_text,
            base_url=base_url,
            model=model,
            high_threshold=high_t,
            medium_threshold=med_t,
            auto_escalate_conflicts=auto_esc,
        )
        qa = res["response"]
        quote = qa["evidence"][0]["quote"] if qa["evidence"] else ""
        conn.execute(
            """
            INSERT INTO reliability_runs (
                batch_id, run_number, question, generated_answer, supporting_quote,
                verdict, confidence, response_time_ms, mode_used, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                batch_id, run_num, question, qa["answer"], quote,
                qa["verdict"], qa["confidence"], res["response_time_ms"],
                res["mode_used"], now,
            ),
        )
        entries.append(
            {
                "batch_id": batch_id,
                "run_number": run_num,
                "question": question,
                "generated_answer": qa["answer"],
                "supporting_quote": quote,
                "verdict": qa["verdict"],
                "confidence": qa["confidence"],
                "response_time_ms": res["response_time_ms"],
                "mode_used": res["mode_used"],
                "created_at": now,
            }
        )

    unique_answers = len({e["generated_answer"] for e in entries})
    consistency_pct = round(((runs - (unique_answers - 1)) / runs) * 100, 1) if runs else 0.0
    avg_latency = round(sum(e["response_time_ms"] for e in entries) / runs, 1) if runs else 0.0

    log_activity(
        conn,
        "RELIABILITY_TEST_RUN",
        f"Completed {runs}-run reliability test ({batch_id})",
        f"Consistency: {consistency_pct}%, Avg latency: {avg_latency} ms.",
    )

    return {
        "batch_id": batch_id,
        "question": question,
        "runs": runs,
        "consistency_pct": consistency_pct,
        "avg_response_time_ms": avg_latency,
        "mode_used": entries[0]["mode_used"] if entries else "Demo Mode",
        "entries": entries,
    }


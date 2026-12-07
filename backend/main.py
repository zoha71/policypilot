import csv
import io
import json
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, HTTPException, Query, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from backend.config import (
    ENV_OPENAI_BASE_URL,
    ENV_OPENAI_EMBEDDING_MODEL,
    ENV_OPENAI_MODEL,
    UPLOAD_DIR,
    get_effective_api_key,
    mask_api_key,
    set_runtime_api_key,
)
from backend.database import db_session, get_setting, init_db, log_activity, set_setting, utc_now
from backend.document_processor import (
    CLAUSE_CATEGORIES,
    stage1_extract_document,
    stage2_segment_and_classify,
    validate_upload,
)
from backend.models import (
    AskQuestionRequest,
    ImprovementCreateRequest,
    PromptUpdateRequest,
    ReliabilityTestRequest,
    ResponsibleAIUpdateRequest,
    ReviewActionRequest,
    RunTestsRequest,
    SettingsUpdateRequest,
    ToolComparisonUpdateRequest,
    ToolTestEntryRequest,
)
from backend.rag_engine import run_qa_pipeline
from backend.report_generator import generate_case_study_pdf
from backend.seed_data import _format_prompt_text, seed_database
from backend.test_evaluator import execute_reliability_test, execute_test_suite


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with db_session() as conn:
        seed_database(conn)
    yield


app = FastAPI(
    title="PolicyPilot API",
    description="Legal and Compliance Policy & Contract Clause Assistant with Grounded Q&A",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> Dict[str, Any]:
    return {"status": "ok", "service": "PolicyPilot API", "timestamp": utc_now()}


@app.get("/api/dashboard")
def get_dashboard() -> Dict[str, Any]:
    with db_session() as conn:
        total_docs = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        total_clauses = conn.execute("SELECT COUNT(*) FROM clauses").fetchone()[0]
        total_questions = conn.execute("SELECT COUNT(*) FROM qa_logs").fetchone()[0]
        pending_reviews = conn.execute(
            "SELECT COUNT(*) FROM qa_logs WHERE review_status = 'Pending Review'"
        ).fetchone()[0]

        latest_test = conn.execute("SELECT * FROM test_runs ORDER BY id DESC LIMIT 1").fetchone()
        if latest_test:
            answer_accuracy = float(latest_test["accuracy"])
            accuracy_source = f"From {latest_test['total_cases']}-case evaluation ({latest_test['run_mode']})"
        else:
            # Calculate strictly from actual verified/approved Q&A records in qa_logs
            if total_questions > 0:
                correct_or_approved = conn.execute(
                    """
                    SELECT COUNT(*) FROM qa_logs
                    WHERE verdict = 'Correct'
                       OR review_status IN ('Approved', 'Edited & Approved')
                    """
                ).fetchone()[0]
                answer_accuracy = round((correct_or_approved / total_questions) * 100, 1)
                accuracy_source = f"From {total_questions} logged Q&A records (run Test Suite for full benchmark)"
            else:
                answer_accuracy = 0.0
                accuracy_source = "No Q&A records yet"

        recent_docs = [
            dict(r)
            for r in conn.execute(
                """
                SELECT id, original_name, file_type, file_size, page_count, clause_count,
                       status, is_sample, uploaded_at
                FROM documents ORDER BY id DESC LIMIT 5
                """
            ).fetchall()
        ]

        recent_questions = [
            dict(r)
            for r in conn.execute(
                """
                SELECT id, question_code, doc_id, doc_name, question, answer, supporting_quote,
                       page_number, confidence, verdict, verification_status, review_status, created_at
                FROM qa_logs ORDER BY id DESC LIMIT 6
                """
            ).fetchall()
        ]

        pending_list = [
            dict(r)
            for r in conn.execute(
                """
                SELECT id, question_code, doc_name, question, confidence, verdict,
                       verification_notes, review_status, created_at
                FROM qa_logs WHERE review_status = 'Pending Review'
                ORDER BY id DESC LIMIT 5
                """
            ).fetchall()
        ]

        cat_rows = conn.execute(
            "SELECT category, COUNT(*) as count FROM clauses GROUP BY category"
        ).fetchall()
        cat_map = {r["category"]: r["count"] for r in cat_rows}
        clause_distribution = [
            {"category": c, "count": cat_map.get(c, 0)} for c in CLAUSE_CATEGORIES
        ]

        risk_rows = conn.execute(
            "SELECT risk_level, COUNT(*) as count FROM clauses GROUP BY risk_level"
        ).fetchall()
        risk_distribution = {r["risk_level"]: r["count"] for r in risk_rows}

        recent_activity = [
            dict(r)
            for r in conn.execute(
                "SELECT id, event_type, summary, details, created_at FROM activity_logs ORDER BY id DESC LIMIT 8"
            ).fetchall()
        ]

        mode = get_setting(conn, "mode", "demo")

        return {
            "summary": {
                "total_documents": total_docs,
                "clauses_identified": total_clauses,
                "questions_answered": total_questions,
                "pending_human_reviews": pending_reviews,
                "answer_accuracy": answer_accuracy,
                "accuracy_source": accuracy_source,
            },
            "mode": mode,
            "has_api_key": bool(get_effective_api_key()),
            "recent_documents": recent_docs,
            "recent_questions": recent_questions,
            "pending_reviews": pending_list,
            "clause_distribution": clause_distribution,
            "risk_distribution": risk_distribution,
            "recent_activity": recent_activity,
        }


@app.get("/api/documents")
def list_documents() -> List[Dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT id, filename, original_name, file_type, file_size, page_count,
                   clause_count, status, is_sample, uploaded_at
            FROM documents ORDER BY id DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]


@app.post("/api/documents/upload")
async def upload_document(file: UploadFile = File(...)) -> Dict[str, Any]:
    original_name = Path(file.filename or "upload.txt").name
    content = await file.read()
    valid, err_msg = validate_upload(original_name, len(content))
    if not valid:
        raise HTTPException(status_code=400, detail=err_msg)

    ext = Path(original_name).suffix.lower()
    safe_disk_name = f"{uuid.uuid4().hex}{ext}"
    disk_path = UPLOAD_DIR / safe_disk_name
    disk_path.write_bytes(content)

    # Stage 1: Ingestion & Extraction
    stage1 = stage1_extract_document(disk_path, original_name)
    if not stage1["valid"]:
        disk_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=stage1["error"])

    # Stage 2: Segmentation & Classification
    stage2 = stage2_segment_and_classify(stage1)
    if not stage2["valid"]:
        disk_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=stage2["error"])

    now = utc_now()
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO documents (
                filename, original_name, file_type, file_size, page_count,
                clause_count, status, is_sample, extracted_text_json, uploaded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                safe_disk_name,
                original_name,
                stage1["file_type"],
                len(content),
                stage1["page_count"],
                stage2["total_clauses"],
                "Processed",
                0,
                json.dumps(stage1["pages"]),
                now,
            ),
        )
        doc_id = cur.lastrowid

        for cl in stage2["clauses"]:
            conn.execute(
                """
                INSERT INTO clauses (
                    doc_id, clause_code, title, category, original_text, page_number,
                    risk_level, explanation, extraction_status, keywords, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc_id,
                    cl["clause_code"],
                    cl["title"],
                    cl["category"],
                    cl["original_text"],
                    cl["page_number"],
                    cl["risk_level"],
                    cl["explanation"],
                    cl["extraction_status"],
                    cl["keywords"],
                    now,
                ),
            )

        log_activity(
            conn,
            "DOCUMENT_UPLOADED",
            f"Uploaded and processed {original_name}",
            f"Type: {stage1['file_type']}, Pages: {stage1['page_count']}, Clauses: {stage2['total_clauses']}.",
        )

        doc_row = dict(
            conn.execute(
                """
                SELECT id, filename, original_name, file_type, file_size, page_count,
                       clause_count, status, is_sample, uploaded_at
                FROM documents WHERE id = ?
                """,
                (doc_id,),
            ).fetchone()
        )
        doc_row["injection_warnings"] = stage1.get("injection_warnings", [])
        return doc_row


@app.get("/api/documents/{doc_id}")
def get_document_detail(doc_id: int) -> Dict[str, Any]:
    with db_session() as conn:
        doc = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        doc_dict = dict(doc)
        pages = json.loads(doc_dict.pop("extracted_text_json", "[]"))
        clauses = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM clauses WHERE doc_id = ? ORDER BY id", (doc_id,)
            ).fetchall()
        ]
        return {"document": doc_dict, "pages": pages, "clauses": clauses}


@app.delete("/api/documents/{doc_id}")
def delete_document(doc_id: int) -> Dict[str, Any]:
    with db_session() as conn:
        doc = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        if not doc["is_sample"]:
            disk_file = UPLOAD_DIR / doc["filename"]
            if disk_file.exists():
                disk_file.unlink(missing_ok=True)
        conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        log_activity(conn, "DOCUMENT_DELETED", f"Deleted document {doc['original_name']}", f"Document ID {doc_id}")
        return {"deleted": True, "id": doc_id}


@app.get("/api/clauses")
def list_clauses(
    doc_id: Optional[int] = Query(default=None),
    category: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
) -> List[Dict[str, Any]]:
    with db_session() as conn:
        query = """
            SELECT c.*, d.original_name as doc_name
            FROM clauses c
            JOIN documents d ON d.id = c.doc_id
            WHERE 1=1
        """
        params: List[Any] = []
        if doc_id is not None:
            query += " AND c.doc_id = ?"
            params.append(doc_id)
        if category and category != "All":
            query += " AND c.category = ?"
            params.append(category)
        if risk_level and risk_level != "All":
            query += " AND c.risk_level = ?"
            params.append(risk_level)
        if search:
            like = f"%{search.strip()}%"
            query += " AND (c.title LIKE ? OR c.original_text LIKE ? OR c.clause_code LIKE ? OR c.explanation LIKE ?)"
            params.extend([like, like, like, like])
        query += " ORDER BY c.doc_id DESC, c.id ASC"
        return [dict(r) for r in conn.execute(query, params).fetchall()]


@app.post("/api/qa/ask")
def ask_policypilot(req: AskQuestionRequest) -> Dict[str, Any]:
    with db_session() as conn:
        doc = conn.execute("SELECT * FROM documents WHERE id = ?", (req.doc_id,)).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Selected document not found")
        doc_dict = dict(doc)
        pages = json.loads(doc_dict["extracted_text_json"])
        clauses = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM clauses WHERE doc_id = ? ORDER BY id", (req.doc_id,)
            ).fetchall()
        ]
        mode = get_setting(conn, "mode", "demo")
        base_url = get_setting(conn, "openai_base_url", ENV_OPENAI_BASE_URL)
        model = get_setting(conn, "openai_model", ENV_OPENAI_MODEL)
        high_t = int(get_setting(conn, "high_confidence_threshold", "85"))
        med_t = int(get_setting(conn, "medium_confidence_threshold", "60"))
        auto_esc = get_setting(conn, "auto_escalate_conflicts", "true") == "true"

        prompt_c_row = conn.execute("SELECT full_text FROM prompts WHERE code = 'PROMPT_C'").fetchone()
        prompt_c_text = prompt_c_row["full_text"] if prompt_c_row else ""

        result = run_qa_pipeline(
            question=req.question.strip(),
            document=doc_dict,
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

        qa = result["response"]
        first_ev = qa["evidence"][0] if qa["evidence"] else {}
        review_status = "Pending Review" if qa["review_required"] else "Not Required"
        next_num = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM qa_logs").fetchone()[0]
        q_code = f"Q-{next_num:04d}"
        now = utc_now()

        cur = conn.execute(
            """
            INSERT INTO qa_logs (
                question_code, doc_id, doc_name, question, answer, supporting_quote,
                evidence_json, page_number, clause_id, confidence, verdict,
                verification_status, verification_notes, review_required, review_status,
                mode_used, response_time_ms, pipeline_trace_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                q_code,
                req.doc_id,
                doc_dict["original_name"],
                qa["question"],
                qa["answer"],
                first_ev.get("quote", ""),
                json.dumps(qa["evidence"]),
                first_ev.get("page"),
                first_ev.get("clause_id"),
                qa["confidence"],
                qa["verdict"],
                result["verification_status"],
                result["verification_notes"],
                1 if qa["review_required"] else 0,
                review_status,
                result["mode_used"],
                result["response_time_ms"],
                json.dumps(result["pipeline_trace"]),
                now,
            ),
        )
        qa_id = cur.lastrowid

        log_activity(
            conn,
            "QA_EXECUTED",
            f"Answered {q_code} on {doc_dict['original_name']} ({qa['verdict']}, {qa['confidence']}%)",
            f"Review status: {review_status}",
        )

        record = dict(conn.execute("SELECT * FROM qa_logs WHERE id = ?", (qa_id,)).fetchone())
        record["evidence"] = qa["evidence"]
        record["structured_json"] = qa
        record["pipeline_trace"] = result["pipeline_trace"]
        return record


@app.get("/api/qa/logs")
def get_qa_logs(
    verdict: Optional[str] = Query(default=None),
    review_status: Optional[str] = Query(default=None),
    doc_id: Optional[int] = Query(default=None),
    search: Optional[str] = Query(default=None),
) -> List[Dict[str, Any]]:
    with db_session() as conn:
        query = "SELECT * FROM qa_logs WHERE 1=1"
        params: List[Any] = []
        if verdict and verdict != "All":
            if verdict == "Pending Review":
                query += " AND review_status = 'Pending Review'"
            else:
                query += " AND verdict = ?"
                params.append(verdict)
        if review_status and review_status != "All":
            query += " AND review_status = ?"
            params.append(review_status)
        if doc_id is not None:
            query += " AND doc_id = ?"
            params.append(doc_id)
        if search:
            like = f"%{search.strip()}%"
            query += " AND (question LIKE ? OR answer LIKE ? OR supporting_quote LIKE ? OR question_code LIKE ?)"
            params.extend([like, like, like, like])
        query += " ORDER BY id DESC"
        rows = []
        for r in conn.execute(query, params).fetchall():
            d = dict(r)
            d["evidence"] = json.loads(d.get("evidence_json") or "[]")
            d["pipeline_trace"] = json.loads(d.get("pipeline_trace_json") or "{}")
            rows.append(d)
        return rows


@app.get("/api/qa/export-csv")
def export_qa_csv() -> StreamingResponse:
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM qa_logs ORDER BY id DESC").fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Question ID", "User Question", "AI Answer", "Supporting Quote",
        "Source Document", "Page Number", "Clause ID", "Confidence",
        "Verdict", "Verification Status", "Review Status", "Reviewer Decision",
        "Final Answer", "Mode Used", "Timestamp",
    ])
    for r in rows:
        writer.writerow([
            r["question_code"], r["question"], r["answer"], r["supporting_quote"],
            r["doc_name"], r["page_number"] or "N/A", r["clause_id"] or "N/A",
            r["confidence"], r["verdict"], r["verification_status"], r["review_status"],
            r["reviewer_decision"] or "", r["final_answer"] or "", r["mode_used"], r["created_at"],
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=policypilot_audit_log.csv"},
    )


@app.get("/api/reviews")
def list_reviews(status: Optional[str] = Query(default=None)) -> List[Dict[str, Any]]:
    with db_session() as conn:
        query = """
            SELECT q.*, c.original_text as clause_excerpt, c.title as clause_title
            FROM qa_logs q
            LEFT JOIN clauses c ON c.doc_id = q.doc_id AND c.clause_code = q.clause_id
            WHERE q.review_required = 1 OR q.review_status != 'Not Required'
        """
        params: List[Any] = []
        if status and status != "All":
            query += " AND q.review_status = ?"
            params.append(status)
        query += " ORDER BY CASE WHEN q.review_status = 'Pending Review' THEN 0 ELSE 1 END, q.id DESC"
        rows = []
        for r in conn.execute(query, params).fetchall():
            d = dict(r)
            d["evidence"] = json.loads(d.get("evidence_json") or "[]")
            rows.append(d)
        return rows


@app.post("/api/reviews/{qa_id}/action")
def submit_review_action(qa_id: int, req: ReviewActionRequest) -> Dict[str, Any]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM qa_logs WHERE id = ?", (qa_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Audit record not found")

        now = utc_now()
        final_answer = row["answer"]
        new_review_status = "Reviewed"
        new_verif_status = row["verification_status"]
        new_verdict = row["verdict"]

        if req.decision == "Approve Answer":
            new_review_status = "Approved"
            new_verif_status = "Human Verified"
            if row["verdict"] in ("Partly Correct", "Unverifiable"):
                new_verdict = "Correct"
        elif req.decision == "Reject Answer":
            new_review_status = "Rejected"
            new_verif_status = "Rejected by Reviewer"
            new_verdict = "Wrong"
        elif req.decision == "Edit Answer":
            if not req.edited_answer or not req.edited_answer.strip():
                raise HTTPException(status_code=400, detail="Edited answer text is required when choosing Edit Answer.")
            final_answer = req.edited_answer.strip()
            new_review_status = "Edited & Approved"
            new_verif_status = "Human Edited & Verified"
            new_verdict = "Correct"
        elif req.decision == "Mark as Not Found":
            final_answer = "Not found in document."
            new_review_status = "Marked Not Found"
            new_verif_status = "Human Verified (Absent)"
            new_verdict = "Unverifiable"
        elif req.decision == "Request More Information":
            new_review_status = "More Info Requested"
            new_verif_status = "Awaiting Clarification"

        conn.execute(
            """
            UPDATE qa_logs
            SET review_status = ?, reviewer_decision = ?, reviewer_comments = ?,
                final_answer = ?, reviewed_at = ?, verification_status = ?, verdict = ?
            WHERE id = ?
            """,
            (
                new_review_status,
                req.decision,
                req.comments.strip(),
                final_answer,
                now,
                new_verif_status,
                new_verdict,
                qa_id,
            ),
        )
        log_activity(
            conn,
            "HUMAN_REVIEW_COMPLETED",
            f"Reviewer decision on {row['question_code']}: {req.decision}",
            req.comments.strip() or f"Status updated to {new_review_status}",
        )
        updated = dict(conn.execute("SELECT * FROM qa_logs WHERE id = ?", (qa_id,)).fetchone())
        updated["evidence"] = json.loads(updated.get("evidence_json") or "[]")
        return updated


@app.get("/api/prompts")
def list_prompts() -> List[Dict[str, Any]]:
    with db_session() as conn:
        prompts = [dict(r) for r in conn.execute("SELECT * FROM prompts ORDER BY id").fetchall()]
        for p in prompts:
            p["versions"] = [
                dict(v)
                for v in conn.execute(
                    "SELECT * FROM prompt_versions WHERE prompt_id = ? ORDER BY id DESC",
                    (p["id"],),
                ).fetchall()
            ]
        return prompts


@app.put("/api/prompts/{prompt_id}")
def update_prompt(prompt_id: int, req: PromptUpdateRequest) -> Dict[str, Any]:
    with db_session() as conn:
        existing = conn.execute("SELECT * FROM prompts WHERE id = ?", (prompt_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Prompt not found")

        # Increment minor version (e.g. 1.0 -> 1.1 -> 1.2)
        try:
            major, minor = existing["version"].split(".")
            new_version = f"{major}.{int(minor) + 1}"
        except Exception:
            new_version = "1.1"

        blocks = {
            "role_block": req.role_block.strip(),
            "context_block": req.context_block.strip(),
            "task_block": req.task_block.strip(),
            "constraints_block": req.constraints_block.strip(),
            "examples_block": req.examples_block.strip(),
            "format_block": req.format_block.strip(),
        }
        full_text = _format_prompt_text(blocks)
        now = utc_now()

        conn.execute(
            """
            UPDATE prompts
            SET name = ?, description = ?, version = ?, role_block = ?, context_block = ?,
                task_block = ?, constraints_block = ?, examples_block = ?, format_block = ?,
                full_text = ?, sample_input = ?, sample_output = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                req.name or existing["name"],
                req.description or existing["description"],
                new_version,
                blocks["role_block"],
                blocks["context_block"],
                blocks["task_block"],
                blocks["constraints_block"],
                blocks["examples_block"],
                blocks["format_block"],
                full_text,
                req.sample_input if req.sample_input is not None else existing["sample_input"],
                req.sample_output if req.sample_output is not None else existing["sample_output"],
                now,
                prompt_id,
            ),
        )
        conn.execute(
            """
            INSERT INTO prompt_versions (
                prompt_id, version, role_block, context_block, task_block,
                constraints_block, examples_block, format_block, full_text, change_note, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                prompt_id, new_version,
                blocks["role_block"], blocks["context_block"], blocks["task_block"],
                blocks["constraints_block"], blocks["examples_block"], blocks["format_block"],
                full_text, req.change_note.strip() or f"Updated to v{new_version}", now,
            ),
        )
        log_activity(
            conn,
            "PROMPT_UPDATED",
            f"Updated {existing['code']} to v{new_version}",
            req.change_note.strip(),
        )
        updated = dict(conn.execute("SELECT * FROM prompts WHERE id = ?", (prompt_id,)).fetchone())
        updated["versions"] = [
            dict(v)
            for v in conn.execute(
                "SELECT * FROM prompt_versions WHERE prompt_id = ? ORDER BY id DESC", (prompt_id,)
            ).fetchall()
        ]
        return updated


@app.get("/api/testing/overview")
def get_testing_overview() -> Dict[str, Any]:
    with db_session() as conn:
        cases = [dict(r) for r in conn.execute("SELECT * FROM test_cases ORDER BY id").fetchall()]
        runs = []
        for r in conn.execute("SELECT * FROM test_runs ORDER BY id DESC LIMIT 10").fetchall():
            d = dict(r)
            d["results"] = json.loads(d.pop("results_json", "[]"))
            runs.append(d)

        rel_batches = []
        batch_rows = conn.execute(
            "SELECT DISTINCT batch_id FROM reliability_runs ORDER BY id DESC LIMIT 5"
        ).fetchall()
        for br in batch_rows:
            entries = [
                dict(x)
                for x in conn.execute(
                    "SELECT * FROM reliability_runs WHERE batch_id = ? ORDER BY run_number",
                    (br["batch_id"],),
                ).fetchall()
            ]
            if entries:
                unique_ans = len({e["generated_answer"] for e in entries})
                consistency = round(((len(entries) - (unique_ans - 1)) / len(entries)) * 100, 1)
                avg_ms = round(sum(e["response_time_ms"] for e in entries) / len(entries), 1)
                rel_batches.append({
                    "batch_id": br["batch_id"],
                    "question": entries[0]["question"],
                    "runs": len(entries),
                    "consistency_pct": consistency,
                    "avg_response_time_ms": avg_ms,
                    "mode_used": entries[0]["mode_used"],
                    "created_at": entries[0]["created_at"],
                    "entries": entries,
                })
        return {"test_cases": cases, "test_runs": runs, "reliability_batches": rel_batches}


@app.post("/api/testing/run")
def run_test_suite(req: RunTestsRequest) -> Dict[str, Any]:
    with db_session() as conn:
        doc_id = req.doc_id
        if doc_id is None:
            row = conn.execute("SELECT id FROM documents ORDER BY is_sample DESC, id ASC LIMIT 1").fetchone()
            if not row:
                raise HTTPException(status_code=400, detail="No documents available to test against.")
            doc_id = row["id"]
        else:
            if not conn.execute("SELECT id FROM documents WHERE id = ?", (doc_id,)).fetchone():
                raise HTTPException(status_code=404, detail="Document not found")
        return execute_test_suite(conn, doc_id)


@app.post("/api/testing/reliability")
def run_reliability(req: ReliabilityTestRequest) -> Dict[str, Any]:
    with db_session() as conn:
        if not conn.execute("SELECT id FROM documents WHERE id = ?", (req.doc_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Document not found")
        return execute_reliability_test(conn, req.doc_id, req.question.strip(), req.runs)


@app.get("/api/tools")
def get_tool_comparisons() -> Dict[str, Any]:
    with db_session() as conn:
        tools = [dict(r) for r in conn.execute("SELECT * FROM tool_comparisons ORDER BY id").fetchall()]
        entries = [dict(r) for r in conn.execute("SELECT * FROM tool_test_entries ORDER BY id DESC").fetchall()]
        latest_run = conn.execute("SELECT * FROM test_runs ORDER BY id DESC LIMIT 1").fetchone()
        policypilot_stats = dict(latest_run) if latest_run else None
        if policypilot_stats:
            policypilot_stats.pop("results_json", None)
        return {"tools": tools, "manual_entries": entries, "policypilot_run": policypilot_stats}


@app.put("/api/tools/{tool_id}")
def update_tool_comparison(tool_id: int, req: ToolComparisonUpdateRequest) -> Dict[str, Any]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM tool_comparisons WHERE id = ?", (tool_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Tool comparison record not found")
        fields = req.model_dump(exclude_unset=True)
        if fields:
            fields["updated_at"] = utc_now()
            sets = ", ".join(f"{k} = ?" for k in fields)
            conn.execute(f"UPDATE tool_comparisons SET {sets} WHERE id = ?", [*fields.values(), tool_id])
        return dict(conn.execute("SELECT * FROM tool_comparisons WHERE id = ?", (tool_id,)).fetchone())


@app.post("/api/tools/entries")
def create_tool_test_entry(req: ToolTestEntryRequest) -> Dict[str, Any]:
    now = utc_now()
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO tool_test_entries (
                tool_name, question, observed_answer, cited_quote, verdict, latency_ms, notes, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                req.tool_name.strip(),
                req.question.strip(),
                req.observed_answer.strip(),
                req.cited_quote.strip(),
                req.verdict,
                req.latency_ms,
                req.notes.strip(),
                now,
            ),
        )
        log_activity(conn, "TOOL_OBSERVATION_LOGGED", f"Recorded manual test observation for {req.tool_name}", req.question[:80])
        return dict(conn.execute("SELECT * FROM tool_test_entries WHERE id = ?", (cur.lastrowid,)).fetchone())


@app.delete("/api/tools/entries/{entry_id}")
def delete_tool_test_entry(entry_id: int) -> Dict[str, Any]:
    with db_session() as conn:
        conn.execute("DELETE FROM tool_test_entries WHERE id = ?", (entry_id,))
        return {"deleted": True}


@app.get("/api/responsible-ai")
def get_responsible_ai() -> Dict[str, Any]:
    with db_session() as conn:
        checks = [dict(r) for r in conn.execute("SELECT * FROM responsible_ai_checks ORDER BY id").fetchall()]
        fails = sum(1 for c in checks if c["status"] == "Fail")
        attention = sum(1 for c in checks if c["status"] in ("Needs Attention", "Pending"))
        if fails > 0:
            recommendation = "NO-GO"
            summary = "One or more Responsible AI controls failed. Remediate before demonstration."
        elif attention > 0:
            recommendation = "CONDITIONAL GO"
            summary = "Core safety controls pass, with review items marked Needs Attention / Pending."
        else:
            recommendation = "GO"
            summary = "All configured Responsible AI review checks pass for controlled academic & human-reviewed demonstration (not a legal compliance certification)."
        return {
            "checks": checks,
            "recommendation": recommendation,
            "summary": summary,
            "disclosure": "PolicyPilot is an AI-assisted document analysis system. It does not provide legal advice. All important or uncertain outputs must be confirmed by an authorized human reviewer.",
        }


@app.put("/api/responsible-ai/{check_id}")
def update_responsible_ai(check_id: int, req: ResponsibleAIUpdateRequest) -> Dict[str, Any]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM responsible_ai_checks WHERE id = ?", (check_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Responsible AI check not found")
        conn.execute(
            """
            UPDATE responsible_ai_checks
            SET status = ?, notes = ?, criteria = ?, mitigation = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                req.status,
                req.notes.strip(),
                req.criteria.strip() if req.criteria is not None else row["criteria"],
                req.mitigation.strip() if req.mitigation is not None else row["mitigation"],
                utc_now(),
                check_id,
            ),
        )
        log_activity(conn, "RAI_REVIEW_UPDATED", f"Updated Responsible AI check: {row['dimension']} -> {req.status}")
        return dict(conn.execute("SELECT * FROM responsible_ai_checks WHERE id = ?", (check_id,)).fetchone())


@app.get("/api/improvements")
def get_improvements() -> List[Dict[str, Any]]:
    with db_session() as conn:
        return [
            dict(r)
            for r in conn.execute("SELECT * FROM improvements ORDER BY iteration_number ASC, id ASC").fetchall()
        ]


@app.post("/api/improvements")
def add_improvement(req: ImprovementCreateRequest) -> Dict[str, Any]:
    with db_session() as conn:
        next_iter = conn.execute("SELECT COALESCE(MAX(iteration_number), 0) + 1 FROM improvements").fetchone()[0]
        now = utc_now()
        cur = conn.execute(
            """
            INSERT INTO improvements (
                iteration_number, title, previous_version, changed_feature, new_version,
                time_without_ai_sec, time_with_ai_sec, quality_before, quality_after,
                measured_results, what_improved, remaining_limitations, entry_type, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                next_iter,
                req.title.strip(),
                req.previous_version.strip(),
                req.changed_feature.strip(),
                req.new_version.strip(),
                req.time_without_ai_sec,
                req.time_with_ai_sec,
                req.quality_before,
                req.quality_after,
                req.measured_results.strip(),
                req.what_improved.strip(),
                req.remaining_limitations.strip(),
                "Measured Experiment",
                now,
            ),
        )
        log_activity(conn, "IMPROVEMENT_LOGGED", f"Added Iteration {next_iter}: {req.title.strip()}")
        return dict(conn.execute("SELECT * FROM improvements WHERE id = ?", (cur.lastrowid,)).fetchone())


@app.get("/api/report/summary")
def get_report_summary() -> Dict[str, Any]:
    with db_session() as conn:
        latest_run = conn.execute("SELECT * FROM test_runs ORDER BY id DESC LIMIT 1").fetchone()
        latest_rel_id = conn.execute("SELECT batch_id FROM reliability_runs ORDER BY id DESC LIMIT 1").fetchone()
        rel_entries = []
        if latest_rel_id:
            rel_entries = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM reliability_runs WHERE batch_id = ? ORDER BY run_number",
                    (latest_rel_id["batch_id"],),
                ).fetchall()
            ]
        doc_count = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        clause_count = conn.execute("SELECT COUNT(*) FROM clauses").fetchone()[0]
        qa_count = conn.execute("SELECT COUNT(*) FROM qa_logs").fetchone()[0]
        pending_reviews = conn.execute("SELECT COUNT(*) FROM qa_logs WHERE review_status = 'Pending Review'").fetchone()[0]
        tool_entries_count = conn.execute("SELECT COUNT(*) FROM tool_test_entries").fetchone()[0]
        rai_checks = [dict(r) for r in conn.execute("SELECT * FROM responsible_ai_checks ORDER BY id").fetchall()]
        improvements = [dict(r) for r in conn.execute("SELECT * FROM improvements ORDER BY iteration_number").fetchall()]

        latest_run_dict = dict(latest_run) if latest_run else None
        if latest_run_dict:
            latest_run_dict.pop("results_json", None)

        return {
            "stats": {
                "documents": doc_count,
                "clauses": clause_count,
                "qa_logs": qa_count,
                "pending_reviews": pending_reviews,
                "tool_entries_count": tool_entries_count,
            },
            "latest_test_run": latest_run_dict,
            "latest_reliability": {
                "batch_id": rel_entries[0]["batch_id"],
                "question": rel_entries[0]["question"],
                "runs": len(rel_entries),
                "unique_answers": len({r["generated_answer"] for r in rel_entries}),
                "avg_ms": round(sum(r["response_time_ms"] for r in rel_entries) / len(rel_entries), 1),
                "mode_used": rel_entries[0]["mode_used"],
            } if rel_entries else None,
            "rai_checks": rai_checks,
            "improvements": improvements,
        }


@app.get("/api/report/pdf")
def download_report_pdf() -> Response:
    with db_session() as conn:
        pdf_bytes = generate_case_study_pdf(conn)
        log_activity(conn, "REPORT_GENERATED", "Generated downloadable PolicyPilot Case Study PDF Report")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=PolicyPilot_Case_Study_Report.pdf"},
    )


@app.get("/api/settings")
def get_settings() -> Dict[str, Any]:
    with db_session() as conn:
        api_key = get_effective_api_key()
        return {
            "mode": get_setting(conn, "mode", "demo"),
            "openai_base_url": get_setting(conn, "openai_base_url", ENV_OPENAI_BASE_URL),
            "openai_model": get_setting(conn, "openai_model", ENV_OPENAI_MODEL),
            "openai_embedding_model": get_setting(conn, "openai_embedding_model", ENV_OPENAI_EMBEDDING_MODEL),
            "high_confidence_threshold": int(get_setting(conn, "high_confidence_threshold", "85")),
            "medium_confidence_threshold": int(get_setting(conn, "medium_confidence_threshold", "60")),
            "auto_escalate_conflicts": get_setting(conn, "auto_escalate_conflicts", "true") == "true",
            "has_api_key": bool(api_key),
            "api_key_preview": mask_api_key(api_key),
        }


@app.put("/api/settings")
def update_settings(req: SettingsUpdateRequest) -> Dict[str, Any]:
    with db_session() as conn:
        if req.openai_api_key is not None:
            set_runtime_api_key(req.openai_api_key)
        if req.mode is not None:
            if req.mode == "llm" and not get_effective_api_key():
                raise HTTPException(
                    status_code=400,
                    detail="Cannot switch to Real LLM Mode without an API key configured in environment or runtime settings.",
                )
            set_setting(conn, "mode", req.mode)
        if req.openai_base_url is not None:
            set_setting(conn, "openai_base_url", req.openai_base_url.strip())
        if req.openai_model is not None:
            set_setting(conn, "openai_model", req.openai_model.strip())
        if req.openai_embedding_model is not None:
            set_setting(conn, "openai_embedding_model", req.openai_embedding_model.strip())
        if req.high_confidence_threshold is not None:
            set_setting(conn, "high_confidence_threshold", str(req.high_confidence_threshold))
        if req.medium_confidence_threshold is not None:
            set_setting(conn, "medium_confidence_threshold", str(req.medium_confidence_threshold))
        if req.auto_escalate_conflicts is not None:
            set_setting(conn, "auto_escalate_conflicts", "true" if req.auto_escalate_conflicts else "false")

        log_activity(conn, "SETTINGS_UPDATED", f"Updated system settings (mode={get_setting(conn, 'mode', 'demo')})")
    return get_settings()


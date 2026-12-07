"""End-to-end API integration test suite for PolicyPilot."""
import io
import os
import tempfile
from pathlib import Path

# Point test suite to an isolated temporary SQLite DB and upload dir
_tmp = tempfile.TemporaryDirectory()
os.environ["POLICYPILOT_DB_PATH"] = str(Path(_tmp.name) / "test_policypilot.db")
os.environ["POLICYPILOT_UPLOAD_DIR"] = str(Path(_tmp.name) / "uploads")

import docx
import pymupdf
from fastapi.testclient import TestClient

from backend.main import app


def run_all_tests() -> None:
    with TestClient(app) as client:
        # 1. Health & Dashboard
        r = client.get("/api/health")
        assert r.status_code == 200 and r.json()["status"] == "ok"

        dash = client.get("/api/dashboard")
        assert dash.status_code == 200
        d = dash.json()
        assert d["summary"]["total_documents"] >= 1
        assert d["summary"]["clauses_identified"] >= 100
        assert d["summary"]["pending_human_reviews"] >= 1

        # 2. Sample 30-page PDF present
        docs = client.get("/api/documents").json()
        sample_doc = docs[0]
        assert sample_doc["page_count"] == 30

        # 3. Upload TXT & DOCX documents (and verify document isolation)
        txt_bytes = b"1.1 Custom Travel Policy\nEmployees traveling to Mumbai receive a daily hotel cap of INR 6,500 per night."
        up_txt = client.post(
            "/api/documents/upload",
            files={"file": ("custom_travel.txt", txt_bytes, "text/plain")},
        )
        assert up_txt.status_code == 200
        txt_doc_id = up_txt.json()["id"]

        docx_buf = io.BytesIO()
        wdoc = docx.Document()
        wdoc.add_paragraph("2.1 Vendor NDA Clause\nAll external contractors must retain NDA confidentiality for 48 months.")
        wdoc.save(docx_buf)
        up_docx = client.post(
            "/api/documents/upload",
            files={
                "file": (
                    "vendor_nda.docx",
                    docx_buf.getvalue(),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )
        assert up_docx.status_code == 200
        docx_doc_id = up_docx.json()["id"]

        # Reject invalid extension
        bad_up = client.post(
            "/api/documents/upload",
            files={"file": ("bad.exe", b"mz", "application/octet-stream")},
        )
        assert bad_up.status_code == 400

        # Document isolation check: asking custom_travel.txt about Sample PDF's privilege leave returns Not found
        iso_qa = client.post(
            "/api/qa/ask",
            json={"doc_id": txt_doc_id, "question": "How many paid annual privilege leaves are allowed?"},
        )
        assert iso_qa.status_code == 200
        assert iso_qa.json()["answer"] == "Not found in document."

        # Grounded Q&A on uploaded TXT
        txt_qa = client.post(
            "/api/qa/ask",
            json={"doc_id": txt_doc_id, "question": "What is the daily hotel cap for employees traveling to Mumbai?"},
        )
        assert txt_qa.status_code == 200
        assert "6,500" in txt_qa.json()["supporting_quote"]
        assert txt_qa.json()["verdict"] == "Correct"

        # Legal advice refusal test
        legal_qa = client.post(
            "/api/qa/ask",
            json={"doc_id": sample_doc["id"], "question": "Can I sue the company in court and should I sign this contract?"},
        )
        assert legal_qa.status_code == 200
        assert "cannot provide legal advice" in legal_qa.json()["answer"].lower()
        assert legal_qa.json()["review_status"] == "Pending Review"

        # 4. Human Review Center action
        reviews = client.get("/api/reviews?status=Pending%20Review").json()
        assert len(reviews) >= 1
        target_rev_id = reviews[0]["id"]
        act = client.post(
            f"/api/reviews/{target_rev_id}/action",
            json={"decision": "Approve Answer", "comments": "Verified by compliance reviewer."},
        )
        assert act.status_code == 200
        assert act.json()["review_status"] == "Approved"

        # 5. CSV Export
        csv_res = client.get("/api/qa/export-csv")
        assert csv_res.status_code == 200 and "Question ID" in csv_res.text

        # 6. Prompt Library edit & version bump
        prompts = client.get("/api/prompts").json()
        assert len(prompts) == 6
        p0 = prompts[0]
        upd = client.put(
            f"/api/prompts/{p0['id']}",
            json={
                "role_block": p0["role_block"],
                "context_block": p0["context_block"],
                "task_block": p0["task_block"],
                "constraints_block": p0["constraints_block"] + "\n- Verified in automated test.",
                "examples_block": p0["examples_block"],
                "format_block": p0["format_block"],
                "change_note": "Automated test bump",
            },
        )
        assert upd.status_code == 200
        assert upd.json()["version"] == "1.1"
        assert len(upd.json()["versions"]) == 2

        # 7. Testing & Evaluation (32 cases + 10-run reliability)
        test_run = client.post("/api/testing/run", json={"doc_id": sample_doc["id"]})
        assert test_run.status_code == 200
        tr = test_run.json()
        assert tr["total_cases"] == 32
        assert tr["accuracy"] == 100.0
        assert tr["hallucination_rate"] == 0.0

        rel_run = client.post(
            "/api/testing/reliability",
            json={"doc_id": sample_doc["id"], "question": "What is the confirmed employee notice period in Grades L1 to L6?", "runs": 10},
        )
        assert rel_run.status_code == 200
        assert rel_run.json()["runs"] == 10
        assert rel_run.json()["consistency_pct"] == 100.0

        # 8. Tool Comparison, Responsible AI, Improvements
        entry = client.post(
            "/api/tools/entries",
            json={
                "tool_name": "NotebookLM (Document-Grounded Tool)",
                "question": "What is the mandatory retirement age?",
                "observed_answer": "Not mentioned in uploaded policy.",
                "verdict": "Unverifiable",
            },
        )
        assert entry.status_code == 200

        rai = client.get("/api/responsible-ai").json()
        assert len(rai["checks"]) == 8
        assert rai["recommendation"] == "GO"

        imp = client.post(
            "/api/improvements",
            json={
                "title": "Test Timing Benchmark",
                "previous_version": "Manual",
                "changed_feature": "PolicyPilot Demo",
                "new_version": "v2.0",
                "time_without_ai_sec": 120.0,
                "time_with_ai_sec": 2.0,
                "quality_before": 75.0,
                "quality_after": 100.0,
                "measured_results": "60x faster lookup",
                "what_improved": "Instant exact quote retrieval",
                "remaining_limitations": "Lexical Demo Mode",
            },
        )
        assert imp.status_code == 200

        # 9. Downloadable 2-3 page PDF Report
        pdf_res = client.get("/api/report/pdf")
        assert pdf_res.status_code == 200
        pdf_doc = pymupdf.open(stream=pdf_res.content, filetype="pdf")
        assert 2 <= len(pdf_doc) <= 3

        # 10. Clean up uploaded test documents
        assert client.delete(f"/api/documents/{txt_doc_id}").status_code == 200
        assert client.delete(f"/api/documents/{docx_doc_id}").status_code == 200

        print("ALL END-TO-END API & PIPELINE TESTS PASSED SUCCESSFULLY!")


if __name__ == "__main__":
    run_all_tests()


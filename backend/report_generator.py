import io
import sqlite3
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.database import get_setting, utc_now


def _esc(text: Any) -> str:
    s = str(text or "")
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def generate_case_study_pdf(conn: sqlite3.Connection) -> bytes:
    """
    Generate a compact 2-3 page PDF report covering all 14 required sections from Case Study Section 18,
    using actual SQLite application data and clearly marking unmeasured sections as Pending Measurement.
    """
    buf = io.BytesIO()
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=14,
        textColor=colors.HexColor("#1E1B4B"),
        spaceAfter=3,
    )
    sub_style = ParagraphStyle(
        "ReportSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=8,
    )
    h2_style = ParagraphStyle(
        "SecH2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=10,
        textColor=colors.HexColor("#312E81"),
        spaceBefore=6,
        spaceAfter=2,
    )
    body_style = ParagraphStyle(
        "SecBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.2,
        leading=11,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=3,
    )

    # Query live DB facts
    doc_count = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    clause_count = conn.execute("SELECT COUNT(*) FROM clauses").fetchone()[0]
    qa_count = conn.execute("SELECT COUNT(*) FROM qa_logs").fetchone()[0]
    pending_reviews = conn.execute("SELECT COUNT(*) FROM qa_logs WHERE review_status = 'Pending Review'").fetchone()[0]
    latest_run = conn.execute("SELECT * FROM test_runs ORDER BY id DESC LIMIT 1").fetchone()
    latest_rel = conn.execute("SELECT batch_id FROM reliability_runs ORDER BY id DESC LIMIT 1").fetchone()
    rel_rows = []
    if latest_rel:
        rel_rows = [dict(r) for r in conn.execute("SELECT * FROM reliability_runs WHERE batch_id = ? ORDER BY run_number", (latest_rel["batch_id"],)).fetchall()]
    rai_rows = [dict(r) for r in conn.execute("SELECT * FROM responsible_ai_checks ORDER BY id").fetchall()]
    tool_rows = [dict(r) for r in conn.execute("SELECT * FROM tool_comparisons ORDER BY id").fetchall()]
    tool_entries_count = conn.execute("SELECT COUNT(*) FROM tool_test_entries").fetchone()[0]
    imp_rows = [dict(r) for r in conn.execute("SELECT * FROM improvements ORDER BY iteration_number").fetchall()]
    prompt_count = conn.execute("SELECT COUNT(*) FROM prompts").fetchone()[0]
    mode = get_setting(conn, "mode", "demo")

    story: List[Any] = []
    story.append(Paragraph("PolicyPilot — Legal &amp; Compliance Policy Assistant Case Study Report", title_style))
    story.append(
        Paragraph(
            f"Case Study No. 103 | B.Tech CSE Semester II (AI &amp; Prompt Engineering) | Generated: {_esc(utc_now())} | Active Mode: {_esc(mode.upper())}",
            sub_style,
        )
    )

    # 1. Project Introduction
    story.append(Paragraph("1. Project Introduction", h2_style))
    story.append(
        Paragraph(
            "PolicyPilot is an AI-powered, document-grounded policy and contract analysis assistant modeled for a Bengaluru-based compliance services firm. "
            f"Currently managing {doc_count} document(s), {clause_count} extracted clauses, and {qa_count} audited Q&amp;A records, PolicyPilot enforces exact supporting quotations beside every answer and never provides legal advice.",
            body_style,
        )
    )

    # 2. Problem Statement
    story.append(Paragraph("2. Problem Statement", h2_style))
    story.append(
        Paragraph(
            "Manual review of lengthy corporate policies and vendor contracts causes inconsistent employee answers, missing citations, overlooked payment/termination/liability clauses, hallucination risks when using ungrounded AI chat tools, and lack of systematic human verification.",
            body_style,
        )
    )

    # 3. Problem Canvas
    story.append(Paragraph("3. Problem Canvas", h2_style))
    canvas_data = [
        ["Users", "Compliance analysts, HR teams, and employees reviewing long PDF/DOCX/TXT policies"],
        ["Core Pain", "Unverified answers, hallucinations, no verbatim quotes, missed high-risk clauses"],
        ["Guardrails", "Strict 'Not found in document.' fallback; zero legal advice; untrusted-text isolation"],
        ["Value Metric", "Exact quote verification rate, hallucination reduction, and HITL escalation accuracy"],
    ]
    t_canvas = Table(canvas_data, colWidths=[32 * mm, 138 * mm])
    t_canvas.setStyle(
        TableStyle([
            ("FONTSIZE", (0, 0), (-1, -1), 7.8),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF2FF")),
            ("PADDING", (0, 0), (-1, -1), 3.5),
        ])
    )
    story.append(t_canvas)

    # 4. Four-Stage Workflow
    story.append(Paragraph("4. Four-Stage Processing Workflow", h2_style))
    story.append(
        Paragraph(
            "Stage 1 (Ingestion &amp; Extraction via PyMuPDF/python-docx) -&gt; Stage 2 (Clause Segmentation &amp; 9-Category Risk Triage) -&gt; "
            "Stage 3 (Document-Isolated Grounded Q&amp;A with Verbatim Quotes) -&gt; Stage 4 (Independent Quote Verification &amp; Human Review Escalation when confidence &lt;85, evidence is missing, or conflicts occur).",
            body_style,
        )
    )

    # 5. Prompt Engineering Approach
    story.append(Paragraph("5. Prompt Engineering Approach (Six Building Blocks)", h2_style))
    story.append(
        Paragraph(
            f"PolicyPilot documents {prompt_count} versioned prompt templates (PROMPT A through PROMPT F) structured across Role, Context, Task, Constraints, Examples, and Format. "
            "PROMPT C enforces exact verbatim quotations and the mandatory negative constraint: return 'Not found in document.' when evidence is absent.",
            body_style,
        )
    )

    # 6. Implementation Details
    story.append(Paragraph("6. Implementation Details", h2_style))
    story.append(
        Paragraph(
            "Frontend: Next.js (TypeScript), Tailwind CSS, Lucide Icons. Backend: Python FastAPI, PyMuPDF, python-docx, ReportLab, SQLite persistence, "
            "Pydantic JSON schema validation (GroundedQAResponse), configurable OpenAI-compatible API adapter, and deterministic offline Demo Mode.",
            body_style,
        )
    )

    # 7. Tool Comparison
    story.append(Paragraph("7. Tool Comparison (ChatGPT vs NotebookLM vs PolicyPilot)", h2_style))
    comp_rows = [["Tool", "Citation &amp; Evidence", "Integration &amp; Auditability", "Observed Status"]]
    for tr in tool_rows:
        comp_rows.append([_esc(tr["tool_name"]), _esc(tr["citation_support"][:65]), _esc(tr["integration"][:65]), _esc(tr["accuracy"][:45])])
    comp_rows.append(["PolicyPilot (Ours)", "Mandatory verbatim quote + Stage 4 verifier", "SQLite audit log + HITL Review Center", f"{qa_count} Q&amp;As logged"])
    t_comp = Table(comp_rows, colWidths=[38 * mm, 46 * mm, 48 * mm, 38 * mm])
    t_comp.setStyle(
        TableStyle([
            ("FONTSIZE", (0, 0), (-1, -1), 7.2),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E1B4B")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("PADDING", (0, 0), (-1, -1), 3),
        ])
    )
    story.append(t_comp)
    story.append(
        Paragraph(
            f"Manual external tool test entries recorded by student: {tool_entries_count} (if 0, external benchmarks remain Pending User Measurement).",
            body_style,
        )
    )

    # 8. Testing and Evaluation Results
    story.append(Paragraph("8. Testing and Evaluation Results", h2_style))
    if latest_run:
        story.append(
            Paragraph(
                f"Latest Run ({_esc(latest_run['run_mode'])} on {_esc(latest_run['doc_name'])}, {_esc(latest_run['created_at'])}): "
                f"Passed {latest_run['passed_cases']}/{latest_run['total_cases']} | Overall Accuracy: {latest_run['accuracy']}% | "
                f"Correctness Rate: {latest_run['correctness_rate']}% | Evidence Validity: {latest_run['evidence_validity_rate']}% | "
                f"Hallucination Rate: {latest_run['hallucination_rate']}% | Missing-Answer Detection: {latest_run['missing_detection_rate']}% | "
                f"Human Escalation Rate: {latest_run['escalation_rate']}%.",
                body_style,
            )
        )
    else:
        story.append(
            Paragraph(
                "Testing &amp; Evaluation Status: Pending Measurement — run the 32-case test suite on the Testing &amp; Evaluation page to record verified metrics.",
                body_style,
            )
        )

    # 9. Reliability Results
    story.append(Paragraph("9. 10-Run Reliability Test Results", h2_style))
    if rel_rows:
        unique_ans = len({r["generated_answer"] for r in rel_rows})
        avg_ms = round(sum(r["response_time_ms"] for r in rel_rows) / len(rel_rows), 1)
        story.append(
            Paragraph(
                f"Batch {_esc(rel_rows[0]['batch_id'])} ({_esc(rel_rows[0]['mode_used'])}): Executed {len(rel_rows)} runs for question \"{_esc(rel_rows[0]['question'])}\". "
                f"Unique answers observed: {unique_ans}/{len(rel_rows)} | Mean response time: {avg_ms} ms | Verdict consistency: {rel_rows[0]['verdict']}.",
                body_style,
            )
        )
    else:
        story.append(
            Paragraph(
                "Reliability Test Status: Pending Measurement — execute the 10-run reliability test from the Testing &amp; Evaluation page.",
                body_style,
            )
        )

    # 10. Responsible AI Review
    story.append(Paragraph("10. Responsible AI Review", h2_style))
    fail_cnt = sum(1 for r in rai_rows if r["status"] == "Fail")
    attn_cnt = sum(1 for r in rai_rows if r["status"] in ("Needs Attention", "Pending"))
    go_status = "NO-GO" if fail_cnt > 0 else ("CONDITIONAL GO (Pending Attention Items)" if attn_cnt > 0 else "GO (For Controlled Academic/Review Demo — Not Legal Compliance)")
    story.append(
        Paragraph(
            f"Evaluated {len(rai_rows)} Responsible AI dimensions (Privacy, Bias, Copyright, Transparency, Human Oversight, Hallucination Prevention, Data Security, AI-Use Disclosure). "
            f"Pass: {sum(1 for r in rai_rows if r['status'] == 'Pass')}, Needs Attention/Pending: {attn_cnt}, Fail: {fail_cnt}. "
            f"Recommendation: {_esc(go_status)}. Current pending human reviews in queue: {pending_reviews}.",
            body_style,
        )
    )

    # 11. Improvements
    story.append(Paragraph("11. Productivity &amp; Improvement Iterations", h2_style))
    for imp in imp_rows:
        timing_note = (
            f"Manual={imp['time_without_ai_sec']}s vs AI={imp['time_with_ai_sec']}s"
            if imp["time_without_ai_sec"] is not None and imp["time_with_ai_sec"] is not None
            else "Timing comparison: Pending User Measurement"
        )
        story.append(
            Paragraph(
                f"Iteration {imp['iteration_number']} ({_esc(imp['title'])}): {_esc(imp['what_improved'])} [{_esc(timing_note)}]",
                body_style,
            )
        )

    # 12. Limitations
    story.append(Paragraph("12. Limitations", h2_style))
    story.append(
        Paragraph(
            "1) Scanned image-only PDFs without embedded text require external OCR prior to upload. "
            "2) Demo Mode uses deterministic TF-IDF/synonym matching and may miss heavily paraphrased queries that a live embedding/LLM model resolves. "
            "3) Risk indicators and confidence scores are heuristic triage aids, not calibrated probabilities or legal conclusions.",
            body_style,
        )
    )

    # 13. Final Conclusion
    story.append(Paragraph("13. Final Conclusion", h2_style))
    story.append(
        Paragraph(
            "PolicyPilot demonstrates how structured prompt engineering, strict JSON contracts, verbatim quotation verification, and Human-in-the-Loop escalation "
            "eliminate silent hallucinations in policy &amp; contract Q&amp;A workflows.",
            body_style,
        )
    )

    # 14. AI-Use Disclosure
    story.append(Paragraph("14. AI-Use &amp; Non-Legal-Advice Disclosure", h2_style))
    story.append(
        Paragraph(
            "DISCLOSURE: PolicyPilot is an AI-assisted document analysis system created for Academic Case Study No. 103 using wholly synthetic policy data (AetherGrid Technologies Pvt. Ltd.). "
            "It does NOT provide legal advice. All important, conflicting, or uncertain outputs must be confirmed by an authorized human reviewer.",
            body_style,
        )
    )

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title="PolicyPilot Case Study Report",
    )
    doc.build(story)
    return buf.getvalue()


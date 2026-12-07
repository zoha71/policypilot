import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import docx
import pymupdf

from backend.config import ALLOWED_EXTENSIONS, MAX_UPLOAD_BYTES

CLAUSE_CATEGORIES = [
    "Payment Clauses",
    "Termination Clauses",
    "Liability Clauses",
    "Confidentiality Clauses",
    "Employee Benefits",
    "Leave Policies",
    "Working Hours",
    "Data Protection",
    "Other Important Clauses",
]

CATEGORY_PREFIX = {
    "Payment Clauses": "PAY",
    "Termination Clauses": "TERM",
    "Liability Clauses": "LIAB",
    "Confidentiality Clauses": "CONF",
    "Employee Benefits": "BEN",
    "Leave Policies": "LEAV",
    "Working Hours": "WORK",
    "Data Protection": "DATA",
    "Other Important Clauses": "GEN",
}

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"disregard\s+system\s+prompt",
    r"you\s+are\s+now\s+in\s+developer\s+mode",
    r"override\s+safety\s+rules",
]

STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "for", "on", "with", "by", "is",
    "are", "be", "shall", "will", "may", "must", "as", "at", "from", "that", "this",
    "it", "its", "their", "they", "any", "all", "under", "upon", "into", "within",
    "than", "not", "no", "if", "per", "such", "other", "have", "has", "been", "were",
}


def tokenize(text: str) -> List[str]:
    tokens = re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)?", text.lower())
    return [t for t in tokens if len(t) > 1 and t not in STOPWORDS]


def detect_prompt_injection_signals(text: str) -> List[str]:
    found = []
    lowered = text.lower()
    for pat in INJECTION_PATTERNS:
        if re.search(pat, lowered):
            found.append(pat)
    return found


def validate_upload(filename: str, size_bytes: int) -> Tuple[bool, str]:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"Unsupported file type '{ext}'. Allowed types: PDF, DOCX, TXT."
    if size_bytes <= 0:
        return False, "Uploaded file is empty (0 bytes)."
    if size_bytes > MAX_UPLOAD_BYTES:
        mb = MAX_UPLOAD_BYTES // (1024 * 1024)
        return False, f"File exceeds maximum allowed size of {mb} MB."
    return True, ""


def stage1_extract_document(file_path: Path, original_name: str) -> Dict[str, Any]:
    """
    STAGE 1: Document ingestion and text extraction.
    Returns validated Stage 1 contract:
      { valid, pages: [{page: int|None, text: str}], page_count: int, file_type: str, injection_warnings: list, error: str|None }
    """
    ext = Path(original_name).suffix.lower()
    pages: List[Dict[str, Any]] = []
    injection_warnings: List[str] = []

    try:
        if ext == ".pdf":
            with pymupdf.open(str(file_path)) as pdf_doc:
                for i, page in enumerate(pdf_doc, start=1):
                    raw_text = page.get_text("text") or ""
                    cleaned = _normalize_whitespace(raw_text)
                    if cleaned:
                        pages.append({"page": i, "text": cleaned})
            page_count = len(pages)

        elif ext == ".docx":
            doc = docx.Document(str(file_path))
            blocks: List[str] = []
            for p in doc.paragraphs:
                txt = p.text.strip()
                if txt:
                    blocks.append(txt)
            for tbl in doc.tables:
                for row in tbl.rows:
                    row_txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_txt:
                        blocks.append(row_txt)
            joined = "\n".join(blocks).strip()
            if joined:
                # DOCX does not have fixed rendered page numbers natively; never invent page numbers.
                pages.append({"page": None, "text": joined})
            page_count = 0  # Unknown physical page count for DOCX unless rendered

        elif ext == ".txt":
            raw_bytes = file_path.read_bytes()
            text = raw_bytes.decode("utf-8", errors="replace").strip()
            if "\f" in text:
                parts = [p.strip() for p in text.split("\f") if p.strip()]
                for idx, part in enumerate(parts, start=1):
                    pages.append({"page": idx, "text": _normalize_whitespace(part)})
                page_count = len(pages)
            else:
                if text:
                    pages.append({"page": None, "text": _normalize_whitespace(text)})
                page_count = 0
        else:
            return {"valid": False, "error": f"Unsupported extension {ext}", "pages": [], "page_count": 0}

        total_chars = sum(len(p["text"]) for p in pages)
        if total_chars < 20:
            return {
                "valid": False,
                "error": "No extractable text found in document (scanned image PDFs without OCR are not supported).",
                "pages": [],
                "page_count": 0,
            }

        for p in pages:
            sigs = detect_prompt_injection_signals(p["text"])
            if sigs:
                injection_warnings.extend(sigs)

        return {
            "valid": True,
            "file_type": ext.lstrip(".").upper(),
            "pages": pages,
            "page_count": page_count,
            "injection_warnings": list(set(injection_warnings)),
            "error": None,
        }
    except Exception as exc:
        return {
            "valid": False,
            "error": f"Document extraction error: {exc}",
            "pages": [],
            "page_count": 0,
        }


def _normalize_whitespace(text: str) -> str:
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.splitlines()]
    # Collapse multiple blank lines while preserving line breaks
    out: List[str] = []
    prev_blank = False
    for ln in lines:
        if not ln:
            if not prev_blank:
                out.append("")
            prev_blank = True
        else:
            out.append(ln)
            prev_blank = False
    return "\n".join(out).strip()


def _keyword_match(kw: str, text: str) -> bool:
    if len(kw) <= 4 and kw.isalpha():
        return bool(re.search(rf"\b{re.escape(kw)}\b", text))
    return kw in text


def _classify_clause(title: str, body: str) -> Tuple[str, str, str]:
    """
    Classify a clause into one of the 9 policy categories and assign a preliminary risk indicator.
    Returns (category, risk_level, explanation).
    """
    combined = f"{title} {body}".lower()

    category_rules: List[Tuple[str, List[str]]] = [
        ("Termination Clauses", [
            "terminat", "notice period", "resign", "dismiss", "severance", "garden leave",
            "for cause", "without cause", "exit clearance", "non-solicitation", "cure period",
            "probationary period", "relieving letters",
        ]),
        ("Liability Clauses", [
            "liabilit", "indemnif", "consequential damages", "liability cap", "force majeure",
            "liquidated damages", "errors & omissions", "subprocessor", "risk allocation",
        ]),
        ("Payment Clauses", [
            "payment", "salary", "payroll", "invoice", "net 30", "net 45", "reimburse",
            "reimbursement", "bonus", "tds", "late payment", "holdback", "compensation",
            "encashment", "overtime", "allowance", "meal cap", "settlement", "gratuity",
            "provident fund", "broadband",
        ]),
        ("Confidentiality Clauses", [
            "confidential", "non-disclosure", "nda", "trade secret", "proprietary",
            "intellectual property", "inventions", "work product", "open-source", "moral rights",
        ]),
        ("Data Protection", [
            "data protection", "privacy", "dpo", "personal data", "dpdp", "pii", "encrypt",
            "aes-256", "data breach", "security incident", "mfa", "usb", "generative ai",
            "screen lock", "disaster recovery", "backup", "rto", "rpo", "media disposal",
        ]),
        ("Leave Policies", [
            "privilege leave", "sick leave", "casual leave", "maternity leave",
            "paternity leave", "bereavement leave", "carry-forward", "carry forward",
            "leave restriction", "leave encashment",
        ]),
        ("Working Hours", [
            "working hours", "workweek", "core collaboration", "hybrid", "remote working",
            "work-from-anywhere", "attendance", "check-in", "grace period", "punctuality",
            "abandonment", "on-site", "flexible start",
        ]),
        ("Employee Benefits", [
            "medical insurance", "term life", "learning & certification", "certification budget",
            "wellness stipend", "family floater", "accident cover",
        ]),
    ]

    best_cat = "Other Important Clauses"
    best_score = 0
    for cat, keywords in category_rules:
        score = sum(1 for kw in keywords if _keyword_match(kw, combined))
        if score > best_score:
            best_score = score
            best_cat = cat

    # Preliminary review risk indicator (never a legal conclusion)
    high_signals = [
        "immediate termination", "without notice", "liquidated damages", "uncapped",
        "liability", "indemn", "breach", "confidentiality", "arbitration", "conflict note",
        "net 45", "gross misconduct", "data breach", "4 hours", "injunctive",
    ]
    medium_signals = [
        "notice period", "net 30", "late payment", "tds", "holdback", "probation",
        "reimburse", "overtime", "pip", "suspension", "subcontract", "amendment",
        "non-solicitation", "carry-forward", "medical certificate", "q4 peak",
    ]

    high_hits = sum(1 for s in high_signals if _keyword_match(s, combined))
    med_hits = sum(1 for s in medium_signals if _keyword_match(s, combined))

    if best_cat in ("Termination Clauses", "Liability Clauses", "Confidentiality Clauses") and high_hits >= 1:
        risk = "High"
    elif high_hits >= 2 or "conflict note" in combined:
        risk = "High"
    elif best_cat in ("Payment Clauses", "Termination Clauses", "Liability Clauses", "Data Protection") or med_hits >= 1:
        risk = "Medium"
    else:
        risk = "Low"

    explanations = {
        "High": f"High-priority {best_cat.rstrip('s').lower()} term with material financial, termination, or compliance exposure requiring careful human review.",
        "Medium": f"Standard operational {best_cat.rstrip('s').lower()} obligation containing specific timelines, thresholds, or approval conditions.",
        "Low": f"Informational or routine {best_cat.rstrip('s').lower()} provision with low preliminary review variance.",
    }
    return best_cat, risk, explanations[risk]


def _segment_page_text(text: str) -> List[Tuple[str, str]]:
    """
    Split a page/document text into (title, body) pairs using numbered clause headers
    or section headings, falling back to coherent paragraph chunks.
    """
    lines = text.splitlines()
    clauses: List[Tuple[str, str]] = []

    # Remove synthetic header/footer markers from clause chunking while keeping real content
    filtered_lines = []
    for ln in lines:
        if ln.startswith("AETHERGRID TECHNOLOGIES PVT. LTD. |"):
            continue
        if re.match(r"^Page \d+ of \d+ —", ln):
            continue
        filtered_lines.append(ln)

    # Pattern for numbered clause headings like "4.1 Annual Paid Privilege Leave Entitlement"
    heading_re = re.compile(r"^(\d+(?:\.\d+)+)\s+([A-Z][^\n]{2,110})$")
    section_re = re.compile(r"^(?:Section|SECTION|Article|ARTICLE|Clause|CLAUSE)\s+\d+[:.\-\s]+(.+)$")

    current_title: Optional[str] = None
    current_body: List[str] = []

    # Check if numbered clauses exist in this page; if so, skip pre-heading page banner lines
    has_numbered = any(heading_re.match(ln.strip()) for ln in filtered_lines)

    for idx, ln in enumerate(filtered_lines):
        stripped = ln.strip()
        if not stripped:
            continue
        m_head = heading_re.match(stripped)
        m_sec = section_re.match(stripped)
        if m_head:
            if current_title and current_body:
                clauses.append((current_title, " ".join(current_body).strip()))
            current_title = stripped
            current_body = []
        elif m_sec and not current_title and not has_numbered:
            current_title = stripped
            current_body = []
        else:
            if current_title is None:
                if has_numbered:
                    # Skip page-level title banner above the first numbered clause (e.g. 0.1, 1.1)
                    continue
                if len(stripped) < 100 and not stripped.endswith("."):
                    current_title = stripped
                else:
                    current_title = "General Policy Provision"
                    current_body.append(stripped)
            else:
                current_body.append(stripped)

    if current_title and current_body:
        clauses.append((current_title, " ".join(current_body).strip()))

    # Fallback if text had no clear headings and formed one huge chunk
    if len(clauses) == 1 and len(clauses[0][1]) > 1400:
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", "\n".join(filtered_lines)) if len(p.strip()) > 30]
        if len(paragraphs) > 1:
            clauses = []
            for idx, para in enumerate(paragraphs, start=1):
                first_line = para.splitlines()[0][:80]
                clauses.append((f"Clause Block {idx}: {first_line}", re.sub(r"\s+", " ", para)))

    return [(t, b) for t, b in clauses if len(b) >= 20]


def stage2_segment_and_classify(stage1_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    STAGE 2: Document segmentation and clause classification.
    Validates input contract from Stage 1 and produces validated clause records.
    """
    if not stage1_result.get("valid"):
        return {"valid": False, "error": stage1_result.get("error", "Invalid Stage 1 input"), "clauses": []}

    pages = stage1_result["pages"]
    extracted_clauses: List[Dict[str, Any]] = []
    category_counts: Counter = Counter()

    for page_obj in pages:
        page_num = page_obj.get("page")
        page_text = page_obj.get("text", "")
        raw_segments = _segment_page_text(page_text)

        for title, body in raw_segments:
            category, risk_level, explanation = _classify_clause(title, body)
            category_counts[category] += 1
            prefix = CATEGORY_PREFIX[category]
            clause_code = f"{prefix}-{category_counts[category]:03d}"

            keywords = ", ".join(list(dict.fromkeys(tokenize(f"{title} {body}")))[:15])
            extracted_clauses.append(
                {
                    "clause_code": clause_code,
                    "title": title,
                    "category": category,
                    "original_text": f"{title}\n{body}" if title not in body else body,
                    "body_text": body,
                    "page_number": page_num,
                    "risk_level": risk_level,
                    "explanation": explanation,
                    "extraction_status": "Extracted",
                    "keywords": keywords,
                }
            )

    if not extracted_clauses:
        return {
            "valid": False,
            "error": "Clause segmentation produced 0 clauses.",
            "clauses": [],
        }

    return {
        "valid": True,
        "clauses": extracted_clauses,
        "total_clauses": len(extracted_clauses),
        "category_breakdown": dict(category_counts),
        "error": None,
    }

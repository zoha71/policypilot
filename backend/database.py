import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Generator, Optional

from backend.config import DB_PATH


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session() -> Generator[sqlite3.Connection, None, None]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with db_session() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                original_name TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                page_count INTEGER NOT NULL DEFAULT 0,
                clause_count INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'Processed',
                is_sample INTEGER NOT NULL DEFAULT 0,
                extracted_text_json TEXT NOT NULL DEFAULT '[]',
                uploaded_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS clauses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_id INTEGER NOT NULL,
                clause_code TEXT NOT NULL,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                original_text TEXT NOT NULL,
                page_number INTEGER,
                risk_level TEXT NOT NULL,
                explanation TEXT NOT NULL,
                extraction_status TEXT NOT NULL DEFAULT 'Extracted',
                keywords TEXT NOT NULL DEFAULT '',
                embedding_json TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL,
                FOREIGN KEY (doc_id) REFERENCES documents(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS qa_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question_code TEXT NOT NULL,
                doc_id INTEGER NOT NULL,
                doc_name TEXT NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                supporting_quote TEXT NOT NULL DEFAULT '',
                evidence_json TEXT NOT NULL DEFAULT '[]',
                page_number INTEGER,
                clause_id TEXT,
                confidence INTEGER NOT NULL DEFAULT 0,
                verdict TEXT NOT NULL,
                verification_status TEXT NOT NULL,
                verification_notes TEXT NOT NULL DEFAULT '',
                review_required INTEGER NOT NULL DEFAULT 0,
                review_status TEXT NOT NULL DEFAULT 'Not Required',
                reviewer_decision TEXT,
                reviewer_comments TEXT,
                final_answer TEXT,
                reviewed_at TEXT,
                mode_used TEXT NOT NULL DEFAULT 'Demo Mode',
                response_time_ms INTEGER NOT NULL DEFAULT 0,
                pipeline_trace_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                FOREIGN KEY (doc_id) REFERENCES documents(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS prompts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                version TEXT NOT NULL,
                role_block TEXT NOT NULL,
                context_block TEXT NOT NULL,
                task_block TEXT NOT NULL,
                constraints_block TEXT NOT NULL,
                examples_block TEXT NOT NULL,
                format_block TEXT NOT NULL,
                full_text TEXT NOT NULL,
                sample_input TEXT NOT NULL,
                sample_output TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS prompt_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prompt_id INTEGER NOT NULL,
                version TEXT NOT NULL,
                role_block TEXT NOT NULL,
                context_block TEXT NOT NULL,
                task_block TEXT NOT NULL,
                constraints_block TEXT NOT NULL,
                examples_block TEXT NOT NULL,
                format_block TEXT NOT NULL,
                full_text TEXT NOT NULL,
                change_note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (prompt_id) REFERENCES prompts(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS test_cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_code TEXT NOT NULL UNIQUE,
                category TEXT NOT NULL,
                question TEXT NOT NULL,
                expected_answer TEXT NOT NULL,
                expected_keywords TEXT NOT NULL,
                expected_verdict TEXT NOT NULL,
                expected_quote_hint TEXT NOT NULL DEFAULT '',
                test_type TEXT NOT NULL DEFAULT 'Standard',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS test_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_mode TEXT NOT NULL,
                doc_id INTEGER NOT NULL,
                doc_name TEXT NOT NULL,
                total_cases INTEGER NOT NULL,
                passed_cases INTEGER NOT NULL,
                accuracy REAL NOT NULL,
                correctness_rate REAL NOT NULL,
                evidence_validity_rate REAL NOT NULL,
                hallucination_rate REAL NOT NULL,
                missing_detection_rate REAL NOT NULL,
                escalation_rate REAL NOT NULL,
                results_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS reliability_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                batch_id TEXT NOT NULL,
                run_number INTEGER NOT NULL,
                question TEXT NOT NULL,
                generated_answer TEXT NOT NULL,
                supporting_quote TEXT NOT NULL,
                verdict TEXT NOT NULL,
                confidence INTEGER NOT NULL,
                response_time_ms INTEGER NOT NULL,
                mode_used TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS tool_comparisons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tool_name TEXT NOT NULL UNIQUE,
                category TEXT NOT NULL,
                accuracy TEXT NOT NULL,
                context_window TEXT NOT NULL,
                speed TEXT NOT NULL,
                cost TEXT NOT NULL,
                privacy TEXT NOT NULL,
                integration TEXT NOT NULL,
                citation_support TEXT NOT NULL,
                strengths TEXT NOT NULL,
                weaknesses TEXT NOT NULL,
                observed_notes TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS tool_test_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tool_name TEXT NOT NULL,
                question TEXT NOT NULL,
                observed_answer TEXT NOT NULL,
                cited_quote TEXT NOT NULL DEFAULT '',
                verdict TEXT NOT NULL,
                latency_ms INTEGER,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS improvements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                iteration_number INTEGER NOT NULL,
                title TEXT NOT NULL,
                previous_version TEXT NOT NULL,
                changed_feature TEXT NOT NULL,
                new_version TEXT NOT NULL,
                time_without_ai_sec REAL,
                time_with_ai_sec REAL,
                quality_before REAL,
                quality_after REAL,
                measured_results TEXT NOT NULL,
                what_improved TEXT NOT NULL,
                remaining_limitations TEXT NOT NULL,
                entry_type TEXT NOT NULL DEFAULT 'Documented Iteration',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS responsible_ai_checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dimension TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                status TEXT NOT NULL,
                criteria TEXT NOT NULL,
                notes TEXT NOT NULL,
                mitigation TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                summary TEXT NOT NULL,
                details TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )


def log_activity(conn: sqlite3.Connection, event_type: str, summary: str, details: str = "") -> None:
    conn.execute(
        "INSERT INTO activity_logs (event_type, summary, details, created_at) VALUES (?, ?, ?, ?)",
        (event_type, summary, details, utc_now()),
    )


def get_setting(conn: sqlite3.Connection, key: str, default: str = "") -> str:
    row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        """
        INSERT INTO app_settings (key, value, updated_at) VALUES (?, ?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
        """,
        (key, value, utc_now()),
    )


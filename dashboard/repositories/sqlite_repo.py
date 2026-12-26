"""SQLite local repository for project metadata, jobs, voice profiles, and audit trail.

Stores structured JSON metadata only — never stores large MP4/WAV media files
inside the database.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import fields
import json
import sqlite3
from pathlib import Path
from typing import Any, Iterator

from dashboard.models.schemas import (
    ACTIVE_PRODUCTION_STATES,
    DocumentaryProject,
    ProductionJob,
    VoiceProfile,
    utc_now_iso,
)

_PROJECT_FIELDS = {f.name for f in fields(DocumentaryProject)}
_JOB_FIELDS = {f.name for f in fields(ProductionJob)}
_VOICE_FIELDS = {f.name for f in fields(VoiceProfile)}


def _load_project(payload_json: str) -> DocumentaryProject:
    raw = json.loads(payload_json)
    filtered = {k: v for k, v in raw.items() if k in _PROJECT_FIELDS}
    return DocumentaryProject(**filtered)


def _load_job(payload_json: str) -> ProductionJob:
    raw = json.loads(payload_json)
    filtered = {k: v for k, v in raw.items() if k in _JOB_FIELDS}
    return ProductionJob(**filtered)


def _load_voice_profile(payload_json: str) -> VoiceProfile:
    raw = json.loads(payload_json)
    filtered = {k: v for k, v in raw.items() if k in _VOICE_FIELDS}
    return VoiceProfile(**filtered)


class SQLiteProjectRepository:
    """Thread-safe lightweight SQLite store for V1.4.1 dashboard state."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=15)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    project_id TEXT PRIMARY KEY,
                    company TEXT NOT NULL,
                    industry TEXT NOT NULL,
                    status TEXT NOT NULL,
                    owner_id TEXT NOT NULL DEFAULT 'local_creator',
                    is_demo_data INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS production_jobs (
                    job_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    idempotency_key TEXT DEFAULT '',
                    is_demo_data INTEGER NOT NULL DEFAULT 1,
                    started_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY (project_id) REFERENCES projects(project_id)
                );

                CREATE INDEX IF NOT EXISTS idx_jobs_project
                    ON production_jobs(project_id, updated_at DESC);

                CREATE INDEX IF NOT EXISTS idx_jobs_idempotency
                    ON production_jobs(idempotency_key);

                CREATE TABLE IF NOT EXISTS voice_profiles (
                    profile_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_time TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    action TEXT NOT NULL,
                    project_id TEXT DEFAULT '',
                    details_json TEXT NOT NULL
                );
                """
            )

    def count_projects(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM projects").fetchone()
            return int(row["cnt"]) if row else 0

    def upsert_project(self, project: DocumentaryProject) -> DocumentaryProject:
        project.updated_at = utc_now_iso()
        payload = json.dumps(project.to_dict(), ensure_ascii=False)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO projects (
                    project_id, company, industry, status, owner_id,
                    is_demo_data, created_at, updated_at, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(project_id) DO UPDATE SET
                    company=excluded.company,
                    industry=excluded.industry,
                    status=excluded.status,
                    owner_id=excluded.owner_id,
                    is_demo_data=excluded.is_demo_data,
                    updated_at=excluded.updated_at,
                    payload_json=excluded.payload_json
                """,
                (
                    project.project_id,
                    project.company,
                    project.industry,
                    project.status,
                    project.owner_id,
                    1 if project.is_demo_data else 0,
                    project.created_at,
                    project.updated_at,
                    payload,
                ),
            )
        return project

    def get_project(self, project_id: str) -> DocumentaryProject | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM projects WHERE project_id = ?",
                (project_id,),
            ).fetchone()
        if not row:
            return None
        return _load_project(row["payload_json"])

    def list_projects(
        self,
        company_query: str = "",
        status: str = "",
        industry: str = "",
        category: str = "",
        owner_id: str = "",
        include_archived: bool = False,
    ) -> list[DocumentaryProject]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT payload_json FROM projects ORDER BY updated_at DESC"
            ).fetchall()
        results: list[DocumentaryProject] = []
        q = company_query.strip().lower()
        st_filter = status.strip().upper()
        ind_filter = industry.strip().lower()
        cat_filter = category.strip().lower()
        for row in rows:
            proj = _load_project(row["payload_json"])
            if not include_archived and proj.archived:
                continue
            if owner_id and proj.owner_id != owner_id:
                continue
            if q and (
                q not in proj.company.lower()
                and q not in proj.title.lower()
                and q not in proj.topic_prompt.lower()
            ):
                continue
            if st_filter and st_filter != "ALL" and proj.status.upper() != st_filter:
                continue
            if ind_filter and ind_filter != "all" and proj.industry.lower() != ind_filter:
                continue
            if cat_filter and cat_filter != "all" and proj.video_category.lower() != cat_filter:
                continue
            results.append(proj)
        return results

    def delete_project(self, project_id: str) -> bool:
        with self._connect() as conn:
            conn.execute("DELETE FROM production_jobs WHERE project_id = ?", (project_id,))
            cur = conn.execute("DELETE FROM projects WHERE project_id = ?", (project_id,))
            return cur.rowcount > 0

    def upsert_job(self, job: ProductionJob) -> ProductionJob:
        job.updated_at = utc_now_iso()
        payload = json.dumps(job.to_dict(), ensure_ascii=False)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO production_jobs (
                    job_id, project_id, status, idempotency_key,
                    is_demo_data, started_at, updated_at, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(job_id) DO UPDATE SET
                    status=excluded.status,
                    idempotency_key=excluded.idempotency_key,
                    is_demo_data=excluded.is_demo_data,
                    updated_at=excluded.updated_at,
                    payload_json=excluded.payload_json
                """,
                (
                    job.job_id,
                    job.project_id,
                    job.status,
                    job.idempotency_key,
                    1 if job.is_demo_data else 0,
                    job.started_at,
                    job.updated_at,
                    payload,
                ),
            )
        return job

    def get_job(self, job_id: str) -> ProductionJob | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM production_jobs WHERE job_id = ?",
                (job_id,),
            ).fetchone()
        return _load_job(row["payload_json"]) if row else None

    def list_jobs(self, project_id: str | None = None) -> list[ProductionJob]:
        with self._connect() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT payload_json FROM production_jobs WHERE project_id = ? ORDER BY updated_at DESC",
                    (project_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT payload_json FROM production_jobs ORDER BY updated_at DESC"
                ).fetchall()
        return [_load_job(r["payload_json"]) for r in rows]

    def get_active_job(self, project_id: str) -> ProductionJob | None:
        for job in self.list_jobs(project_id=project_id):
            if job.status in ACTIVE_PRODUCTION_STATES:
                return job
        return None

    def find_job_by_idempotency_key(self, idempotency_key: str) -> ProductionJob | None:
        if not idempotency_key:
            return None
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM production_jobs WHERE idempotency_key = ? LIMIT 1",
                (idempotency_key,),
            ).fetchone()
        return _load_job(row["payload_json"]) if row else None

    def upsert_voice_profile(self, profile: VoiceProfile) -> VoiceProfile:
        payload = json.dumps(profile.to_dict(), ensure_ascii=False)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO voice_profiles (profile_id, name, provider, updated_at, payload_json)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(profile_id) DO UPDATE SET
                    name=excluded.name,
                    provider=excluded.provider,
                    updated_at=excluded.updated_at,
                    payload_json=excluded.payload_json
                """,
                (profile.profile_id, profile.name, profile.provider, utc_now_iso(), payload),
            )
        return profile

    def list_voice_profiles(self) -> list[VoiceProfile]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT payload_json FROM voice_profiles ORDER BY updated_at DESC"
            ).fetchall()
        return [_load_voice_profile(r["payload_json"]) for r in rows]

    def record_audit_event(
        self,
        actor: str,
        action: str,
        project_id: str = "",
        details: dict[str, Any] | None = None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO audit_events (event_time, actor, action, project_id, details_json)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    utc_now_iso(),
                    actor,
                    action,
                    project_id,
                    json.dumps(details or {}, ensure_ascii=False),
                ),
            )

    def list_audit_events(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT event_time, actor, action, project_id, details_json FROM audit_events ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "event_time": r["event_time"],
                "actor": r["actor"],
                "action": r["action"],
                "project_id": r["project_id"],
                "details": json.loads(r["details_json"]),
            }
            for r in rows
        ]

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from app.config import DATABASE_PATH
from app.domain.models.schemas import (
    CreateVersionRequest,
    ProjectInput,
    ProjectRecord,
    ProjectVersionRecord,
    RunJobRecord,
    RunMode,
)


def _utc_now() -> datetime:
    return datetime.now(UTC)


class Database:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or DATABASE_PATH
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def _init_db(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    project_id TEXT PRIMARY KEY,
                    project_name TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS project_versions (
                    version_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    version_name TEXT NOT NULL,
                    note TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    input_json TEXT NOT NULL,
                    FOREIGN KEY (project_id) REFERENCES projects(project_id)
                );
                CREATE TABLE IF NOT EXISTS run_jobs (
                    run_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    version_id TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    finished_at TEXT,
                    result_path TEXT,
                    FOREIGN KEY (project_id) REFERENCES projects(project_id),
                    FOREIGN KEY (version_id) REFERENCES project_versions(version_id)
                );
                CREATE TABLE IF NOT EXISTS artifacts (
                    artifact_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    version_id TEXT NOT NULL,
                    artifact_type TEXT NOT NULL,
                    artifact_path TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def create_project(self, project_name: str) -> ProjectRecord:
        project = ProjectRecord(project_id=uuid4().hex, project_name=project_name, created_at=_utc_now())
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO projects (project_id, project_name, created_at) VALUES (?, ?, ?)",
                (project.project_id, project.project_name, project.created_at.isoformat()),
            )
        return project

    def list_projects(self) -> list[ProjectRecord]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM projects ORDER BY created_at DESC",
            ).fetchall()
        return [
            ProjectRecord(
                project_id=row["project_id"],
                project_name=row["project_name"],
                created_at=datetime.fromisoformat(row["created_at"]),
            )
            for row in rows
        ]

    def get_project(self, project_id: str) -> ProjectRecord | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
        if row is None:
            return None
        return ProjectRecord(
            project_id=row["project_id"],
            project_name=row["project_name"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    def create_version(self, project_id: str, request: CreateVersionRequest) -> ProjectVersionRecord:
        version = ProjectVersionRecord(
            version_id=uuid4().hex,
            project_id=project_id,
            version_name=request.version_name,
            note=request.note,
            created_at=_utc_now(),
            input=request.input,
        )
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO project_versions (version_id, project_id, version_name, note, created_at, input_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    version.version_id,
                    version.project_id,
                    version.version_name,
                    version.note,
                    version.created_at.isoformat(),
                    json.dumps(version.input.model_dump(), ensure_ascii=False),
                ),
            )
        return version

    def list_versions(self, project_id: str) -> list[ProjectVersionRecord]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM project_versions WHERE project_id = ? ORDER BY created_at DESC",
                (project_id,),
            ).fetchall()
        versions: list[ProjectVersionRecord] = []
        for row in rows:
            versions.append(
                ProjectVersionRecord(
                    version_id=row["version_id"],
                    project_id=row["project_id"],
                    version_name=row["version_name"],
                    note=row["note"],
                    created_at=datetime.fromisoformat(row["created_at"]),
                    input=ProjectInput(**json.loads(row["input_json"])),
                )
            )
        return versions

    def get_version(self, project_id: str, version_id: str) -> ProjectVersionRecord | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM project_versions WHERE project_id = ? AND version_id = ?",
                (project_id, version_id),
            ).fetchone()
        if row is None:
            return None
        return ProjectVersionRecord(
            version_id=row["version_id"],
            project_id=row["project_id"],
            version_name=row["version_name"],
            note=row["note"],
            created_at=datetime.fromisoformat(row["created_at"]),
            input=ProjectInput(**json.loads(row["input_json"])),
        )

    def create_run_job(self, project_id: str, version_id: str, mode: RunMode) -> RunJobRecord:
        run = RunJobRecord(
            run_id=uuid4().hex,
            project_id=project_id,
            version_id=version_id,
            mode=mode,
            status="pending",
            created_at=_utc_now(),
        )
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO run_jobs (run_id, project_id, version_id, mode, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (run.run_id, run.project_id, run.version_id, run.mode, run.status, run.created_at.isoformat()),
            )
        return run

    def finish_run_job(self, run_id: str, status: str, result_path: str | None) -> None:
        finished_at = _utc_now().isoformat()
        with self.connect() as conn:
            conn.execute(
                "UPDATE run_jobs SET status = ?, finished_at = ?, result_path = ? WHERE run_id = ?",
                (status, finished_at, result_path, run_id),
            )

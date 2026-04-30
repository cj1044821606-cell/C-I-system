from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.domain.models.schemas import (
    CreateProjectRequest,
    CreateVersionRequest,
    ProjectRecord,
    ProjectVersionRecord,
    ReportOutputBundle,
    RunRequest,
    RunJobRecord,
)
from app.i18n import I18N_MESSAGES
from app.services.runner import RunService
from app.storage.database import Database


router = APIRouter(prefix="/api")
db = Database()
runner = RunService()


@router.post("/projects", response_model=ProjectRecord)
def create_project(request: CreateProjectRequest) -> ProjectRecord:
    return db.create_project(request.project_name)


@router.get("/projects", response_model=list[ProjectRecord])
def list_projects() -> list[ProjectRecord]:
    return db.list_projects()


@router.post("/projects/{project_id}/versions", response_model=ProjectVersionRecord)
def create_version(project_id: str, request: CreateVersionRequest) -> ProjectVersionRecord:
    project = db.get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return db.create_version(project_id, request)


@router.get("/projects/{project_id}/versions", response_model=list[ProjectVersionRecord])
def list_versions(project_id: str) -> list[ProjectVersionRecord]:
    project = db.get_project(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return db.list_versions(project_id)


@router.post("/projects/{project_id}/versions/{version_id}/run", response_model=RunJobRecord)
def run_version(project_id: str, version_id: str, request: RunRequest) -> RunJobRecord:
    version = db.get_version(project_id, version_id)
    if version is None:
        raise HTTPException(status_code=404, detail="Version not found")
    run_job = db.create_run_job(project_id, version_id, request.mode)
    try:
        _, result_path = runner.execute(version, request.mode)
        db.finish_run_job(run_job.run_id, "completed", str(result_path))
        run_job.status = "completed"
        run_job.result_path = str(result_path)
    except Exception as exc:  # pragma: no cover - surfaced via API
        db.finish_run_job(run_job.run_id, "failed", None)
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return run_job


@router.post("/projects/{project_id}/versions/{version_id}/recalculate", response_model=RunJobRecord)
def recalculate_version(project_id: str, version_id: str, request: RunRequest) -> RunJobRecord:
    return run_version(project_id, version_id, request)


@router.get("/projects/{project_id}/versions/{version_id}/result", response_model=ReportOutputBundle)
def get_result(project_id: str, version_id: str) -> ReportOutputBundle:
    result = runner.load_result(project_id, version_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Result not found")
    return result


@router.get("/i18n/{locale}")
def get_i18n_messages(locale: str) -> dict[str, str]:
    if locale not in I18N_MESSAGES:
        raise HTTPException(status_code=404, detail="Locale not found")
    return I18N_MESSAGES[locale]

from __future__ import annotations

from app.domain.models.schemas import ProjectInput


def normalize_input(payload: ProjectInput) -> ProjectInput:
    data = payload.model_dump()
    data["project_name"] = payload.project_name.strip()
    return ProjectInput(**data)


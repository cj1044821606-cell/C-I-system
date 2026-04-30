from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.config import FRONTEND_DIST_DIR, RUNS_DIR


app = FastAPI(title="C&I Solution Backend", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)
RUNS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/runs", StaticFiles(directory=RUNS_DIR), name="runs")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _frontend_file(path: str) -> Path:
    return FRONTEND_DIST_DIR / path


if FRONTEND_DIST_DIR.exists():
    assets_dir = _frontend_file("assets")
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    for static_name in ("favicon.svg", "icons.svg"):
        static_path = _frontend_file(static_name)
        if static_path.exists():
            route_path = f"/{static_name}"

            @app.get(route_path, include_in_schema=False)
            def _static_file(static_path: Path = static_path) -> FileResponse:
                return FileResponse(static_path)

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        index_path = _frontend_file("index.html")
        if not index_path.exists():
            raise HTTPException(status_code=404, detail="Frontend bundle not found")
        return FileResponse(index_path)

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str) -> FileResponse:
        if full_path.startswith("api") or full_path.startswith("runs") or full_path.startswith("health"):
            raise HTTPException(status_code=404, detail="Not found")
        requested = _frontend_file(full_path)
        if requested.exists() and requested.is_file():
            return FileResponse(requested)
        index_path = _frontend_file("index.html")
        if not index_path.exists():
            raise HTTPException(status_code=404, detail="Frontend bundle not found")
        return FileResponse(index_path)

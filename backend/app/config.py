from __future__ import annotations

import sys
from pathlib import Path


if getattr(sys, "frozen", False):
    WORKSPACE_DIR = Path(sys.executable).resolve().parent
    BACKEND_DIR = WORKSPACE_DIR
else:
    BACKEND_DIR = Path(__file__).resolve().parents[1]
    WORKSPACE_DIR = BACKEND_DIR.parent

RUNS_DIR = WORKSPACE_DIR / "runs"
TEMPLATES_DIR = WORKSPACE_DIR / "templates"
FRONTEND_DIST_DIR = WORKSPACE_DIR / "frontend_dist"
if not FRONTEND_DIST_DIR.exists():
    frontend_dist_fallback = WORKSPACE_DIR / "frontend" / "dist"
    if frontend_dist_fallback.exists():
        FRONTEND_DIST_DIR = frontend_dist_fallback
EXCEL_TEMPLATE_PATH = TEMPLATES_DIR / "excel" / "baseline.xlsx"
PPT_TEMPLATE_PATH = TEMPLATES_DIR / "ppt" / "baseline.pptx"
DATABASE_PATH = WORKSPACE_DIR / "app.db"
PLAYWRIGHT_BROWSERS_DIR = WORKSPACE_DIR / "playwright-browsers"


def _resolve_playwright_chromium_path() -> Path:
    candidates = [
        Path.home() / "Library" / "Caches" / "ms-playwright" / "chromium-1217" / "chrome-mac-arm64" / "Google Chrome for Testing.app" / "Contents" / "MacOS" / "Google Chrome for Testing",
        Path.home() / "Library" / "Caches" / "ms-playwright" / "chromium-1217" / "chrome-headless-shell-mac-arm64" / "chrome-headless-shell",
        PLAYWRIGHT_BROWSERS_DIR / "chromium" / "chrome.exe",
        PLAYWRIGHT_BROWSERS_DIR / "chromium" / "chrome-win64" / "chrome.exe",
        PLAYWRIGHT_BROWSERS_DIR / "chromium" / "chrome-headless-shell.exe",
        PLAYWRIGHT_BROWSERS_DIR / "chromium" / "chrome-headless-shell-win64" / "chrome-headless-shell.exe",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


PLAYWRIGHT_CHROMIUM_PATH = _resolve_playwright_chromium_path()

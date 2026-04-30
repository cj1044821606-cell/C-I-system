from __future__ import annotations

import threading
import time
import urllib.request
import webbrowser

import uvicorn

from app.main import app


HOST = "127.0.0.1"
PORT = 8000
APP_URL = f"http://{HOST}:{PORT}"


def _open_browser_when_ready() -> None:
    for _ in range(90):
        try:
            with urllib.request.urlopen(f"{APP_URL}/health", timeout=2):
                webbrowser.open(APP_URL)
                return
        except Exception:
            time.sleep(1)


if __name__ == "__main__":
    threading.Thread(target=_open_browser_when_ready, daemon=True).start()
    uvicorn.run(app, host=HOST, port=PORT, reload=False)

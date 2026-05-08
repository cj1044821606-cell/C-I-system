from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from queue import Queue
from threading import Thread

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import Locator
from playwright.sync_api import Page, sync_playwright

from app.config import PLAYWRIGHT_BROWSERS_DIR, PLAYWRIGHT_CHROMIUM_PATH
from app.domain.models.schemas import ImageArtifact, NormalizedProjectInput


class PVAdapter:
    def _map_url(self, project_input: NormalizedProjectInput) -> str:
        latitude = round(project_input.latitude, 5)
        longitude = round(project_input.longitude, 5)
        tilt = max(0, min(90, round(project_input.pv_tilt_degree)))
        power = max(1, round(project_input.pv_power_kw))
        return (
            "https://globalsolaratlas.info/map"
            f"?c={latitude},{longitude},11"
            f"&s={latitude},{longitude}"
            f"&m=site&pv=medium,180,{tilt},{power}"
        )

    @staticmethod
    def _write_attempt_diagnostics(attempt_dir: Path, page: Page, payload: dict[str, object]) -> None:
        attempt_dir.mkdir(parents=True, exist_ok=True)
        try:
            (attempt_dir / "page.html").write_text(page.content(), encoding="utf-8")
        except Exception:
            pass
        try:
            page.screenshot(path=str(attempt_dir / "page.png"), full_page=True, timeout=30000)
        except Exception:
            pass
        (attempt_dir / "diagnostics.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    @staticmethod
    def _safe_click_open_detail(page: Page, messages: list[str]) -> None:
        open_detail_button = page.get_by_role("button", name="Open detail")
        if open_detail_button.count():
            open_detail_button.first.click(timeout=15000)
            messages.append("Clicked Open detail button on map page.")
            return

        link_button = page.get_by_role("link", name="Open detail")
        if link_button.count():
            link_button.first.click(timeout=15000)
            messages.append("Clicked Open detail link on map page.")
            return

        raise RuntimeError("Open detail control was not found on the map page.")

    @staticmethod
    def _capture_locator(page: Page, image_id: str, locator: Locator, image_path: Path) -> str:
        if locator.count() == 0:
            raise RuntimeError(f"{image_id}: target locator did not match any element.")
        locator.first.scroll_into_view_if_needed(timeout=10000)
        locator.first.screenshot(path=str(image_path), timeout=30000)
        return "generated"

    @staticmethod
    def _bounding_union(page: Page, image_id: str, locators: list[Locator], image_path: Path) -> str:
        boxes = []
        for locator in locators:
            if locator.count() == 0:
                raise RuntimeError(f"{image_id}: one of the target cards was not found.")
            locator.first.scroll_into_view_if_needed(timeout=10000)
            box = locator.first.bounding_box()
            if box is None:
                raise RuntimeError(f"{image_id}: failed to read bounding box for target card.")
            boxes.append(box)
        min_x = min(box["x"] for box in boxes)
        min_y = min(box["y"] for box in boxes)
        max_x = max(box["x"] + box["width"] for box in boxes)
        max_y = max(box["y"] + box["height"] for box in boxes)
        page.screenshot(
            path=str(image_path),
            clip={
                "x": min_x,
                "y": min_y,
                "width": max_x - min_x,
                "height": max_y - min_y,
            },
            timeout=30000,
        )
        return "generated"

    @staticmethod
    def _card_by_title(page: Page, title: str) -> Locator:
        return page.locator("gsa-card").filter(
            has=page.locator("h4.card__title", has_text=re.compile(rf"^{re.escape(title)}$")),
        ).first

    @staticmethod
    def _detail_targets(page: Page):
        monthly_card = page.locator("gsa-card").filter(has_text="Monthly averages").first
        hourly_cards = page.locator("gsa-card").filter(has_text="Average hourly profiles")
        return {
            "site_info_cards": [
                PVAdapter._card_by_title(page, "Map data"),
                PVAdapter._card_by_title(page, "Horizon and sunpath"),
                PVAdapter._card_by_title(page, "Map"),
                PVAdapter._card_by_title(page, "PVOUT map"),
            ],
            "pv_system_cards": [
                PVAdapter._card_by_title(page, "PV system configuration"),
                PVAdapter._card_by_title(page, "Annual averages"),
            ],
            "monthly_averages": monthly_card,
            "hourly_profiles": hourly_cards.nth(0),
            "hourly_heatmap": hourly_cards.nth(1),
        }

    def _capture_images_impl(self, project_input: NormalizedProjectInput, pv_dir: Path) -> tuple[list[ImageArtifact], list[str], str]:
        pv_dir.mkdir(parents=True, exist_ok=True)
        diagnostics_dir = pv_dir / "_diagnostics"
        diagnostics_dir.mkdir(parents=True, exist_ok=True)

        messages: list[str] = []
        url = self._map_url(project_input)
        max_attempts = 3
        last_error = "Unknown PV capture error."

        if PLAYWRIGHT_BROWSERS_DIR.exists():
            os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(PLAYWRIGHT_BROWSERS_DIR))

        with sync_playwright() as playwright:
            launch_kwargs = {"headless": True}
            if PLAYWRIGHT_CHROMIUM_PATH.exists():
                launch_kwargs["executable_path"] = str(PLAYWRIGHT_CHROMIUM_PATH)
                messages.append(f"Using packaged Chromium: {PLAYWRIGHT_CHROMIUM_PATH}")
            else:
                messages.append(
                    "Packaged Chromium executable was not found; falling back to Playwright default browser lookup."
                )
            browser = playwright.chromium.launch(**launch_kwargs)
            try:
                for attempt in range(1, max_attempts + 1):
                    page = browser.new_page(viewport={"width": 1600, "height": 2200})
                    attempt_dir = diagnostics_dir / f"attempt_{attempt}"
                    attempt_messages: list[str] = [f"PV attempt {attempt}/{max_attempts} started."]
                    detail_url = ""
                    try:
                        page.goto(url, wait_until="domcontentloaded", timeout=90000)
                        attempt_messages.append(f"Opened map URL: {url}")
                        try:
                            page.wait_for_load_state("networkidle", timeout=15000)
                        except PlaywrightTimeoutError:
                            attempt_messages.append("Network idle wait timed out on map page; continuing with DOM-ready state.")

                        accept_button = page.get_by_role("button", name="Accept")
                        if accept_button.count():
                            try:
                                accept_button.first.click(timeout=3000)
                                attempt_messages.append("Accepted cookie dialog.")
                            except PlaywrightTimeoutError:
                                attempt_messages.append("Cookie dialog did not respond within timeout; continuing.")

                        self._safe_click_open_detail(page, attempt_messages)
                        page.wait_for_url("**/detail?**", timeout=45000)
                        page.wait_for_load_state("domcontentloaded", timeout=30000)
                        page.get_by_role("heading", name="SITE INFO").wait_for(timeout=30000)
                        page.get_by_role("heading", name="PV ELECTRICITY AND SOLAR RADIATION").wait_for(timeout=30000)
                        page.get_by_role("heading", name="Monthly averages").wait_for(timeout=30000)
                        page.get_by_role("heading", name="Average hourly profiles").first.wait_for(timeout=30000)
                        page.wait_for_timeout(1200)

                        targets = self._detail_targets(page)

                        images: list[ImageArtifact] = []
                        strict_jobs = [
                            ("site_info_overview", "group"),
                            ("pv_system_summary", "group"),
                            ("monthly_averages", "single"),
                            ("hourly_profiles", "single"),
                            ("hourly_heatmap", "single"),
                        ]
                        for image_id, capture_type in strict_jobs:
                            image_path = pv_dir / f"{image_id}.png"
                            if capture_type == "group":
                                source_key = "site_info_cards" if image_id == "site_info_overview" else "pv_system_cards"
                                status = self._bounding_union(page, image_id, targets[source_key], image_path)
                            else:
                                status = self._capture_locator(page, image_id, targets[image_id], image_path)
                            images.append(
                                ImageArtifact(
                                    id=image_id,
                                    title_key="section.pv_images",
                                    path=str(image_path),
                                    relative_path=str(image_path.relative_to(pv_dir.parent.parent.parent)),
                                    status=status,
                                )
                            )

                        detail_url = page.url
                        self._write_attempt_diagnostics(
                            attempt_dir,
                            page,
                            {
                                "attempt": attempt,
                                "status": "success",
                                "map_url": url,
                                "detail_url": detail_url,
                                "messages": attempt_messages,
                            },
                        )
                        messages.extend(attempt_messages)
                        messages.append(f"Captured PV charts from {detail_url}")
                        return images, messages, "captured_from_global_solar_atlas"
                    except Exception as exc:
                        last_error = str(exc)
                        attempt_messages.append(f"Attempt failed: {exc}")
                        self._write_attempt_diagnostics(
                            attempt_dir,
                            page,
                            {
                                "attempt": attempt,
                                "status": "failed",
                                "map_url": url,
                                "current_url": page.url,
                                "detail_url": detail_url,
                                "messages": attempt_messages,
                                "error": str(exc),
                            },
                        )
                        messages.extend(attempt_messages)
                        if attempt < max_attempts:
                            wait_seconds = 2 * attempt
                            messages.append(f"Retrying PV capture after {wait_seconds} seconds.")
                            time.sleep(wait_seconds)
                    finally:
                        page.close()
            finally:
                browser.close()

        messages.append(f"PV capture failed after {max_attempts} attempts. Diagnostics saved to {diagnostics_dir}.")
        messages.append(f"Last PV error: {last_error}")
        return [], messages, "capture_failed"

    def capture_images(self, project_input: NormalizedProjectInput, pv_dir: Path) -> tuple[list[ImageArtifact], list[str], str]:
        result_queue: Queue[tuple[list[ImageArtifact], list[str], str] | Exception] = Queue(maxsize=1)

        def worker() -> None:
            try:
                result_queue.put(self._capture_images_impl(project_input, pv_dir))
            except Exception as exc:  # pragma: no cover - defensive wrapper
                result_queue.put(exc)

        thread = Thread(target=worker, daemon=True)
        thread.start()
        thread.join(timeout=150)
        if thread.is_alive():
            return [], ["PV 网页截图超过 150 秒，已跳过图片返回以保证主结果先完成。"], "capture_timeout"

        result = result_queue.get()
        if isinstance(result, Exception):
            raise result
        return result

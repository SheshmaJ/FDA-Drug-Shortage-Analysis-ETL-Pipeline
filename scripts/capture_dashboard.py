#captures screenshorts from dashboard

from __future__ import annotations

import os
import time
import subprocess
from pathlib import Path

import requests
from playwright.sync_api import sync_playwright


OUT_DIR = Path("monitoring/reports")
OUT_DIR.mkdir(parents=True, exist_ok=True)

DASHBOARD_URL = "http://127.0.0.1:8501"
SCREENSHOT_PATH = OUT_DIR / "streamlit_dashboard.png"


def wait_until_up(url: str, timeout: int = 60) -> None:
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = requests.get(url, timeout=2)
            if r.status_code < 500:
                return
        except Exception:
            pass
        time.sleep(2)
    raise RuntimeError("Streamlit did not start in time.")


def main() -> None:
    # Make sure Streamlit uses DB env vars already set by GitHub Actions
    env = dict(os.environ)
    env["STREAMLIT_SERVER_HEADLESS"] = "true"

    # Start Streamlit in background
    proc = subprocess.Popen(
        ["streamlit", "run", "dashboard/app.py", "--server.port", "8501", "--server.headless", "true"],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    try:
        wait_until_up(DASHBOARD_URL)

        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            page.goto(DASHBOARD_URL, wait_until="networkidle")
            page.wait_for_timeout(3000)
            page.screenshot(path=str(SCREENSHOT_PATH), full_page=True)
            browser.close()

        print(f"Saved dashboard screenshot to: {SCREENSHOT_PATH}")

    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()

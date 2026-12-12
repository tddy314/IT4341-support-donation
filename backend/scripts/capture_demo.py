"""Capture demo screens using a disposable copy of the local database."""
import json
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import urllib.request
from contextlib import closing
from pathlib import Path

import uvicorn
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from backend.app.main import create_app

OUTPUT = ROOT / "demo-pictures"


def main():
    OUTPUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="demo-capture-") as folder:
        database = Path(folder) / "capture.db"
        source = ROOT / "backend" / "charity.db"
        if source.exists():
            with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as origin:
                with closing(sqlite3.connect(database)) as target:
                    origin.backup(target)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(
            create_app("sqlite:///" + database.as_posix()),
            host="127.0.0.1", port=port, log_level="warning"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{port}"
        captured = []
        try:
            for _ in range(100):
                try:
                    with urllib.request.urlopen(base + "/api/health", timeout=1):
                        break
                except OSError:
                    time.sleep(.15)
            else:
                raise RuntimeError("Capture server did not start")
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(
                    executable_path="C:/Program Files/Google/Chrome/Application/chrome.exe", headless=True)
                page = browser.new_page(viewport={"width": 1600, "height": 1100}, device_scale_factor=1.5)
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                data = page.request.get(base + "/api/bootstrap").json()
                if not data["rounds"]:
                    page.request.post(base + "/api/demo")
                    data = page.request.get(base + "/api/bootstrap").json()
                candidates = [r for r in data["rounds"] if r["event"]["kind"] == "disaster" and r["application_count"]]
                current = next((r for r in candidates if "[MẪU]" in r["event"]["name"]), candidates[0])
                round_id = current["id"]

                def visit(route):
                    page.goto(base + "/#/" + route)
                    page.reload()
                    page.wait_for_function("document.querySelector('#main h1') && !document.querySelector('.loading-page')")
                    page.evaluate("document.fonts.ready")

                def capture(name, locator=None):
                    page.wait_for_timeout(250)
                    path = str(OUTPUT / (name + ".png"))
                    style = ".toast-region{visibility:hidden}"
                    if locator:
                        page.locator(locator).screenshot(path=path, style=style)
                    else:
                        page.screenshot(path=path, full_page=True, style=style)
                    captured.append(name + ".png")

                visit("overview")
                capture("01-tong-quan")
                visit("events")
                capture("02-su-kien-va-dot-ho-tro")
                visit("households")
                capture("03-danh-sach-ho-gia-dinh")
                visit(f"round/{round_id}/profiles")
                capture("04-ho-so-trong-dot")
                detail = page.request.get(base + f"/api/rounds/{round_id}").json()
                application = next(a for a in detail["applications"] if a["eligible"])
                page.locator(f'[data-action="application-edit"][data-id="{application["id"]}"]').click()
                page.locator("#modal[open]").wait_for()
                page.locator("#modal-close").focus()
                page.locator("#modal-content").evaluate("e=>e.scrollTo({top:0,behavior:'instant'})")
                capture("05a-tiep-nhan-ho-so-thong-tin-ho", "#modal")
                page.locator("#modal-content").evaluate("e=>{const h=[...e.querySelectorAll('h3')].find(h=>h.textContent.includes('Nhu cầu'));e.scrollTo({top:h.closest('section').offsetTop-e.offsetTop,behavior:'instant'})}")
                capture("05b-tiep-nhan-ho-so-nhu-cau-va-thien-tai", "#modal")
                page.locator("#modal-close").click()

                visit(f"round/{round_id}/settings")
                capture("06-thiet-lap-trong-so-va-tham-so")
                page.locator('[data-action="ahp-open"]').click()
                page.locator('[data-action="ahp-compute"]').click()
                page.locator("#ahp-apply:not([disabled])").wait_for()
                page.locator("#modal-content").evaluate("e=>e.scrollTop=0")
                capture("07a-ahp-so-sanh-cap", "#modal")
                page.locator("#modal-content").evaluate("e=>e.scrollTop=e.scrollHeight")
                capture("07b-ahp-ket-qua-trong-so", "#modal")
                page.locator("#modal-close").click()

                # Compute only in the disposable database; leave the real database untouched.
                for method, filename in [("topsis", "08-xep-hang-topsis"), ("weighted_sum", "09-xep-hang-tong-diem-co-trong-so")]:
                    response = page.request.post(base + f"/api/rounds/{round_id}/rank", data={"method": method})
                    assert response.status == 201, response.text()
                    visit(f"round/{round_id}/ranking")
                    page.locator('tbody tr[data-action="result-detail"]').first.wait_for()
                    assert page.locator("#ranking-method").input_value() == method
                    capture(filename)
                page.locator('tbody tr[data-action="result-detail"]').first.click()
                page.locator("#modal[open]").wait_for()
                page.locator("#modal-close").focus()
                page.locator("#modal-content").evaluate("e=>e.scrollTo({top:0,behavior:'instant'})")
                capture("10a-chi-tiet-diem-va-can-cu", "#modal")
                page.locator("#modal-content").evaluate("e=>e.scrollTop=e.scrollHeight")
                capture("10b-hoi-dong-xet-duyet", "#modal")
                page.locator("#modal-close").click()
                visit("history")
                capture("11-lich-su-ho-tro")
                visit("method")
                capture("12-cong-thuc-danh-gia")
                assert not errors, errors
                browser.close()
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            if thread.is_alive():
                raise RuntimeError("Capture server did not shut down")
        print(json.dumps({"folder": str(OUTPUT), "screenshots": captured}, ensure_ascii=False))


if __name__ == "__main__":
    main()

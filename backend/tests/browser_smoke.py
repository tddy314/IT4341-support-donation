"""Exercise actual browser workflows against an isolated temporary database."""
import json
import socket
import sys
import tempfile
import threading
import time
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from playwright.sync_api import sync_playwright
import uvicorn

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from backend.app.main import create_app
PREVIEWS = ROOT / "docs" / "preview"
PREVIEWS.mkdir(exist_ok=True, parents=True)


def run():
    with tempfile.TemporaryDirectory(prefix="charity-browser-", dir=ROOT / "backend" / "tests") as directory:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        application = create_app("sqlite:///" + (Path(directory) / "preview.db").as_posix())
        server = uvicorn.Server(uvicorn.Config(application, host="127.0.0.1", port=port, log_level="warning"))
        server_thread = threading.Thread(target=server.run, daemon=True)
        server_thread.start()
        base = f"http://127.0.0.1:{port}"
        try:
            for _ in range(100):
                try:
                    with urllib.request.urlopen(base+"/api/health", timeout=1):
                        break
                except Exception:
                    if not server_thread.is_alive():
                        raise RuntimeError("Preview server stopped before becoming ready.")
                    time.sleep(.15)
            else:
                raise RuntimeError("Preview server not ready.")
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path="C:/Program Files/Google/Chrome/Application/chrome.exe", headless=True)
                context = browser.new_context(viewport={"width": 1440, "height": 1040}, device_scale_factor=1)
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("response", lambda response: errors.append(f"HTTP {response.status} {response.url}") if response.status >= 500 else None)
                page.goto(base)
                page.get_by_role("heading", name="Tổng quan", exact=True).wait_for()
                page.screenshot(path=str(PREVIEWS / "empty-state.png"), full_page=True)
                page.locator('[data-action="load-demo"]').click()
                page.get_by_text("Đã nạp dữ liệu giả lập cho ba loại hỗ trợ.", exact=True).wait_for()
                page.wait_for_function("document.querySelectorAll('.round-row').length > 0")
                page.screenshot(path=str(PREVIEWS / "overview-desktop.png"), full_page=True, style=".toast-region{visibility:hidden}")
                data = page.request.get(base+"/api/bootstrap").json()
                current = next(r for r in data["rounds"] if r["event"]["kind"] == "disaster")
                today = data["today"]
                page.goto(base+f"/#/round/{current['id']}/profiles")
                page.get_by_role("heading", name=current["name"], exact=True).wait_for()
                page.locator('[data-action="application-new"]').first.click()
                form = page.locator('form[data-form="application"]')
                form.locator("#household_choice").select_option("new")
                values = {
                    "household_code": "QA001", "household_name": "Hộ kiểm thử giao diện", "household_area": "Xã Minh An",
                    "household_address": "Địa chỉ giả lập", "members": "4", "members_before": "4", "dependents": "3",
                    "income": "1200000", "income_before": "5000000", "reserve": "0", "monthly_cost": "5000000",
                    "deadline": (date.fromisoformat(today)+timedelta(days=3)).isoformat(),
                    "asset_before": "100000000", "asset_loss": "50000000", "injured": "1", "deceased": "0",
                    "source": "Hồ sơ giả lập kiểm thử giao diện", "notes": "Được tạo bởi kiểm thử tự động.",
                }
                for key, value in values.items():
                    form.locator("#"+key).fill(value)
                for index, row in enumerate(form.locator(".need-row").all()):
                    row.locator('[name="need_required"]').fill("4" if index == 2 else "7")
                    row.locator('[name="need_available"]').fill("1")
                form.locator('[name="verified"]').check()
                form.locator('[name="history_verified"]').check()
                page.screenshot(path=str(PREVIEWS / "application-form.png"))
                form.locator('[type="submit"]').click()
                page.wait_for_function("!document.querySelector('#modal').open")
                page.get_by_text("Hộ kiểm thử giao diện", exact=True).wait_for()
                detail = page.request.get(base+f"/api/rounds/{current['id']}").json()
                app = next(a for a in detail["applications"] if a["household"]["code"] == "QA001")
                page.locator(f'[data-action="application-edit"][data-id="{app["id"]}"]').click()
                page.locator("#reserve").fill("1000000")
                page.locator('form[data-form="application"] [type="submit"]').click()
                page.wait_for_function("!document.querySelector('#modal').open")
                page.locator('[data-action="rank"]').click()
                page.wait_for_url("**/ranking")
                page.get_by_role("heading", name="Bảng xếp hạng ưu tiên").wait_for()
                page.screenshot(path=str(PREVIEWS / "ranking-desktop.png"), full_page=True, style=".toast-region{visibility:hidden}")
                assert page.locator('tbody tr[data-action="result-detail"]').count() == 11
                with page.expect_download() as download_info:
                    page.get_by_role("link", name="Xuất CSV").click()
                download = download_info.value
                download.save_as(str(Path(directory)/"ranking.csv"))
                assert (Path(directory)/"ranking.csv").read_bytes().startswith(b"\xef\xbb\xbf")
                first_id = page.locator('tbody tr[data-action="result-detail"]').first.get_attribute("data-id")
                page.locator(f'[data-action="result-detail"][data-id="{first_id}"]').click()
                page.locator("#decision-note").fill("Đủ căn cứ theo hồ sơ đã xác minh.")
                received_before = page.request.get(base+"/api/bootstrap").json()["stats"]["received"]
                page.locator('[data-action="decision-approve"]').click()
                page.wait_for_function("!document.querySelector('#modal').open")
                assert page.request.get(base+"/api/bootstrap").json()["stats"]["received"] == received_before
                page.goto(base+f"/#/round/{current['id']}/settings")
                page.get_by_role("heading", name="Mức quan trọng của các tiêu chí").wait_for()
                page.locator('[data-action="ahp-open"]').click()
                page.locator('[data-action="ahp-compute"]').click()
                page.locator("#ahp-apply:not([disabled])").wait_for()
                page.locator("#ahp-apply").click()
                assert page.locator("#weight-income").input_value() == "12.5"
                page.locator('#settings-form [type="submit"]').click()
                page.get_by_text("Đã lưu thiết lập. Các lần tính cũ vẫn được giữ nguyên.", exact=True).wait_for()
                page.locator('[data-action="rank"]').click()
                page.wait_for_url("**/ranking")
                page.get_by_role("heading", name="Bảng xếp hạng ưu tiên").wait_for()
                assert page.locator("#run-selector option").count() == 2
                topsis_run_id = page.locator("#run-selector").input_value()
                page.locator("#ranking-method").select_option("weighted_sum")
                page.get_by_text("Đã chọn phương pháp mới.", exact=False).wait_for()
                page.locator('[data-action="rank"]').click()
                page.wait_for_function("document.querySelectorAll('#run-selector option').length === 3")
                weighted_run = page.request.get(base+f"/api/rounds/{current['id']}").json()["latest_run"]
                assert weighted_run["snapshot"]["method_id"] == "weighted_sum"
                assert page.locator('thead').inner_text().find("HẠNG TOPSIS (ĐỐI CHIẾU)") >= 0
                assert page.locator('tbody tr[data-action="result-detail"]').evaluate_all(
                    "rows=>rows.map(r=>Number(r.dataset.id))") == [r["id"] for r in weighted_run["results"]]
                assert page.locator('tbody .score-cell strong').all_text_contents() == [
                    f"{r['weighted_score']:.4f}" for r in weighted_run["results"]]
                with page.expect_download() as weighted_download:
                    page.get_by_role("link", name="Xuất CSV").click()
                weighted_download.value.save_as(str(Path(directory)/"weighted.csv"))
                assert "Tổng điểm có trọng số" in (Path(directory)/"weighted.csv").read_text(encoding="utf-8-sig")
                page.locator("#run-selector").select_option(topsis_run_id)
                page.wait_for_function("document.querySelector('#ranking-method').value === 'topsis'")
                assert "ĐIỂM TOPSIS" in page.locator('thead').inner_text()
                page.locator("#run-selector").select_option(str(weighted_run["id"]))
                page.wait_for_function("document.querySelector('#ranking-method').value === 'weighted_sum'")
                page.screenshot(path=str(PREVIEWS / "ranking-desktop.png"), full_page=True, style=".toast-region{visibility:hidden}")
                page.goto(base+"/#/history")
                page.get_by_role("heading", name="Lịch sử hỗ trợ", exact=True).wait_for()
                page.locator('[data-action="support-new"]').click()
                form = page.locator('form[data-form="support"]')
                form.locator("#household_id").select_option(str(app["household_id"]))
                form.locator("#event_id").select_option(str(current["event_id"]))
                form.locator("#support_round_id").select_option(str(current["id"]))
                form.locator("#received_on").fill(today)
                form.locator("#content").fill("Bàn giao nhu yếu phẩm giả lập.")
                form.locator('[type="submit"]').click()
                page.wait_for_function("!document.querySelector('#modal').open")
                page.get_by_text("Bàn giao nhu yếu phẩm giả lập.", exact=True).wait_for()
                updated = page.request.get(base+f"/api/rounds/{current['id']}").json()
                assert updated["latest_run"]["stale"]
                assert next(a for a in updated["applications"] if a["id"] == app["id"])["features"]["history"] == 0
                page.goto(base+"/#/events")
                page.get_by_role("heading", name="Sự kiện & đợt hỗ trợ", exact=True).wait_for()
                page.locator('[data-action="event-new"]').click()
                page.locator("#kind").select_option("epidemic")
                page.locator("#name").fill("Sự kiện dịch bệnh kiểm thử")
                page.locator("#area").fill("Xã Minh An")
                page.locator('form[data-form="event"] [type="submit"]').click()
                page.wait_for_function("!document.querySelector('#modal').open")
                page.get_by_role("heading", name="Sự kiện dịch bệnh kiểm thử", exact=True).wait_for()
                data = page.request.get(base+"/api/bootstrap").json()
                event = next(e for e in data["events"] if e["name"] == "Sự kiện dịch bệnh kiểm thử")
                page.locator(f'[data-action="round-new"][data-id="{event["id"]}"]').click()
                page.locator("#name").fill("Đợt kiểm thử giao diện")
                page.locator("#target_count").fill("3")
                page.locator('form[data-form="round"] [type="submit"]').click()
                page.wait_for_function("!document.querySelector('#modal').open")
                page.get_by_role("heading", name="Đợt kiểm thử giao diện", exact=True).wait_for()
                page.locator('[data-action="application-new"]').first.click()
                assert page.locator("#affected").count() == 1
                assert page.locator("#asset_before").count() == 0
                page.locator("#modal-close").click()
                # Exercise every page at phone width; horizontal table scroll is intentional.
                page.set_viewport_size({"width": 390, "height": 844})
                for path in ["overview", "events", "households", "history", "method", f"round/{current['id']}/profiles", f"round/{current['id']}/ranking", f"round/{current['id']}/settings"]:
                    page.goto(base+"/#/"+path)
                    page.wait_for_timeout(250)
                    page.wait_for_function("document.querySelectorAll('.loading-page').length === 0")
                    overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
                    if overflow:
                        page.screenshot(path=str(PREVIEWS / "mobile-overflow.png"), full_page=True)
                        offenders = page.evaluate("[...document.querySelectorAll('body *')].filter(e => { const r=e.getBoundingClientRect(); return r.right>innerWidth+1 && r.width>0 && getComputedStyle(e).position!=='fixed'; }).slice(0,20).map(e => ({tag:e.tagName, cls:e.className, width:e.getBoundingClientRect().width, right:e.getBoundingClientRect().right}))")
                        raise AssertionError(f"Page overflow at mobile width: {path}, {offenders}")
                    if path == "overview":
                        page.screenshot(path=str(PREVIEWS / "overview-mobile.png"), full_page=True, style=".toast-region{visibility:hidden}")
                page.goto(base+"/#/overview")
                page.locator("#menu-toggle").click()
                page.locator('#navigation a[href="#/history"]').click()
                page.get_by_role("heading", name="Lịch sử hỗ trợ", exact=True).wait_for()
                assert "open" not in page.locator("#sidebar").get_attribute("class")
                assert not errors, errors
                print(json.dumps({"status": "passed", "desktop": "1440x1040", "mobile": "390x844",
                                  "flows": ["empty/demo", "create/edit application", "TOPSIS", "CSV", "approval",
                                            "AHP", "historical ranking", "actual receipt", "event/round", "dynamic forms",
                                            "mobile overflow", "mobile navigation"],
                                  "browser_errors": errors}, ensure_ascii=False))
                browser.close()
        finally:
            server.should_exit = True
            server_thread.join(timeout=10)
            if server_thread.is_alive():
                raise RuntimeError("The test server did not shut down cleanly.")


if __name__ == "__main__":
    run()

r"""Create one clearly labeled sample flood event through the running local API.

Run from the project root:
    .venv\Scripts\python.exe -X utf8 backend/scripts/create_sample_event.py
"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.app.schemas import ApplicationInput

EVENT_NAME = "[MẪU] Hỗ trợ hộ dân sau bão lũ tại xã An Bình"
AREA = "Xã An Bình (giả lập)"
SOURCE = "Dữ liệu giả lập phục vụ học tập; xác minh được mô phỏng, không phải hồ sơ thực."

# Monetary amounts in this table are millions of VND, converted before submission.
# All needs use the same seven-day horizon. Shelter is measured in safe places/persons.
HOUSEHOLDS = [
    dict(name="Nguyễn Văn An", p=5, dep=3, income=2, before=4, reserve=.5, cost=6,
         assets=120, loss=90, injured=1, deceased=0, food=1, water=2, shelter=0, due=0,
         note="Thu nhập thấp từ trước bão, nhà hư hỏng nặng, chưa có nơi ở an toàn.", receipt=None),
    dict(name="Trần Thị Bình", p=4, dep=3, income=1.2, before=2.5, reserve=0, cost=5,
         assets=60, loss=36, injured=0, deceased=0, food=2, water=2, shelter=2, due=1,
         note="Hộ đơn thân, nhiều người phụ thuộc, không có nguồn dự phòng.", receipt=None),
    dict(name="Lê Văn Cường", p=4, dep=1, income=18, before=25, reserve=100, cost=10,
         assets=800, loss=480, injured=0, deceased=0, food=7, water=7, shelter=4, due=14,
         note="Thiệt hại tài sản lớn nhưng còn thu nhập và dự phòng để tự trang trải.", receipt=None),
    dict(name="Phạm Thị Dung", p=6, dep=4, income=3, before=6, reserve=1, cost=7,
         assets=150, loss=105, injured=2, deceased=0, food=1, water=1, shelter=2, due=0,
         note="Gia đình đông người, hai người bị thương, sinh hoạt và nơi ở thiếu hụt.", receipt=2),
    dict(name="Hoàng Văn Hải", p=3, dep=2, income=1.5, before=2, reserve=.2, cost=4,
         assets=40, loss=8, injured=0, deceased=0, food=2, water=3, shelter=3, due=2,
         note="Nghèo trước thiên tai; thiệt hại trực tiếp ít nhưng khả năng phục hồi thấp.", receipt=35),
    dict(name="Đỗ Thị Hạnh", p=5, dep=3, income=4, before=8, reserve=2, cost=6,
         assets=200, loss=140, injured=1, deceased=1, food=2, water=2, shelter=1, due=0,
         note="Một người tử vong, một người khác bị thương; chưa ổn định chỗ ở.", receipt=None),
    dict(name="Bùi Văn Khánh", p=4, dep=2, income=5, before=7, reserve=5, cost=6,
         assets=180, loss=54, injured=0, deceased=0, food=4, water=5, shelter=4, due=7,
         note="Thiệt hại vừa, vẫn có nơi ở an toàn và một phần thu nhập.", receipt=10),
    dict(name="Vũ Thị Lan", p=2, dep=1, income=.8, before=1.5, reserve=0, cost=3,
         assets=30, loss=24, injured=1, deceased=0, food=0, water=1, shelter=0, due=0,
         note="Hai thành viên cao tuổi, một người bị thương, chưa có chỗ ở an toàn.", receipt=None),
    dict(name="Đặng Văn Minh", p=5, dep=2, income=9, before=12, reserve=15, cost=7,
         assets=250, loss=125, injured=0, deceased=0, food=5, water=6, shelter=3, due=10,
         note="Thiệt hại một phần nhà ở; còn nguồn dự phòng và sinh kế.", receipt=None),
    dict(name="Ngô Thị Ngọc", p=4, dep=3, income=2, before=4, reserve=.5, cost=5,
         assets=80, loss=56, injured=0, deceased=0, food=1, water=2, shelter=1, due=1,
         note="Nhiều người phụ thuộc; đã được duyệt hỗ trợ nhưng chưa bàn giao.", receipt=None),
]


def main():
    base = "http://127.0.0.1:8000"
    with httpx.Client(base_url=base, timeout=30, trust_env=False) as client:
        def get(path):
            response = client.get("/api" + path)
            response.raise_for_status()
            return response.json()

        def post(path, payload):
            response = client.post("/api" + path, json=payload)
            response.raise_for_status()
            return response.json()

        bootstrap = get("/bootstrap")
        existing = next((e for e in bootstrap["events"] if e["name"] == EVENT_NAME), None)
        if existing:
            rounds = [r for r in bootstrap["rounds"] if r["event_id"] == existing["id"]]
            print(json.dumps({"status": "already_exists", "event_id": existing["id"],
                              "rounds": [{"id": r["id"], "profiles": r["application_count"]} for r in rounds]}, ensure_ascii=False))
            return

        codes = {h["code"] for h in bootstrap["households"]}
        if any(f"BLMAU{i:02}" in codes for i in range(1, 11)):
            raise RuntimeError("Mã hộ BLMAU đã tồn tại; dừng để tránh sửa dữ liệu đang có.")

        today = date.fromisoformat(bootstrap["today"])
        applications = []
        for index, h in enumerate(HOUSEHOLDS, 1):
            payload = {
                "household": {"code": f"BLMAU{index:02}", "name": h["name"], "area": AREA,
                              "address": f"Địa chỉ giả lập số {index}, thôn Bình Minh", "phone": ""},
                "data": {
                    "members": h["p"], "members_before": h["p"] + h["deceased"], "dependents": h["dep"],
                    "income": h["income"] * 1_000_000, "income_before": h["before"] * 1_000_000,
                    "reserve": h["reserve"] * 1_000_000, "monthly_cost": h["cost"] * 1_000_000,
                    "deadline": (today + timedelta(days=h["due"])).isoformat(),
                    "asset_before": h["assets"] * 1_000_000, "asset_loss": h["loss"] * 1_000_000,
                    "injured": h["injured"], "deceased": h["deceased"],
                    "needs": [
                        {"label": "Lương thực trong 7 ngày", "unit": "ngày đủ cho cả hộ", "required": 7, "available": h["food"]},
                        {"label": "Nước sạch trong 7 ngày", "unit": "ngày đủ cho cả hộ", "required": 7, "available": h["water"]},
                        {"label": "Chỗ ở an toàn trong 7 ngày", "unit": "người", "required": h["p"], "available": h["shelter"]},
                    ],
                },
                "verified": True, "history_verified": True, "source": SOURCE,
                "notes": "[GIẢ LẬP] " + h["note"],
            }
            applications.append(ApplicationInput.model_validate(payload).model_dump(mode="json", exclude_none=True))

        event = post("/events", {"name": EVENT_NAME, "kind": "disaster", "area": AREA,
                                 "happened_on": (today - timedelta(days=45)).isoformat(),
                                 "description": "DỮ LIỆU GIẢ LẬP. Tình huống bão lũ tại địa bàn hư cấu; dùng để thử nhập hồ sơ, lịch sử và xếp hạng, không phản ánh một thiên tai có thật."})
        support_round = post("/rounds", {"event_id": event["id"], "name": "Đợt mẫu · Hỗ trợ phục hồi sau bão lũ",
                                         "evaluation_date": today.isoformat(), "target_count": 5, "scope": AREA})
        created = []
        for h, payload in zip(HOUSEHOLDS, applications):
            application = post(f"/rounds/{support_round['id']}/applications", payload)
            created.append(application)
            if h["receipt"] is not None:
                post("/supports", {"household_id": application["household_id"], "event_id": event["id"],
                                   "received_on": (today - timedelta(days=h["receipt"])).isoformat(),
                                   "status": "received", "provider": "Quỹ Đồng Hành (giả lập)",
                                   "content": "[GIẢ LẬP] Đã bàn giao gói nhu yếu phẩm trong cùng sự kiện trước đợt xét hiện tại.", "source": SOURCE})
        post("/supports", {"household_id": created[-1]["household_id"], "event_id": event["id"],
                           "received_on": today.isoformat(), "status": "approved", "provider": "Quỹ Đồng Hành (giả lập)",
                           "content": "[GIẢ LẬP] Đã duyệt gói nhu yếu phẩm, chưa bàn giao; không tính là thực nhận.", "source": SOURCE})

        detail = get(f"/rounds/{support_round['id']}")
        assert len(detail["applications"]) == 10
        assert all(a["eligible"] for a in detail["applications"])
        by_code = {a["household"]["code"]: a for a in detail["applications"]}
        assert by_code["BLMAU01"]["features"]["deprivation"] > .8
        assert by_code["BLMAU04"]["calculation"]["days_since_received"] == 2
        assert by_code["BLMAU10"]["calculation"]["last_received"] is None
        print(json.dumps({"status": "created", "event_id": event["id"], "round_id": support_round["id"],
                          "households": len(created), "eligible": 10, "actual_receipts": 3, "approved_not_received": 1,
                          "url": f"{base}/#/round/{support_round['id']}/profiles"}, ensure_ascii=False))


if __name__ == "__main__":
    main()

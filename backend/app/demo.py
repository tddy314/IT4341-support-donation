"""Explicitly loaded synthetic records; never populated on application startup."""
import random
from datetime import date, timedelta

from sqlalchemy import select

from .catalog import DEFAULT_CONFIG, default_weights
from .models import Application, Event, Household, Round, SupportRecord


def create_demo(db, today):
    if db.scalar(select(Event.id).limit(1)) is not None or db.scalar(select(Household.id).limit(1)) is not None:
        raise ValueError("Chỉ nạp dữ liệu minh họa khi cơ sở dữ liệu chưa có sự kiện hoặc hộ gia đình.")
    rng = random.Random(4341)
    names = [
        "Nguyễn Thị An", "Trần Văn Bình", "Lê Thị Cúc", "Phạm Văn Dũng",
        "Hoàng Thị Hà", "Đặng Văn Hải", "Bùi Thị Hạnh", "Võ Văn Hiếu",
        "Ngô Thị Hoa", "Đỗ Văn Hùng", "Hồ Thị Lan", "Dương Văn Lâm",
        "Nguyễn Thị Liên", "Trần Văn Long", "Lê Thị Mai", "Phạm Văn Minh",
        "Hoàng Thị Nga", "Đặng Văn Nam", "Bùi Thị Ngọc", "Võ Văn Phúc",
        "Ngô Thị Quỳnh", "Đỗ Văn Sơn", "Hồ Thị Tâm", "Dương Văn Thành",
        "Nguyễn Thị Thảo", "Trần Văn Thiện", "Lê Thị Thu", "Phạm Văn Toàn",
        "Hoàng Thị Trang", "Đặng Văn Trung", "Bùi Thị Tuyết", "Võ Văn Việt",
    ]
    households = []
    for index, name in enumerate(names):
        household = Household(
            code=f"HG{index+1:03d}", name=name,
            area=["Xã Minh An", "Xã Tân Lập", "Phường Hòa Bình"][index % 3],
            address=f"Tổ {index % 6+1} · địa chỉ minh họa", phone="",
        )
        db.add(household)
        households.append(household)
    db.flush()
    event_specs = [
        ("disaster", "Khắc phục ảnh hưởng bão lũ", "Khu vực Minh An – Tân Lập", 0),
        ("epidemic", "Đồng hành cùng hộ bị ảnh hưởng dịch bệnh", "Khu vực Hòa Bình", 10),
        ("hardship", "Chương trình hỗ trợ sinh hoạt", "Minh An – Tân Lập – Hòa Bình", 20),
    ]
    for kind, title, area, offset in event_specs:
        event = Event(name=title, kind=kind, area=area, happened_on=today-timedelta(days=70),
                      description="DỮ LIỆU GIẢ LẬP · Chỉ dùng minh họa và kiểm thử, không đại diện hồ sơ thực tế.")
        db.add(event)
        db.flush()
        old_round = Round(event_id=event.id, name="Đợt 1 · Hỗ trợ ban đầu",
                          evaluation_date=today-timedelta(days=45), target_count=4, scope="",
                          config=dict(DEFAULT_CONFIG), weights=default_weights(kind))
        current_round = Round(event_id=event.id, name="Đợt 2 · Xét duyệt bổ sung",
                              evaluation_date=today, target_count=5, scope="",
                              config=dict(DEFAULT_CONFIG), weights=default_weights(kind))
        db.add_all([old_round, current_round])
        db.flush()
        for index in range(12):
            household = households[(offset+index) % len(households)]
            members = rng.randint(2, 7)
            deceased = 1 if kind == "disaster" and index == 3 else 0
            raw = {
                "members": members, "members_before": members+deceased,
                "dependents": rng.randint(1, members),
                "income": rng.choice([1200000, 2400000, 3800000, 6000000, 8500000, 12000000]),
                "income_before": rng.choice([4000000, 6500000, 9000000]),
                "reserve": rng.choice([0, 500000, 1500000, 4000000, 15000000]),
                "monthly_cost": members*1500000,
                "deadline": (today+timedelta(days=rng.choice([0, 2, 5, 10, 20, 35]))).isoformat(),
                "needs": [
                    {"label": "Lương thực", "unit": "ngày", "required": 7, "available": rng.randint(0, 7)},
                    {"label": "Nước sạch", "unit": "ngày", "required": 7, "available": rng.randint(1, 7)},
                    {"label": "Chỗ ở an toàn", "unit": "chỗ", "required": members, "available": rng.randint(0, members)},
                ],
                "asset_before": None, "asset_loss": None, "injured": None, "deceased": None,
                "affected": None, "stopped_days": None,
            }
            if kind == "disaster":
                before = rng.choice([60000000, 120000000, 200000000, 350000000])
                raw.update(asset_before=before, asset_loss=before*rng.choice([0, .15, .4, .7, .9]),
                           injured=min(rng.randint(0, 2), members), deceased=deceased)
            elif kind == "epidemic":
                raw.update(affected=rng.randint(1, members), stopped_days=rng.choice([3, 10, 20, 35, 50]))
            app = Application(
                round_id=current_round.id, household_id=household.id, data=raw,
                verified=index != 11, history_verified=index != 10,
                source="Bộ hồ sơ GIẢ LẬP của nhóm 6",
                notes="Dữ liệu tổng hợp để minh họa cách tính. Chưa dùng để xét duyệt thực tế.",
            )
            db.add(app)
            if index < 6:
                old_raw = {**raw, "deadline": (old_round.evaluation_date+timedelta(days=3)).isoformat()}
                db.add(Application(round_id=old_round.id, household_id=household.id, data=old_raw,
                                   verified=True, history_verified=True, source="Dữ liệu GIẢ LẬP",
                                   decision="approved" if index < 4 else "pending"))
            if index in [0, 2, 4, 6, 8]:
                db.add(SupportRecord(
                    household_id=household.id, event_id=event.id, round_id=old_round.id,
                    received_on=today-timedelta(days=[38, 25, 14, 7, 2][index//2]),
                    status="received", provider="Quỹ Đồng Hành (minh họa)",
                    content="Nhu yếu phẩm và hỗ trợ sinh hoạt · bản ghi giả lập", source="Biên nhận GIẢ LẬP",
                ))
            if index == 1:
                db.add(SupportRecord(
                    household_id=household.id, event_id=event.id, round_id=old_round.id,
                    received_on=today-timedelta(days=5), status="approved",
                    provider="Quỹ Đồng Hành (minh họa)", content="Đã duyệt, chưa bàn giao · GIẢ LẬP",
                    source="Quyết định GIẢ LẬP",
                ))
    db.commit()
    return {"households": len(households), "events": 3, "rounds": 6, "applications": 54}

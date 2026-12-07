import hashlib
import json
from datetime import date, datetime

from sqlalchemy import select

from .models import Application, Event, Household, Round, SupportRecord
from .ranking import calculate_features


def serialize(item):
    result = {}
    for column in item.__table__.columns:
        value = getattr(item, column.key)
        result[column.key] = value.isoformat() if isinstance(value, (date, datetime)) else value
    return result


def round_context(db, round_id):
    support_round = db.get(Round, round_id)
    event = db.get(Event, support_round.event_id)
    apps = list(db.scalars(select(Application).where(Application.round_id == round_id).order_by(Application.id)))
    households = {h.id: h for h in db.scalars(select(Household))}
    receipts = list(db.scalars(select(SupportRecord).where(
        SupportRecord.event_id == event.id,
        SupportRecord.status == "received",
        SupportRecord.received_on <= support_round.evaluation_date,
    ).order_by(SupportRecord.received_on, SupportRecord.id)))
    last = {}
    for receipt in receipts:
        last[receipt.household_id] = receipt.received_on
    scopes = {x.strip().casefold() for x in support_round.scope.split(";") if x.strip()}
    profiles = []
    for app in apps:
        household = households[app.household_id]
        features, calculation = calculate_features(
            app.data, support_round.config, support_round.evaluation_date, last.get(household.id)
        )
        if not app.history_verified:
            features["history"] = None
        reasons = []
        if not app.verified:
            reasons.append("Chưa xác minh hồ sơ")
        if not app.history_verified:
            reasons.append("Chưa xác minh lịch sử")
        if scopes and household.area.strip().casefold() not in scopes:
            reasons.append("Ngoài địa bàn xét duyệt")
        profiles.append({
            **serialize(app), "household": serialize(household), "features": features,
            "calculation": calculation, "eligible": not reasons, "excluded_reasons": reasons,
        })
    # Decisions do not change model inputs. Identity, verified data and actual receipts do.
    source = {
        "round": serialize(support_round), "event": serialize(event),
        "applications": [{
            key: value for key, value in profile.items()
            if key not in {"decision", "decision_note", "updated_at"}
        } for profile in profiles],
        "receipts": [serialize(receipt) for receipt in receipts],
    }
    digest = hashlib.sha256(json.dumps(source, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    return support_round, event, profiles, digest


def validate_kind_data(kind, raw):
    required = {
        "disaster": ["asset_before", "asset_loss", "injured", "deceased"],
        "epidemic": ["affected", "stopped_days"],
        "hardship": [],
    }[kind]
    if any(raw.get(key) is None for key in required):
        raise ValueError("Cần nhập đủ dữ liệu riêng của loại hỗ trợ; dữ liệu chưa biết không được mặc định là 0.")


def export_cell(value):
    value = str(value)
    return "'" + value if value.startswith(("=", "+", "-", "@", "\t", "\r")) else value

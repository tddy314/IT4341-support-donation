import csv
import io
import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .catalog import DEFAULT_CONFIG, KINDS, criteria_for, default_weights
from .database import Base, connect_database
from .demo import create_demo
from .models import Application, Event, Household, RankingRun, Round, SupportRecord
from .ranking import normalize_weights, rank_profiles
from .schemas import ApplicationInput, DecisionInput, EventInput, HouseholdInput, RankInput, RoundInput, SupportInput
from .services import export_cell, round_context, serialize, validate_kind_data


def today_vn():
    return datetime.now(timezone(timedelta(hours=7))).date()


def create_app(database_url=None):
    engine, session_factory = connect_database(database_url or os.getenv("CHARITY_DATABASE_URL"))

    @asynccontextmanager
    async def lifespan(_):
        Base.metadata.create_all(engine)
        yield
        engine.dispose()

    app = FastAPI(title="Đồng Hành · Hệ trợ giúp quyết định", version="1.0.0", lifespan=lifespan)
    app.state.session_factory = session_factory

    def get_db():
        with session_factory() as session:
            yield session

    def require(db, model, key):
        item = db.get(model, key)
        if item is None:
            raise HTTPException(404, "Không tìm thấy dữ liệu.")
        return item

    def commit(db):
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, "Mã hộ đã tồn tại hoặc hộ đã có hồ sơ trong đợt này.") from None

    def run_dict(db, run, current_hash=None):
        if run is None:
            return None
        result = serialize(run)
        if current_hash is None:
            current_hash = round_context(db, run.round_id)[3]
        result["stale"] = current_hash != run.source_hash
        # Approval is operational data, not a mutation to the saved ranking.
        decisions = {a.id: {"decision": a.decision, "decision_note": a.decision_note}
                     for a in db.scalars(select(Application).where(Application.round_id == run.round_id))}
        result["results"] = [{**row, **decisions.get(row["id"], {})} for row in run.results]
        return result

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/bootstrap")
    def bootstrap(db=Depends(get_db)):
        events = list(db.scalars(select(Event).order_by(Event.id.desc())))
        rounds = list(db.scalars(select(Round).order_by(Round.evaluation_date.desc(), Round.id.desc())))
        households = list(db.scalars(select(Household).order_by(Household.code)))
        apps = list(db.scalars(select(Application)))
        supports = list(db.scalars(select(SupportRecord).order_by(SupportRecord.received_on.desc(), SupportRecord.id.desc())))
        event_map = {e.id: e for e in events}
        household_map = {h.id: h for h in households}
        return {
            "today": today_vn().isoformat(), "kinds": KINDS,
            "criteria": {kind: criteria_for(kind) for kind in KINDS},
            "default_weights": {kind: default_weights(kind) for kind in KINDS}, "default_config": DEFAULT_CONFIG,
            "stats": {"households": len(households), "events": len(events), "rounds": len(rounds),
                      "applications": len(apps), "verified": sum(a.verified and a.history_verified for a in apps),
                      "received": sum(s.status == "received" for s in supports),
                      "approved": sum(a.decision == "approved" for a in apps)},
            "events": [{**serialize(e), "round_count": sum(r.event_id == e.id for r in rounds)} for e in events],
            "rounds": [{
                **serialize(r), "event": serialize(event_map[r.event_id]),
                "application_count": sum(a.round_id == r.id for a in apps),
                "verified_count": sum(a.round_id == r.id and a.verified and a.history_verified for a in apps),
            } for r in rounds],
            "households": [{
                **serialize(h), "application_count": sum(a.household_id == h.id for a in apps),
                "support_count": sum(s.household_id == h.id and s.status == "received" for s in supports),
            } for h in households],
            "supports": [{
                **serialize(s), "event": serialize(event_map[s.event_id]),
                "household": serialize(household_map[s.household_id]),
            } for s in supports],
            "is_demo": any(e.description.startswith("DỮ LIỆU GIẢ LẬP") for e in events),
        }

    @app.post("/api/demo", status_code=201)
    def demo(db=Depends(get_db)):
        try:
            return create_demo(db, today_vn())
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from None

    @app.post("/api/events", status_code=201)
    def add_event(payload: EventInput, db=Depends(get_db)):
        event = Event(**payload.model_dump())
        db.add(event)
        commit(db)
        return serialize(event)

    @app.post("/api/rounds", status_code=201)
    def add_round(payload: RoundInput, db=Depends(get_db)):
        event = require(db, Event, payload.event_id)
        if payload.evaluation_date < event.happened_on:
            raise HTTPException(422, "Ngày đánh giá phải từ ngày bắt đầu sự kiện/chương trình.")
        weights = payload.weights if payload.weights is not None else default_weights(event.kind)
        try:
            normalize_weights(weights, criteria_for(event.kind))
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        item = Round(**payload.model_dump(exclude={"weights"}), weights=weights)
        db.add(item)
        commit(db)
        return serialize(item)

    @app.put("/api/rounds/{round_id}")
    def update_round(round_id: int, payload: RoundInput, db=Depends(get_db)):
        item = require(db, Round, round_id)
        if payload.event_id != item.event_id:
            raise HTTPException(422, "Đợt hỗ trợ giữ nguyên sự kiện đã liên kết.")
        event = require(db, Event, item.event_id)
        if payload.evaluation_date < event.happened_on:
            raise HTTPException(422, "Ngày đánh giá phải từ ngày bắt đầu sự kiện/chương trình.")
        values = payload.model_dump()
        values["weights"] = payload.weights if payload.weights is not None else item.weights
        try:
            normalize_weights(values["weights"], criteria_for(event.kind))
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        for key, value in values.items():
            setattr(item, key, value)
        commit(db)
        return serialize(item)

    @app.get("/api/rounds/{round_id}")
    def get_round(round_id: int, db=Depends(get_db)):
        require(db, Round, round_id)
        item, event, profiles, digest = round_context(db, round_id)
        latest = db.scalar(select(RankingRun).where(RankingRun.round_id == round_id).order_by(RankingRun.id.desc()).limit(1))
        runs = list(db.scalars(select(RankingRun).where(RankingRun.round_id == round_id).order_by(RankingRun.id.desc())))
        return {
            "round": serialize(item), "event": serialize(event), "applications": profiles,
            "criteria": criteria_for(event.kind), "latest_run": run_dict(db, latest, digest),
            "runs": [{"id": r.id, "created_at": r.created_at.isoformat(), "count": len(r.results),
                      "method": r.snapshot.get("method", "TOPSIS")} for r in runs],
        }

    @app.post("/api/households", status_code=201)
    def add_household(payload: HouseholdInput, db=Depends(get_db)):
        item = Household(**payload.model_dump())
        db.add(item)
        commit(db)
        return serialize(item)

    @app.put("/api/households/{household_id}")
    def update_household(household_id: int, payload: HouseholdInput, db=Depends(get_db)):
        item = require(db, Household, household_id)
        for key, value in payload.model_dump().items():
            setattr(item, key, value)
        commit(db)
        return serialize(item)

    @app.get("/api/households/{household_id}")
    def get_household(household_id: int, db=Depends(get_db)):
        item = require(db, Household, household_id)
        apps = list(db.scalars(select(Application).where(Application.household_id == household_id)))
        histories = list(db.scalars(select(SupportRecord).where(SupportRecord.household_id == household_id).order_by(SupportRecord.received_on.desc())))
        return {
            "household": serialize(item),
            "applications": [{**serialize(a), "round": serialize(db.get(Round, a.round_id))} for a in apps],
            "history": [{**serialize(s), "event": serialize(db.get(Event, s.event_id))} for s in histories],
        }

    def save_application(db, support_round, payload, existing=None):
        event = require(db, Event, support_round.event_id)
        raw = payload.data.model_dump(mode="json")
        try:
            validate_kind_data(event.kind, raw)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        if payload.household_id:
            household = require(db, Household, payload.household_id)
        else:
            if db.scalar(select(Household.id).where(Household.code == payload.household.code)) is not None:
                raise HTTPException(409, "Mã hộ đã tồn tại. Hãy chọn hộ từ danh sách.")
            household = Household(**payload.household.model_dump())
            db.add(household)
            db.flush()
        if existing and existing.household_id != household.id:
            raise HTTPException(422, "Hồ sơ giữ nguyên hộ gia đình đã liên kết.")
        duplicate = db.scalar(select(Application).where(
            Application.round_id == support_round.id, Application.household_id == household.id))
        if duplicate is not None and (existing is None or duplicate.id != existing.id):
            raise HTTPException(409, "Hộ này đã có hồ sơ trong đợt.")
        item = existing or Application(round_id=support_round.id, household_id=household.id)
        item.data = raw
        item.verified = payload.verified
        item.history_verified = payload.history_verified
        item.source = payload.source
        item.notes = payload.notes
        db.add(item)
        commit(db)
        return serialize(item)

    @app.post("/api/rounds/{round_id}/applications", status_code=201)
    def add_application(round_id: int, payload: ApplicationInput, db=Depends(get_db)):
        return save_application(db, require(db, Round, round_id), payload)

    @app.put("/api/applications/{application_id}")
    def update_application(application_id: int, payload: ApplicationInput, db=Depends(get_db)):
        item = require(db, Application, application_id)
        return save_application(db, require(db, Round, item.round_id), payload, item)

    @app.patch("/api/applications/{application_id}/decision")
    def update_decision(application_id: int, payload: DecisionInput, db=Depends(get_db)):
        item = require(db, Application, application_id)
        if payload.decision == "approved":
            profiles = round_context(db, item.round_id)[2]
            if not next(p for p in profiles if p["id"] == item.id)["eligible"]:
                raise HTTPException(422, "Cần xác minh hồ sơ, lịch sử và phạm vi xét duyệt trước khi phê duyệt.")
        item.decision, item.decision_note = payload.decision, payload.note
        commit(db)
        return serialize(item)

    def save_support(db, payload, existing=None):
        require(db, Household, payload.household_id)
        event = require(db, Event, payload.event_id)
        if payload.round_id:
            support_round = require(db, Round, payload.round_id)
            if support_round.event_id != event.id:
                raise HTTPException(422, "Đợt hỗ trợ không thuộc sự kiện đã chọn.")
        if payload.received_on < event.happened_on:
            raise HTTPException(422, "Ngày nhận không được trước ngày bắt đầu sự kiện.")
        if payload.status == "received" and payload.received_on > today_vn():
            raise HTTPException(422, "Ngày thực nhận không được nằm trong tương lai.")
        item = existing or SupportRecord()
        for key, value in payload.model_dump().items():
            setattr(item, key, value)
        db.add(item)
        commit(db)
        return serialize(item)

    @app.post("/api/supports", status_code=201)
    def add_support(payload: SupportInput, db=Depends(get_db)):
        return save_support(db, payload)

    @app.put("/api/supports/{support_id}")
    def update_support(support_id: int, payload: SupportInput, db=Depends(get_db)):
        return save_support(db, payload, require(db, SupportRecord, support_id))

    @app.post("/api/rounds/{round_id}/rank", status_code=201)
    def compute_ranking(round_id: int, payload: RankInput, db=Depends(get_db)):
        support_round = require(db, Round, round_id)
        event = require(db, Event, support_round.event_id)
        if payload.weights is not None:
            try:
                normalize_weights(payload.weights, criteria_for(event.kind))
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from None
            support_round.weights = dict(payload.weights)
            db.flush()
        support_round, event, profiles, digest = round_context(db, round_id)
        eligible = [p for p in profiles if p["eligible"]]
        try:
            results, weights, warnings, constants = rank_profiles(
                eligible, event.kind, support_round.weights, support_round.target_count, payload.method)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        if len(profiles) != len(eligible):
            warnings.append(f"{len(profiles)-len(eligible)} hồ sơ chưa đủ điều kiện không được đưa vào tính điểm.")
        run = RankingRun(round_id=round_id, source_hash=digest, results=results, warnings=warnings, snapshot={
            "round": serialize(support_round), "event": serialize(event), "weights": weights,
            "criteria": criteria_for(event.kind), "constant_criteria": constants,
            "total_applications": len(profiles), "excluded": [p for p in profiles if not p["eligible"]],
            "method_id": payload.method,
            "method": "Tổng điểm có trọng số" if payload.method == "weighted_sum" else "TOPSIS",
            "comparison": "TOPSIS" if payload.method == "weighted_sum" else "Tổng điểm có trọng số (chuẩn hóa min–max)",
        })
        db.add(run)
        commit(db)
        return run_dict(db, run, digest)

    @app.get("/api/runs/{run_id}")
    def get_run(run_id: int, db=Depends(get_db)):
        return run_dict(db, require(db, RankingRun, run_id))

    @app.get("/api/runs/{run_id}/export")
    def export_ranking(run_id: int, db=Depends(get_db)):
        run = require(db, RankingRun, run_id)
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        criteria = run.snapshot["criteria"]
        writer.writerow(["Thứ hạng", "Mã hộ", "Người đại diện", "Địa bàn", "Điểm TOPSIS", "Hạng tổng điểm", "Đề xuất", "Phương pháp xếp hạng", "Điểm tổng có trọng số", "Hạng TOPSIS"]
                        + [c["label"] for c in criteria])
        for row in run.results:
            writer.writerow([
                row["rank"], export_cell(row["household"]["code"]), export_cell(row["household"]["name"]),
                export_cell(row["household"]["area"]), round(row["score"], 8), row["weighted_rank"],
                "Có" if row["recommended"] else "Không", run.snapshot.get("method", "TOPSIS"),
                round(row["weighted_score"], 8), row.get("topsis_rank", row["rank"]),
            ] + [row["features"][c["key"]] for c in criteria])
        return Response(("\ufeff"+buffer.getvalue()).encode("utf-8"), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="xep-hang-dot-{run.round_id}-lan-{run.id}.csv"'})

    @app.post("/api/ahp")
    def calculate_ahp(payload: dict):
        matrix = payload.get("matrix")
        if not isinstance(matrix, list) or not 2 <= len(matrix) <= 8:
            raise HTTPException(422, "Ma trận AHP cần từ 2 đến 8 tiêu chí.")
        n = len(matrix)
        try:
            if any(len(row) != n for row in matrix):
                raise ValueError()
            matrix = [[float(value) for value in row] for row in matrix]
            from math import isclose, isfinite
            if any(not isfinite(v) or v <= 0 for row in matrix for v in row):
                raise ValueError()
            if any(not isclose(matrix[i][i], 1) for i in range(n)):
                raise ValueError()
            if any(not isclose(matrix[i][j]*matrix[j][i], 1, rel_tol=1e-6) for i in range(n) for j in range(n)):
                raise ValueError()
        except (ValueError, TypeError):
            raise HTTPException(422, "Ma trận phải vuông, dương, đường chéo bằng 1 và đối xứng nghịch đảo.") from None
        weights = [1/n]*n
        for _ in range(1000):
            product = [sum(matrix[i][j]*weights[j] for j in range(n)) for i in range(n)]
            next_weights = [x/sum(product) for x in product]
            if max(abs(a-b) for a, b in zip(weights, next_weights)) < 1e-12:
                weights = next_weights
                break
            weights = next_weights
        lam = sum(sum(matrix[i][j]*weights[j] for j in range(n))/weights[i] for i in range(n))/n
        ci = max(0, (lam-n)/(n-1))
        ri = {2: 0, 3: .58, 4: .90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41}[n]
        cr = ci/ri if ri else 0
        return {"weights": weights, "lambda_max": lam, "ci": ci, "cr": cr, "consistent": cr < .1}

    frontend_dir = Path(__file__).resolve().parents[2] / "frontend"
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
    return app


app = create_app()

import unittest
from copy import deepcopy
from datetime import date, timedelta

from fastapi.testclient import TestClient

from backend.app.catalog import DEFAULT_CONFIG, default_weights
from backend.app.main import create_app
from backend.app.ranking import calculate_features, rank_profiles


def raw_input():
    return {
        "members": 4, "members_before": 4, "dependents": 3,
        "income": 2000000, "income_before": 5000000,
        "reserve": 3000000, "monthly_cost": 6000000, "deadline": "2026-12-10",
        "needs": [{"label": "Lương thực", "unit": "ngày", "required": 7, "available": 2}],
        "asset_before": 100000000, "asset_loss": 60000000, "injured": 1, "deceased": 1,
        "affected": None, "stopped_days": None,
    }


class FormulaTests(unittest.TestCase):
    def test_attribute_values_from_raw_inputs(self):
        f, detail = calculate_features(raw_input(), DEFAULT_CONFIG, "2026-12-07", "2026-11-22")
        self.assertEqual(f["income"], 500000)
        self.assertEqual(f["dependency"], .75)
        self.assertAlmostEqual(f["deprivation"], 5/7)
        self.assertAlmostEqual(f["urgency"], .9)
        self.assertAlmostEqual(f["reserve"], 1/6)
        self.assertEqual(f["history"], .5)
        self.assertEqual(f["damage"], .6)
        self.assertEqual(f["human_impact"], .5)
        self.assertEqual(detail["days_since_received"], 15)

    def test_clipping_and_structural_zero_assets(self):
        raw = raw_input()
        raw.update(asset_before=0, asset_loss=0, deadline="2026-12-01", reserve=100000000)
        raw["needs"][0]["available"] = 10
        f, _ = calculate_features(raw, DEFAULT_CONFIG, "2026-12-07")
        self.assertEqual(f["damage"], 0)
        self.assertEqual(f["urgency"], 1)
        self.assertEqual(f["deprivation"], 0)
        self.assertEqual(f["reserve"], 1)
        self.assertEqual(f["history"], 1)

    def test_known_two_criterion_topsis_reference(self):
        base = {"income": 0, "dependency": 0, "deprivation": 0, "urgency": 0, "reserve": 0, "history": 0}
        profiles = [
            {"id": 1, "household": {"code": "A"}, "features": {**base, "income": 1, "dependency": 0}},
            {"id": 2, "household": {"code": "B"}, "features": {**base, "income": 3, "dependency": 1}},
        ]
        weights = {key: (1 if key in ["income", "dependency"] else 0) for key in base}
        results, *_ = rank_profiles(profiles, "hardship", weights, 1)
        # Manually derived: B's distances are sqrt(0.1) and 0.5.
        self.assertEqual(results[0]["household"]["code"], "B")
        self.assertAlmostEqual(results[0]["score"], .5/(.5+(0.1**.5)))

    def test_ties_keep_boundary_group_and_zero_columns(self):
        features = {"income": 0, "dependency": 0, "deprivation": 0, "urgency": 0, "reserve": 0, "history": 0}
        profiles = [{"id": i, "household": {"code": str(i)}, "features": features} for i in [1, 2, 3]]
        results, _, warnings, _ = rank_profiles(profiles, "hardship", default_weights("hardship"), 1)
        self.assertEqual([r["score"] for r in results], [.5, .5, .5])
        self.assertEqual([r["rank"] for r in results], [1, 1, 1])
        self.assertTrue(all(r["recommended"] for r in results))
        self.assertTrue(any("Đồng" in w or "đồng" in w for w in warnings))

    def test_zero_total_weight_rejected(self):
        with self.assertRaises(ValueError):
            rank_profiles([], "hardship", {k: 0 for k in default_weights("hardship")}, 1)

    def test_weighted_method_changes_ranking_and_boundary_ties(self):
        base = dict.fromkeys(default_weights("hardship"), 0)
        profiles = [
            {"id": 1, "household": {"code": "A"}, "features": {**base, "income": 1, "dependency": 0}},
            {"id": 2, "household": {"code": "B"}, "features": {**base, "income": 3, "dependency": 1}},
        ]
        weights = {k: int(k in ("income", "dependency")) for k in base}
        topsis, *_ = rank_profiles(profiles, "hardship", weights, 1)
        weighted, *_ = rank_profiles(profiles, "hardship", weights, 1, "weighted_sum")
        self.assertEqual([r["id"] for r in topsis], [2, 1])
        self.assertEqual([r["recommended"] for r in topsis], [True, False])
        # Opposing min-max attributes yield 0.5 each: retain both at K=1.
        self.assertEqual([r["id"] for r in weighted], [1, 2])
        self.assertEqual([r["rank"] for r in weighted], [1, 1])
        self.assertEqual([r["selected_score"] for r in weighted], [.5, .5])
        self.assertTrue(all(r["recommended"] for r in weighted))
        self.assertEqual(weighted[0]["topsis_rank"], 2)


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app("sqlite:///:memory:"))
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)

    def seed(self, kind="disaster"):
        response = self.client.post("/api/demo")
        self.assertEqual(response.status_code, 201, response.text)
        data = self.client.get("/api/bootstrap").json()
        support_round = next(r for r in data["rounds"] if r["event"]["kind"] == kind)
        return data, support_round, self.client.get(f"/api/rounds/{support_round['id']}").json()

    def test_ranking_method_snapshot_export_and_validation(self):
        _, support_round, _ = self.seed()
        url = f"/api/rounds/{support_round['id']}/rank"
        original = self.client.post(url, json={}).json()
        response = self.client.post(url, json={"method": "weighted_sum"})
        self.assertEqual(response.status_code, 201, response.text)
        run = response.json()
        self.assertEqual(run["snapshot"]["method_id"], "weighted_sum")
        self.assertEqual([r["rank"] for r in run["results"]], [r["weighted_rank"] for r in run["results"]])
        scores = [r["selected_score"] for r in run["results"]]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(self.client.get(f"/api/runs/{original['id']}").json()["results"], original["results"])
        self.assertFalse(self.client.get(f"/api/runs/{original['id']}").json()["stale"])
        csv_text = self.client.get(f"/api/runs/{run['id']}/export").text
        self.assertIn("Tổng điểm có trọng số", csv_text)
        self.assertIn("Hạng TOPSIS", csv_text)
        self.assertEqual(self.client.post(url, json={"method": "unknown"}).status_code, 422)

    def test_empty_database_and_demo_is_explicit_and_non_destructive(self):
        self.assertEqual(self.client.get("/api/bootstrap").json()["stats"]["events"], 0)
        data, _, _ = self.seed()
        self.assertEqual(data["stats"]["events"], 3)
        self.assertEqual(data["stats"]["rounds"], 6)
        self.assertEqual(data["stats"]["applications"], 54)
        self.assertEqual(self.client.post("/api/demo").status_code, 409)

    def test_all_three_types_rank_and_export(self):
        data, _, _ = self.seed()
        for kind in ["disaster", "epidemic", "hardship"]:
            support_round = next(r for r in data["rounds"] if r["event"]["kind"] == kind)
            result = self.client.post(f"/api/rounds/{support_round['id']}/rank", json={})
            self.assertEqual(result.status_code, 201, result.text)
            run = result.json()
            self.assertEqual(len(run["results"]), 10)
            self.assertEqual(len(run["snapshot"]["criteria"]), 6 if kind == "hardship" else 8)
            self.assertFalse(run["stale"])
            self.assertTrue(all(0 <= p["score"] <= 1 for p in run["results"]))
            csv = self.client.get(f"/api/runs/{run['id']}/export")
            self.assertEqual(csv.status_code, 200)
            self.assertTrue(csv.content.startswith(b"\xef\xbb\xbf"))

    def test_pending_history_does_not_become_never_received(self):
        _, _, detail = self.seed()
        unknown = next(a for a in detail["applications"] if not a["history_verified"])
        self.assertFalse(unknown["eligible"])
        self.assertIsNone(unknown["features"]["history"])

    def test_last_receipt_same_event_across_rounds_and_approved_ignored(self):
        data, support_round, detail = self.seed()
        approved = next(s for s in data["supports"] if s["event_id"] == support_round["event_id"] and s["status"] == "approved")
        app = next(a for a in detail["applications"] if a["household_id"] == approved["household_id"])
        self.assertIsNone(app["calculation"]["last_received"])
        self.assertEqual(app["features"]["history"], 1)
        today = data["today"]
        receipt = self.client.post("/api/supports", json={
            "household_id": app["household_id"], "event_id": support_round["event_id"],
            "round_id": approved["round_id"], "received_on": today, "status": "received",
            "provider": "Kiểm thử", "content": "Bàn giao thực tế", "source": "Biên nhận",
        })
        self.assertEqual(receipt.status_code, 201, receipt.text)
        updated = self.client.get(f"/api/rounds/{support_round['id']}").json()
        app = next(a for a in updated["applications"] if a["id"] == app["id"])
        self.assertEqual(app["calculation"]["last_received"], today)
        self.assertEqual(app["features"]["history"], 0)

    def test_unrelated_event_receipt_does_not_affect_history(self):
        data, support_round, detail = self.seed()
        app = detail["applications"][1]
        before = app["features"]["history"]
        other = next(e for e in data["events"] if e["id"] != support_round["event_id"])
        self.assertEqual(self.client.post("/api/supports", json={
            "household_id": app["household_id"], "event_id": other["id"], "round_id": None,
            "received_on": data["today"], "status": "received", "provider": "Kiểm thử",
            "content": "Hỗ trợ ở sự kiện khác",
        }).status_code, 201)
        updated = self.client.get(f"/api/rounds/{support_round['id']}").json()
        self.assertEqual(next(a for a in updated["applications"] if a["id"] == app["id"])["features"]["history"], before)

    def test_snapshot_staleness_and_preserved_historical_input(self):
        _, support_round, detail = self.seed()
        run = self.client.post(f"/api/rounds/{support_round['id']}/rank", json={}).json()
        old = run["results"][0]
        app = next(a for a in detail["applications"] if a["id"] == old["id"])
        changed = deepcopy(app["data"])
        changed["income"] += 1000000
        self.assertEqual(self.client.put(f"/api/applications/{app['id']}", json={
            "household_id": app["household_id"], "household": None, "data": changed,
            "verified": True, "history_verified": True, "source": "Cập nhật kiểm thử", "notes": "",
        }).status_code, 200)
        saved = self.client.get(f"/api/runs/{run['id']}").json()
        self.assertTrue(saved["stale"])
        self.assertEqual(next(r for r in saved["results"] if r["id"] == app["id"])["data"]["income"], app["data"]["income"])

    def test_decision_is_not_actual_receipt_or_ranking_mutation(self):
        _, support_round, _ = self.seed()
        run = self.client.post(f"/api/rounds/{support_round['id']}/rank", json={}).json()
        app = run["results"][0]
        before = self.client.get("/api/bootstrap").json()["stats"]["received"]
        response = self.client.patch(f"/api/applications/{app['id']}/decision", json={"decision": "approved", "note": "Đủ căn cứ"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/bootstrap").json()["stats"]["received"], before)
        saved = self.client.get(f"/api/runs/{run['id']}").json()
        self.assertFalse(saved["stale"])
        self.assertEqual(saved["results"][0]["decision"], "approved")

    def test_input_constraints_and_type_specific_fields(self):
        _, support_round, detail = self.seed()
        app = detail["applications"][0]
        base = {"household_id": app["household_id"], "data": app["data"], "verified": True, "history_verified": True}
        bad = deepcopy(base)
        bad["data"]["dependents"] = bad["data"]["members"]+1
        self.assertEqual(self.client.put(f"/api/applications/{app['id']}", json=bad).status_code, 422)
        bad = deepcopy(base)
        bad["data"]["asset_loss"] = bad["data"]["asset_before"]+1
        self.assertEqual(self.client.put(f"/api/applications/{app['id']}", json=bad).status_code, 422)
        bad = deepcopy(base)
        bad["data"]["injured"] = None
        self.assertEqual(self.client.put(f"/api/applications/{app['id']}", json=bad).status_code, 422)
        self.assertEqual(self.client.post(f"/api/rounds/{support_round['id']}/applications", json=base).status_code, 409)

    def test_zero_weights_rejected_at_api_boundary(self):
        _, support_round, _ = self.seed("hardship")
        self.assertEqual(self.client.post(f"/api/rounds/{support_round['id']}/rank", json={
            "weights": {key: 0 for key in default_weights("hardship")}
        }).status_code, 422)

    def test_ahp_consistency_and_reciprocity(self):
        response = self.client.post("/api/ahp", json={"matrix": [[1, 2, 4], [.5, 1, 2], [.25, .5, 1]]})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["consistent"])
        self.assertAlmostEqual(data["weights"][0], 4/7)
        self.assertEqual(self.client.post("/api/ahp", json={"matrix": [[1, 2], [2, 1]]}).status_code, 422)

    def test_scope_excludes_households_outside_configured_area(self):
        _, support_round, detail = self.seed()
        payload = {key: support_round[key] for key in ["event_id", "name", "evaluation_date", "target_count", "scope", "config", "weights"]}
        payload["scope"] = "Một địa bàn không có hộ"
        self.assertEqual(self.client.put(f"/api/rounds/{support_round['id']}", json=payload).status_code, 200)
        self.assertEqual(self.client.post(f"/api/rounds/{support_round['id']}/rank", json={}).status_code, 422)


if __name__ == "__main__":
    unittest.main()

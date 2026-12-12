"""Deterministic attribute calculations, TOPSIS and weighted-sum comparison."""
from datetime import date
from math import isclose, sqrt

from .catalog import criteria_for


def calculate_features(raw, config, evaluation_date, last_received=None):
    evaluation_date = date.fromisoformat(str(evaluation_date))
    deadline = date.fromisoformat(raw["deadline"])
    gaps = [max(0.0, 1.0 - need["available"] / need["required"]) for need in raw["needs"]]
    wait_days = max(0, (deadline - evaluation_date).days)
    history_days = None if last_received is None else (evaluation_date - date.fromisoformat(str(last_received))).days
    if history_days is not None and history_days < 0:
        raise ValueError("Lần nhận tương lai không được dùng để tính lịch sử.")
    features = {
        "income": raw["income"] / raw["members"],
        "dependency": raw["dependents"] / raw["members"],
        "deprivation": sum(gaps) / len(gaps),
        "urgency": 1 - min(wait_days / config["urgency_days"], 1),
        "reserve": min(raw["reserve"] / (raw["monthly_cost"] * config["reserve_months"]), 1),
        "history": 1 if history_days is None else min(history_days / config["history_days"], 1),
    }
    if raw.get("asset_before") is not None and raw.get("asset_loss") is not None:
        features["damage"] = raw["asset_loss"] / raw["asset_before"] if raw["asset_before"] else 0
    if raw.get("injured") is not None and raw.get("deceased") is not None:
        features["human_impact"] = (raw["injured"] + raw["deceased"]) / raw["members_before"]
    if raw.get("affected") is not None:
        features["illness"] = raw["affected"] / raw["members_before"]
    if raw.get("stopped_days") is not None:
        features["interruption"] = min(raw["stopped_days"] / config["interruption_days"], 1)
    return features, {
        "need_gaps": gaps, "wait_days": wait_days,
        "last_received": str(last_received) if last_received else None,
        "days_since_received": history_days,
        "reserve_months_available": raw["reserve"] / raw["monthly_cost"],
    }


def normalize_weights(weights, criteria):
    keys = {c["key"] for c in criteria}
    if set(weights) != keys:
        raise ValueError("Bộ trọng số phải có đủ và đúng các tiêu chí của loại hỗ trợ.")
    if any(not isinstance(w, (int, float)) or not 0 <= w < float("inf") for w in weights.values()):
        raise ValueError("Trọng số phải là số hữu hạn không âm.")
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("Cần ít nhất một trọng số lớn hơn 0.")
    return {key: float(value) / total for key, value in weights.items()}


def rank_profiles(profiles, kind, weights, target_count, method="topsis"):
    if method not in ("topsis", "weighted_sum"):
        raise ValueError("Phương pháp xếp hạng không hợp lệ.")
    criteria = criteria_for(kind)
    weights = normalize_weights(weights, criteria)
    if not profiles:
        raise ValueError("Chưa có hồ sơ đủ điều kiện và đã xác minh lịch sử để xếp hạng.")
    keys = [c["key"] for c in criteria]
    columns = {key: [p["features"][key] for p in profiles] for key in keys}
    norms = {key: sqrt(sum(x*x for x in values)) for key, values in columns.items()}
    best, worst, constants = {}, {}, []
    for criterion in criteria:
        key = criterion["key"]
        values = columns[key]
        if isclose(max(values), min(values), rel_tol=1e-12, abs_tol=1e-12):
            constants.append(key)
        weighted = [(x / norms[key] if norms[key] else 0) * weights[key] for x in values]
        best[key] = min(weighted) if criterion["direction"] == "cost" else max(weighted)
        worst[key] = max(weighted) if criterion["direction"] == "cost" else min(weighted)
    results = []
    for profile in profiles:
        weighted, normalized, favorable = {}, {}, {}
        for criterion in criteria:
            key = criterion["key"]
            value = profile["features"][key]
            normalized[key] = value / norms[key] if norms[key] else 0
            weighted[key] = normalized[key] * weights[key]
            lo, hi = min(columns[key]), max(columns[key])
            favorable[key] = 0.5 if key in constants else (
                (hi-value)/(hi-lo) if criterion["direction"] == "cost" else (value-lo)/(hi-lo)
            )
        d_plus = sqrt(sum((weighted[key]-best[key])**2 for key in keys))
        d_minus = sqrt(sum((weighted[key]-worst[key])**2 for key in keys))
        score = d_minus/(d_plus+d_minus) if d_plus+d_minus > 1e-15 else 0.5
        results.append({
            **profile, "score": score, "weighted_score": sum(weights[k]*favorable[k] for k in keys),
            "d_plus": d_plus, "d_minus": d_minus,
            "normalized": normalized, "weighted": weighted, "favorable": favorable,
        })
    results.sort(key=lambda item: (-item["score"], item["household"]["code"]))
    previous, rank = None, 0
    for index, item in enumerate(results):
        if previous is None or not isclose(item["score"], previous, abs_tol=1e-10, rel_tol=0):
            rank = index+1
        item["topsis_rank"] = rank
        previous = item["score"]
    comparison = sorted(results, key=lambda item: (-item["weighted_score"], item["household"]["code"]))
    previous, rank = None, 0
    for index, item in enumerate(comparison):
        if previous is None or not isclose(item["weighted_score"], previous, abs_tol=1e-10, rel_tol=0):
            rank = index+1
        item["weighted_rank"] = rank
        previous = item["weighted_score"]
    score_key = "weighted_score" if method == "weighted_sum" else "score"
    rank_key = "weighted_rank" if method == "weighted_sum" else "topsis_rank"
    results.sort(key=lambda item: (-item[score_key], item["household"]["code"]))
    boundary = results[min(target_count, len(results))-1][score_key]
    for item in results:
        item["rank"] = item[rank_key]
        item["selected_score"] = item[score_key]
        item["recommended"] = item[score_key] >= boundary - 1e-10
    warnings = []
    if len(results) == 1:
        warnings.append("Chỉ có một hồ sơ: quy ước điểm TOPSIS 0,5; chưa có ý nghĩa so sánh tương đối.")
    if all(key in constants or weights[key] == 0 for key in keys):
        warnings.append("Các tiêu chí có trọng số dương đều không phân biệt được hồ sơ; kết quả đồng hạng.")
    if sum(item["recommended"] for item in results) > min(target_count, len(results)):
        warnings.append("Có đồng điểm tại vị trí K. Danh sách đề xuất giữ cả nhóm đồng điểm để hội đồng xem xét.")
    return results, weights, warnings, constants

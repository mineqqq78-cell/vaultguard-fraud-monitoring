from copy import deepcopy
from typing import Any
import numpy as np

NAMES = {
    "R001": "Giá trị giao dịch lớn",
    "R002": "Tần suất giao dịch cao",
    "R003": "Tổng giá trị gần đây tăng cao",
    "R004": "Lệch giá trị giao dịch lịch sử",
    "R005": "Nhiều tài khoản nhận",
    "R006": "Chuyển tiền hoặc rút tiền giá trị lớn",
    "R007": "Giờ giao dịch khác lịch sử",
}


def default_rules(
    amount_threshold: float = 1000000, sensitive_threshold: float = 200000
) -> list[dict]:
    thresholds = [
        amount_threshold,
        5,
        amount_threshold * 2,
        5,
        5,
        sensitive_threshold,
        4,
    ]
    weights = [30, 20, 15, 20, 15, 40, 10]
    return [
        dict(
            code=code,
            condition=code,
            name=name,
            threshold=float(threshold),
            weight=weight,
            enabled=True,
            severity="cao" if weight >= 30 else "trung_binh",
            version=1,
            description=(
                "So sánh ngưỡng từ tập train"
                if code in ("R001", "R006")
                else "Chỉ tính trên các step trước, cửa sổ 24 step; cần lịch sử đủ mẫu"
            ),
        )
        for (code, name), threshold, weight in zip(NAMES.items(), thresholds, weights)
    ]


def evaluate_rules(
    tx: dict, rules: list[dict], history: list[dict] | None = None
) -> dict:
    # Cùng step không có thứ tự nội bộ đáng tin cậy, tuyệt đối không dùng làm quá khứ.
    previous = [h for h in (history or []) if tx["step"] - 24 <= h["step"] < tx["step"]]
    amount = float(tx["amount"])
    triggered, unavailable = [], []
    for rule in rules:
        if not rule["enabled"]:
            continue
        code, threshold = rule.get("condition", rule["code"]), rule["threshold"]
        if code not in ("R001", "R006") and len(previous) < 3:
            unavailable.append(rule["code"])
            continue
        match = False
        if code == "R001":
            match = amount > threshold
        elif code == "R006":
            match = tx["type"] in ("TRANSFER", "CASH_OUT") and amount > threshold
        elif code == "R002":
            match = sum(h["step"] >= tx["step"] - 1 for h in previous) >= threshold
        elif code == "R003":
            match = sum(float(h["amount"]) for h in previous) > threshold
        elif code == "R004":
            mean = np.mean([float(h["amount"]) for h in previous])
            match = mean > 0 and amount > threshold * mean
        elif code == "R005":
            match = len({h["nameDest"] for h in previous}) >= threshold
        elif code == "R007":
            hours = [(h["step"] - 1) % 24 for h in previous]
            current = (tx["step"] - 1) % 24
            match = (
                min(min(abs(current - h), 24 - abs(current - h)) for h in hours)
                > threshold
            )
        if match:
            triggered.append(
                {
                    **deepcopy(rule),
                    "reason": f"{rule['name']} · ngưỡng {threshold:,.2f}",
                }
            )
    return {
        "score": min(100.0, sum(r["weight"] for r in triggered)),
        "triggered": triggered,
        "unavailable": unavailable,
    }


def offline_scores(frame, rules):
    # Baseline không có lịch sử: các luật R002–R005/R007 không được tự kích hoạt.
    score = np.zeros(len(frame), dtype=np.float64)
    for r in rules:
        if not r["enabled"]:
            continue
        if r["code"] == "R001":
            score += (frame.amount.to_numpy() > r["threshold"]) * r["weight"]
        elif r["code"] == "R006":
            score += (
                (frame.amount.to_numpy() > r["threshold"])
                & frame.type.isin(["TRANSFER", "CASH_OUT"]).to_numpy()
            ) * r["weight"]
    return np.minimum(score, 100) / 100

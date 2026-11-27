"""Đặc trưng có sẵn trước quyết định, không dùng nhãn/số dư/ID tài khoản."""

import numpy as np
import pandas as pd
from ml_pipeline.config import TYPES

FEATURES = [
    "amount",
    "log_amount",
    "hour_sin",
    "hour_cos",
    "day_index",
    "is_merchant_destination",
] + ["type_" + name for name in TYPES]
SCHEMA = {
    "version": 1,
    "features": FEATURES,
    "transaction_types": TYPES,
    "excluded": [
        "isFraud",
        "isFlaggedFraud",
        "oldbalanceOrg",
        "newbalanceOrig",
        "oldbalanceDest",
        "newbalanceDest",
        "nameOrig",
        "nameDest",
    ],
    "unknown_type": "reject",
    "step_definition": "1 step = 1 giờ mô phỏng; giờ = (step - 1) % 24",
    "history_features": False,
    "dtype": "float32",
}


def features(frame: pd.DataFrame) -> np.ndarray:
    required = ["amount", "step", "type", "nameDest"]
    if not set(required).issubset(frame.columns):
        raise ValueError("Thiếu trường đầu vào: " + ", ".join(required))
    amount = pd.to_numeric(frame.amount, errors="raise").to_numpy(dtype=np.float64)
    step = pd.to_numeric(frame.step, errors="raise").to_numpy(dtype=np.float64)
    if not np.isfinite(amount).all() or (amount < 0).any() or (amount > 1e15).any():
        raise ValueError("Số tiền phải hữu hạn, từ 0 đến 10^15 đơn vị PaySim.")
    if (
        not np.isfinite(step).all()
        or (step < 1).any()
        or (step != np.floor(step)).any()
    ):
        raise ValueError("Step phải là số nguyên dương.")
    if not frame.type.isin(TYPES).all():
        raise ValueError("Loại giao dịch không được hỗ trợ.")
    hour = (step - 1) % 24
    values = [
        amount,
        np.log1p(amount),
        np.sin(hour * np.pi / 12),
        np.cos(hour * np.pi / 12),
        np.floor((step - 1) / 24),
        frame.nameDest.astype(str).str.startswith("M").to_numpy(),
    ]
    values += [(frame.type == name).to_numpy() for name in TYPES]
    return np.column_stack(values).astype(np.float32)

"""Phân tích bổ sung trên validation, không chọn lại mô hình theo test."""

import json
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ml_pipeline.config import *
from ml_pipeline.artifacts import LoadedModel
from ml_pipeline.evaluate import metrics


def validation_diagnostics():
    final = json.loads((REPORTS / "final_evaluation.json").read_text(encoding="utf-8"))
    data = np.load(
        PROCESSED / ("fast.npz" if final["mode"] == "FAST_MODE" else "full.npz")
    )
    thresholds = json.loads(
        (MODELS / "risk_thresholds.json").read_text(encoding="utf-8")
    )
    mask = data["step_validation"] > final["split_manifest"]["calibration_end"]
    p = LoadedModel(MODELS / "best_model.h5").predict(data["X_validation"][mask])
    scores = (
        thresholds["alpha"] * p
        + (1 - thresholds["alpha"]) * data["rules_validation"][mask]
    )
    labels = data["y_validation"][mask]
    values = np.unique(np.r_[np.linspace(0, 1, 41), thresholds["hybrid"]])
    rows = [
        {"threshold": float(t), **metrics(labels, scores, float(t))} for t in values
    ]
    frame = pd.DataFrame(rows)
    frame.to_csv(REPORTS / "threshold_sensitivity.csv", index=False)
    plt.figure(figsize=(9, 5))
    plt.plot(frame.threshold, frame.precision, label="Precision validation")
    plt.plot(frame.threshold, frame.recall, label="Recall validation")
    plt.axvline(thresholds["hybrid"], color="#64748b", ls="--", label="Ngưỡng đã khóa")
    plt.xlabel("Ngưỡng điểm hybrid / 100")
    plt.ylabel("Chỉ số")
    plt.legend()
    plt.tight_layout()
    plt.savefig(FIGURES / "threshold_sensitivity.png", dpi=170)
    plt.close()
    reports = []
    for category in ["false_positive", "false_negative"]:
        part = pd.read_csv(REPORTS / f"{category}_analysis.csv")
        for kind in TYPES:
            reports.append(
                {
                    "error": category,
                    "type": kind,
                    "count": int(part["type_" + kind].sum()),
                }
            )
    pd.DataFrame(reports).to_csv(REPORTS / "errors_by_type.csv", index=False)
    return frame


if __name__ == "__main__":
    validation_diagnostics()

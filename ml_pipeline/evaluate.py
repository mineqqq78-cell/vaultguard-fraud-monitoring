import time
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
    precision_recall_curve,
    roc_curve,
)


def choose_threshold(y, scores, budget=0.03):
    # Tối đa recall với <=3% giao dịch cảnh báo trên validation threshold partition.
    candidates = np.unique(
        np.r_[
            np.linspace(0, 1, 201),
            np.quantile(scores, np.linspace(0.9, 1, 101)),
            1.000001,
        ]
    )
    best = (-1.0, -1.0, -1.0)
    selected = 1.000001
    for threshold in candidates:
        pred = scores >= threshold
        if pred.mean() > budget:
            continue
        recall = float((pred & (y == 1)).sum() / max(1, (y == 1).sum()))
        precision = float((pred & (y == 1)).sum() / max(1, pred.sum()))
        rank = (recall, precision, float(threshold))
        if rank > best:
            best, selected = rank, float(threshold)
    return selected


def metrics(y, scores, threshold, inference_ms=0):
    pred = scores >= threshold
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    order = np.argsort(-scores, kind="stable")[: min(1000, len(y))]
    return {
        "accuracy": float(accuracy_score(y, pred)),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "f1": float(f1_score(y, pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y, scores)) if len(np.unique(y)) > 1 else None,
        "pr_auc": float(average_precision_score(y, scores)),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
        "false_positive_rate": float(fp / max(1, fp + tn)),
        "alerts_per_10000": float(pred.mean() * 10000),
        "precision_at_1000": float(y[order].mean()),
        "recall_at_1000": float(y[order].sum() / max(1, y.sum())),
        "inference_ms": float(inference_ms),
        "threshold": float(threshold),
        "rows": len(y),
    }


def curves(y, scores):
    p, r, t = precision_recall_curve(y, scores)
    fpr, tpr, _ = roc_curve(y, scores)

    def downsample(*arrays):
        idx = np.unique(
            np.linspace(0, len(arrays[0]) - 1, min(200, len(arrays[0]))).astype(int)
        )
        return [array[idx].tolist() for array in arrays]

    p, r = downsample(p, r)
    fpr, tpr = downsample(fpr, tpr)
    return {"precision": p, "recall": r, "fpr": fpr, "tpr": tpr}

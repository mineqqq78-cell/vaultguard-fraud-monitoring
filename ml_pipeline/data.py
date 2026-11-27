"""Đọc theo chunk, khóa ranh giới step trước huấn luyện, giữ nguyên val/test."""

import json
import numpy as np
import pandas as pd
from ml_pipeline.config import *
from ml_pipeline.features import features

DTYPES = {
    "step": "int16",
    "type": "category",
    "amount": "float64",
    "isFraud": "int8",
    "isFlaggedFraud": "int8",
    "oldbalanceOrg": "float64",
    "newbalanceOrig": "float64",
    "oldbalanceDest": "float64",
    "newbalanceDest": "float64",
}


def chunks(path):
    return pd.read_csv(path, dtype=DTYPES, chunksize=200000)


def prepare(fast: bool = True, force: bool = False):
    metadata = json.loads((RAW / "metadata.json").read_text(encoding="utf-8"))
    manifest_path = PROCESSED / "split_manifest.json"
    cache = PROCESSED / ("fast.npz" if fast else "full.npz")
    if cache.exists() and not force and manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest["source_sha256"] == metadata["sha256"]:
            print("Sử dụng dữ liệu đã xử lý và manifest khóa sẵn.", flush=True)
            return np.load(cache), manifest
    path = RAW / metadata["file"]
    step_counts, step_fraud, type_counts, type_fraud, type_amount = {}, {}, {}, {}, {}
    missing = {c: 0 for c in RAW_COLUMNS}
    sample, rows, invalid = [], 0, 0
    for frame in chunks(path):
        rows += len(frame)
        for column, value in frame.isna().sum().items():
            missing[column] += int(value)
        bad = (
            (frame.amount < 0)
            | ~np.isfinite(frame.amount)
            | ~frame.type.isin(TYPES)
            | ~frame.isFraud.isin([0, 1])
        )
        invalid += int(bad.sum())
        for key, value in frame.groupby("step", observed=True).size().items():
            step_counts[int(key)] = step_counts.get(int(key), 0) + int(value)
        for key, value in frame.groupby("step", observed=True).isFraud.sum().items():
            step_fraud[int(key)] = step_fraud.get(int(key), 0) + int(value)
        for key, group in frame.groupby("type", observed=True):
            type_counts[str(key)] = type_counts.get(str(key), 0) + len(group)
            type_fraud[str(key)] = type_fraud.get(str(key), 0) + int(
                group.isFraud.sum()
            )
            type_amount[str(key)] = type_amount.get(str(key), 0) + float(
                group.amount.sum()
            )
        sample.append(frame.sample(min(2500, len(frame)), random_state=SEED))
        print(f"Kiểm tra dữ liệu: {rows:,} dòng", flush=True)
    if invalid or any(missing.values()):
        raise ValueError(
            f"Dữ liệu không hợp lệ: {invalid} dòng, missing={missing}. Không tự ý xóa dữ liệu."
        )
    steps = sorted(step_counts)
    cumulative = np.cumsum([step_counts[s] for s in steps])
    cut_train = steps[int(np.searchsorted(cumulative, rows * 0.7))]
    cut_val = steps[int(np.searchsorted(cumulative, rows * 0.85))]
    val_steps = [s for s in steps if cut_train < s <= cut_val]
    # Ba phần validation riêng theo step: early stopping / calibration / chọn ngưỡng.
    vcounts = np.cumsum([step_counts[s] for s in val_steps])
    cut_tune = val_steps[int(np.searchsorted(vcounts, vcounts[-1] * 0.5))]
    cut_cal = val_steps[int(np.searchsorted(vcounts, vcounts[-1] * 0.75))]
    manifest = {
        "seed": SEED,
        "source_sha256": metadata["sha256"],
        "created_at": now(),
        "train_end": cut_train,
        "validation_end": cut_val,
        "tuning_end": cut_tune,
        "calibration_end": cut_cal,
        "test_locked_before_fit": True,
        "test_policy": "Không dùng test để chọn mô hình/ngưỡng.",
        "fast_train_sampling": "Bernoulli 0.08, seed 42, chỉ trên train; validation/test giữ nguyên",
        "boundaries_reason": "70/15/15 theo số dòng tích lũy, tuyệt đối không chia một step qua nhiều tập.",
        "splits": {},
    }
    for name, condition in [
        ("train", lambda s: s <= cut_train),
        ("validation", lambda s: cut_train < s <= cut_val),
        ("test", lambda s: s > cut_val),
    ]:
        selected = [s for s in steps if condition(s)]
        manifest["splits"][name] = {
            "min_step": min(selected),
            "max_step": max(selected),
            "rows": sum(step_counts[s] for s in selected),
            "fraud": sum(step_fraud[s] for s in selected),
        }
    write_json(manifest_path, manifest)
    summary = {
        "rows": rows,
        "columns": len(RAW_COLUMNS),
        "fraud": sum(step_fraud.values()),
        "type_counts": type_counts,
        "type_fraud": type_fraud,
        "type_amount": type_amount,
        "step_counts": step_counts,
        "step_fraud": step_fraud,
        "missing": missing,
        "invalid_rows": invalid,
        "source": metadata,
        "duplicate_policy": "Thống kê trùng trên mẫu EDA; không xóa bản ghi. ID nhập theo file + dòng.",
    }
    write_json(REPORTS / "dataset_summary.json", summary)
    pd.DataFrame(
        {"column": RAW_COLUMNS, "missing": [missing[c] for c in RAW_COLUMNS]}
    ).to_csv(REPORTS / "data_quality_report.csv", index=False)
    pd.DataFrame(
        {"label": [0, 1], "count": [rows - summary["fraud"], summary["fraud"]]}
    ).to_csv(REPORTS / "class_distribution.csv", index=False)
    eda = pd.concat(sample, ignore_index=True)
    eda.to_csv(PROCESSED / "eda_sample.csv", index=False)
    arrays = {
        key: []
        for key in [
            "X_train",
            "y_train",
            "X_validation",
            "y_validation",
            "X_test",
            "y_test",
            "step_validation",
            "rules_validation",
            "rules_test",
            "flagged_test",
        ]
    }
    rng, offset, demos, sample_test = np.random.default_rng(SEED), 0, [], []
    # Ngưỡng luật chỉ từ mẫu train không có nhãn; lưu nguồn thống kê.
    train_sample = eda[eda.step <= cut_train]
    from ml_pipeline.rules import default_rules, offline_scores

    rules = default_rules(
        float(train_sample.amount.quantile(0.99)),
        float(
            train_sample[
                train_sample.type.isin(["TRANSFER", "CASH_OUT"])
            ].amount.quantile(0.9)
        ),
    )
    write_json(
        MODELS / "rules_config.json",
        {
            "rules": rules,
            "source": "Quantile mẫu train EDA, seed=42",
            "amount_quantile": 0.99,
            "sensitive_quantile": 0.9,
            "historical_rules_evaluation": "không đủ dữ liệu; không kích hoạt",
        },
    )
    for frame in chunks(path):
        frame["source_row"] = np.arange(offset + 1, offset + len(frame) + 1)
        offset += len(frame)
        for name, mask in [
            ("train", frame.step <= cut_train),
            ("validation", (frame.step > cut_train) & (frame.step <= cut_val)),
            ("test", frame.step > cut_val),
        ]:
            part = frame.loc[mask]
            if name == "train" and fast:
                part = part.loc[rng.random(len(part)) < 0.08]
            if not len(part):
                continue
            arrays["X_" + name].append(features(part))
            arrays["y_" + name].append(part.isFraud.to_numpy())
            if name == "validation":
                arrays["step_validation"].append(part.step.to_numpy())
            if name != "train":
                arrays["rules_" + name].append(offline_scores(part, rules))
            if name == "test":
                arrays["flagged_test"].append(part.isFlaggedFraud.to_numpy())
                # Mẫu demo ưu tiên ngẫu nhiên đồng đều trên toàn test qua reservoir key.
                kept = part.copy()
                kept["_key"] = rng.random(len(kept))
                sample_test.append(kept.nsmallest(12000, "_key"))
                sample_test = [pd.concat(sample_test).nsmallest(12000, "_key")]
        print(f"Đặc trưng: {offset:,}/{rows:,}", flush=True)
    combined = {key: np.concatenate(value) for key, value in arrays.items()}
    np.savez_compressed(cache, **combined)
    demo = sample_test[0].drop(columns="_key").sort_values(["step", "source_row"])
    demo.to_csv(ROOT / "data/demo/paysim_demo.csv", index=False)
    write_json(
        ROOT / "data/demo/metadata.json",
        {
            "source": metadata,
            "seed": SEED,
            "rows": len(demo),
            "fraud": int(demo.isFraud.sum()),
            "split": "test, dùng demo sau khóa mô hình",
            "sampling": "uniform random key reservoir, không làm giàu tỷ lệ gian lận",
        },
    )
    return combined, manifest

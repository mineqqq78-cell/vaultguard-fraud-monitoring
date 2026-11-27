import argparse
import importlib.metadata
import json
import shutil
import time
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import average_precision_score
import xgboost as xgb
import lightgbm as lgb
from ml_pipeline.config import *
from ml_pipeline.features import FEATURES, SCHEMA
from ml_pipeline.data import prepare
from ml_pipeline.evaluate import metrics, curves, choose_threshold
from ml_pipeline.artifacts import package_model, LoadedModel, finalize_packages


def calibrator(model, X, y, scaler=None):
    p = model.predict_proba(scaler.transform(X) if scaler else X)[:, 1]
    logit = np.log(np.clip(p, 1e-7, 1 - 1e-7) / np.clip(1 - p, 1e-7, 1)).reshape(-1, 1)
    fitted = LogisticRegression(C=1e6, max_iter=300, random_state=SEED).fit(logit, y)
    return {
        "coef": float(fitted.coef_[0, 0]),
        "intercept": float(fitted.intercept_[0]),
        "method": "Platt logit, validation calibration partition only",
    }


def train(fast=True, force=False):
    result_path = REPORTS / "final_evaluation.json"
    if (
        result_path.exists()
        and (REPORTS / "training_summary.json").exists()
        and (REPORTS / "shap_summary.json").exists()
        and not force
    ):
        existing = json.loads(result_path.read_text(encoding="utf-8"))
        if existing["mode"] != ("FAST_MODE" if fast else "FULL_MODE"):
            raise RuntimeError(
                "Kết quả nghiên cứu đã khóa ở chế độ khác. Sao lưu thí nghiệm trước khi dùng --force; không ghi đè hoặc đổi chế độ ngầm."
            )
        print(
            "Kết quả cuối đã khóa. Không đánh giá lại test. Dùng --force cho một thực nghiệm mới có ghi nhận.",
            flush=True,
        )
        return existing
    data, manifest = prepare(fast=fast)
    X, y, V, vy = (
        data["X_train"],
        data["y_train"],
        data["X_validation"],
        data["y_validation"],
    )
    steps = data["step_validation"]
    tune = steps <= manifest["tuning_end"]
    cal = (steps > manifest["tuning_end"]) & (steps <= manifest["calibration_end"])
    select = steps > manifest["calibration_end"]
    for name, labels in [
        ("train", y),
        ("tune", vy[tune]),
        ("calibration", vy[cal]),
        ("threshold", vy[select]),
    ]:
        if len(np.unique(labels)) != 2:
            raise ValueError(
                f"{name} không có đủ hai lớp; cần điều chỉnh ranh giới trước huấn luyện."
            )
    ratio = float((y == 0).sum() / (y == 1).sum())
    version = ("fast-" if fast else "full-") + now().replace(":", "").replace(".", "")[
        :19
    ]
    training, models, validation, thresholds, durations = {}, {}, {}, {}, {}
    scaler = StandardScaler().fit(X)
    start = time.perf_counter()
    logistic = LogisticRegression(
        class_weight="balanced", max_iter=600, random_state=SEED, C=0.5
    )
    logistic.fit(scaler.transform(X), y)
    durations["logistic_regression"] = time.perf_counter() - start
    models["logistic_regression"] = logistic
    print(f"Logistic Regression: {durations['logistic_regression']:.1f}s", flush=True)
    for name in ["xgboost", "lightgbm"]:
        candidates = []
        for depth in [4, 6]:
            start = time.perf_counter()
            if name == "xgboost":
                model = xgb.XGBClassifier(
                    objective="binary:logistic",
                    eval_metric="aucpr",
                    tree_method="hist",
                    n_estimators=350,
                    learning_rate=0.06,
                    max_depth=depth,
                    min_child_weight=5,
                    scale_pos_weight=np.sqrt(ratio),
                    subsample=0.85,
                    colsample_bytree=0.9,
                    reg_lambda=5,
                    n_jobs=2,
                    early_stopping_rounds=25,
                    random_state=SEED,
                )
                model.fit(X, y, eval_set=[(V[tune], vy[tune])], verbose=False)
            else:
                model = lgb.LGBMClassifier(
                    objective="binary",
                    n_estimators=350,
                    learning_rate=0.06,
                    max_depth=depth,
                    num_leaves=min(2**depth - 1, 31),
                    min_child_samples=40,
                    scale_pos_weight=np.sqrt(ratio),
                    reg_lambda=5,
                    colsample_bytree=0.9,
                    subsample=0.85,
                    subsample_freq=1,
                    n_jobs=2,
                    random_state=SEED,
                    verbosity=-1,
                )
                model.fit(
                    X,
                    y,
                    eval_set=[(V[tune], vy[tune])],
                    eval_metric="average_precision",
                    callbacks=[
                        lgb.early_stopping(25, first_metric_only=True, verbose=False)
                    ],
                )
            ap = float(
                average_precision_score(vy[tune], model.predict_proba(V[tune])[:, 1])
            )
            candidates.append((ap, model, time.perf_counter() - start))
            print(f"{name} depth={depth}: tune AP={ap:.5f}", flush=True)
        candidates.sort(key=lambda c: c[0], reverse=True)
        models[name] = candidates[0][1]
        durations[name] = sum(c[2] for c in candidates)
        training[name] = {
            "search": [
                {"max_depth": c[1].get_params()["max_depth"], "tuning_pr_auc": c[0]}
                for c in candidates
            ],
            "selected_parameters": models[name].get_params(),
        }
    for name, model in models.items():
        calibration = calibrator(
            model, V[cal], vy[cal], scaler if name == "logistic_regression" else None
        )
        meta = {
            "version": version,
            "source_sha256": manifest["source_sha256"],
            "mode": "FAST_MODE" if fast else "FULL_MODE",
            "training_rows": len(X),
            "training_seconds": durations[name],
            "seed": SEED,
            "split_manifest": manifest,
            "best_iteration": int(model.best_iteration + 1) if name == "xgboost" else 0,
        }
        artifact, meta = package_model(model, name, meta, scaler, calibration)
        loaded = LoadedModel(artifact)
        before = model.predict_proba(
            scaler.transform(V[:1000]) if name == "logistic_regression" else V[:1000]
        )[:, 1]
        after = loaded.raw_predict(V[:1000])
        np.testing.assert_allclose(before, after, atol=1e-6, rtol=1e-5)
        training.setdefault(name, {})["roundtrip_max_abs_error"] = float(
            np.max(np.abs(before - after))
        )
        p = loaded.predict(V[select])
        thresholds[name] = choose_threshold(vy[select], p)
        validation[name] = metrics(vy[select], p, thresholds[name])
        training[name].update(
            {
                "training_seconds": durations[name],
                "rows": len(X),
                "calibration": calibration,
                "class_weight": "balanced"
                if name == "logistic_regression"
                else f"sqrt(negative/positive)={np.sqrt(ratio):.5f}",
            }
        )
    # Chọn giữa hai cây bằng PR-AUC validation; không dùng test.
    best = max(["xgboost", "lightgbm"], key=lambda n: validation[n]["pr_auc"])
    best_model = LoadedModel(MODELS / f"{best}_model.h5")
    validation_p = best_model.predict(V[select])
    rule_scores = data["rules_validation"][select]
    alpha_results = []
    for alpha in [0.5, 0.65, 0.8, 0.9, 1.0]:
        scores = alpha * validation_p + (1 - alpha) * rule_scores
        threshold = choose_threshold(vy[select], scores)
        measured = metrics(vy[select], scores, threshold)
        alpha_results.append({"alpha": alpha, **measured})
    hybrid_choice = max(
        alpha_results, key=lambda m: (m["recall"], m["precision"], m["pr_auc"])
    )
    alpha = hybrid_choice["alpha"]
    thresholds["hybrid"] = hybrid_choice["threshold"]
    thresholds["rule_based"] = choose_threshold(vy[select], rule_scores)
    validation["hybrid"] = hybrid_choice
    validation["rule_based"] = metrics(
        vy[select], rule_scores, thresholds["rule_based"]
    )
    thresholds.update(
        {
            "alpha": alpha,
            "best_model": best,
            "alert_budget_validation": 0.03,
            "policy": "Tối đa recall, ngân sách <=3% trên phần validation chọn ngưỡng; hòa chọn precision cao hơn.",
            "risk_high": thresholds["hybrid"] * 100,
            "risk_critical": 90,
            "risk_levels_note": "Cao nếu đạt ngưỡng cảnh báo validation; nghiêm trọng từ 90; trung bình từ 40 nếu chưa cảnh báo; còn lại thấp. Mức hiển thị là ưu tiên nghiệp vụ, không phải xác suất.",
        }
    )
    write_json(MODELS / "risk_thresholds.json", thresholds)
    write_json(MODELS / "feature_schema.json", SCHEMA)
    finalize_packages(thresholds)
    model_manifest = {
        "active": best,
        "version": version,
        "created_at": now(),
        "dataset": "ealaxi/paysim1",
        "artifacts": {name: f"{name}_model.h5" for name in models},
        "validation": validation,
        "alpha_validation_search": alpha_results,
        "feature_schema": SCHEMA,
    }
    from scripts.download_dataset import sha256

    model_manifest["checksums"] = {
        name: sha256(MODELS / f"{name}_model.h5") for name in models
    }
    write_json(MODELS / "model_manifest.json", model_manifest)
    # Évaluation cuối duy nhất, sau khi đóng băng lựa chọn/tham số/ngưỡng.
    testX, testy = data["X_test"], data["y_test"]
    results, all_curves, test_probabilities = {}, {}, {}
    for name in models:
        loaded = LoadedModel(MODELS / f"{name}_model.h5")
        start = time.perf_counter()
        p = loaded.predict(testX)
        ms = (time.perf_counter() - start) * 1000
        test_probabilities[name] = p
        results[name] = metrics(testy, p, thresholds[name], ms)
        all_curves[name] = curves(testy, p)
    rule = data["rules_test"]
    hybrid = alpha * test_probabilities[best] + (1 - alpha) * rule
    for name, scores, threshold in [
        ("rule_based", rule, thresholds["rule_based"]),
        ("hybrid", hybrid, thresholds["hybrid"]),
        ("paysim_flag", data["flagged_test"], 0.5),
    ]:
        results[name] = metrics(testy, scores, threshold)
        all_curves[name] = curves(testy, scores)
    final = {
        "created_at": now(),
        "version": version,
        "mode": "FAST_MODE" if fast else "FULL_MODE",
        "chosen_model": best,
        "alpha": alpha,
        "split_manifest": manifest,
        "test": results,
        "curves": all_curves,
        "validation": validation,
        "limitations": [
            "PaySim là dữ liệu mô phỏng; đơn vị tiền không quy đổi thành VND.",
            "FAST_MODE chỉ dùng 8% train; test/validation giữ nguyên.",
            "Luật lịch sử chưa được đánh giá offline; thiếu lịch sử không kích hoạt.",
            "Không tối ưu lại sau khi xem test. Hybrid có thể không cải thiện so với ML.",
        ],
    }
    pd.DataFrame(results).T.rename_axis("model").to_csv(
        REPORTS / "model_comparison.csv"
    )
    write_json(
        REPORTS / "training_summary.json",
        {
            "version": version,
            "training": training,
            "environment": {
                name: importlib.metadata.version(name)
                for name in [
                    "numpy",
                    "pandas",
                    "scikit-learn",
                    "xgboost",
                    "lightgbm",
                    "h5py",
                ]
            },
            "validation_parts": {
                label: {"rows": int(mask.sum()), "fraud": int(vy[mask].sum())}
                for label, mask in [
                    ("tuning", tune),
                    ("calibration", cal),
                    ("selection", select),
                ]
            },
        },
    )
    pred = hybrid >= thresholds["hybrid"]
    for name, mask in [
        ("false_positive", pred & (testy == 0)),
        ("false_negative", ~pred & (testy == 1)),
    ]:
        out = pd.DataFrame(testX[mask], columns=FEATURES)
        out["hybrid_score"] = hybrid[mask] * 100
        out["ground_truth"] = testy[mask]
        out.to_csv(REPORTS / f"{name}_analysis.csv", index=False)
    importances = (models[best].feature_importances_).astype(float)
    pd.DataFrame({"feature": FEATURES, "importance": importances}).sort_values(
        "importance", ascending=False
    ).to_csv(REPORTS / "feature_importance.csv", index=False)
    plot_evaluation(final, testy, hybrid, importances)
    # SHAP giới hạn 128 mẫu, đóng góp vào mô hình gốc, không chứng minh nguyên nhân.
    try:
        import shap
        import matplotlib.pyplot as plt

        explained = shap.TreeExplainer(best_model.model)(testX[:128])
        values = np.asarray(explained.values)
        if values.ndim == 3:
            values = values[:, :, 1]
        shap.summary_plot(values, testX[:128], feature_names=FEATURES, show=False)
        plt.savefig(FIGURES / "shap_summary.png", dpi=170, bbox_inches="tight")
        plt.close()
        write_json(
            REPORTS / "shap_summary.json",
            {
                "samples": 128,
                "output_space": "raw tree output trước calibration",
                "mean_abs": dict(zip(FEATURES, np.abs(values).mean(axis=0).tolist())),
            },
        )
    except Exception as error:
        write_json(
            REPORTS / "shap_summary.json",
            {"status": "unavailable", "reason": str(error)},
        )
    write_json(result_path, final)
    print(
        f"Đã khóa đánh giá test. Chọn {best}, alpha={alpha}; AP test={results[best]['pr_auc']:.5f}",
        flush=True,
    )
    return final


def plot_evaluation(final, y, hybrid, importance):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import seaborn as sns

    for name, m in final["test"].items():
        plt.figure(figsize=(5, 4))
        sns.heatmap(
            [[m["tn"], m["fp"]], [m["fn"], m["tp"]]], annot=True, fmt="d", cmap="Blues"
        )
        plt.title(name + " · test")
        plt.xlabel("Dự đoán")
        plt.ylabel("Nhãn thật")
        plt.tight_layout()
        plt.savefig(FIGURES / f"confusion_{name}.png", dpi=170)
        plt.close()
    for kind in ["pr", "roc"]:
        plt.figure(figsize=(8, 5))
        for name, c in final["curves"].items():
            plt.plot(
                c["recall"] if kind == "pr" else c["fpr"],
                c["precision"] if kind == "pr" else c["tpr"],
                label=name,
            )
        plt.xlabel("Recall" if kind == "pr" else "False Positive Rate")
        plt.ylabel("Precision" if kind == "pr" else "True Positive Rate")
        plt.legend()
        plt.tight_layout()
        plt.savefig(FIGURES / f"{kind}_curve.png", dpi=170)
        plt.close()
    frame = pd.DataFrame(final["test"]).T
    frame[["precision", "recall", "f1", "pr_auc"]].plot.bar(figsize=(10, 5))
    plt.tight_layout()
    plt.savefig(FIGURES / "model_comparison.png", dpi=170)
    plt.close()
    frame["inference_ms"].plot.bar(figsize=(8, 4))
    plt.ylabel("ms / toàn tập test (inference mô hình, không gồm DB/API)")
    plt.tight_layout()
    plt.savefig(FIGURES / "inference_time.png", dpi=170)
    plt.close()
    plt.figure(figsize=(8, 5))
    order = np.argsort(importance)
    plt.barh(np.array(FEATURES)[order], importance[order])
    plt.tight_layout()
    plt.savefig(FIGURES / "feature_importance.png", dpi=170)
    plt.close()
    # Phân tích ngưỡng trên validation đã lưu, không điều chỉnh theo test.
    choices = json.loads((MODELS / "model_manifest.json").read_text(encoding="utf-8"))[
        "alpha_validation_search"
    ]
    plt.figure()
    plt.plot(
        [c["alpha"] for c in choices],
        [c["recall"] for c in choices],
        marker="o",
        label="Recall validation",
    )
    plt.plot(
        [c["alpha"] for c in choices],
        [c["precision"] for c in choices],
        marker="o",
        label="Precision validation",
    )
    plt.xlabel("Alpha ML")
    plt.legend()
    plt.tight_layout()
    plt.savefig(FIGURES / "hybrid_alpha_validation.png", dpi=170)
    plt.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    train(fast=not args.full, force=args.force)

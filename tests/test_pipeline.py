import json
import h5py
import numpy as np
import pandas as pd
import pytest
from ml_pipeline.config import MODELS, PROCESSED, REPORTS, RAW, RAW_COLUMNS
from ml_pipeline.features import features, FEATURES
from ml_pipeline.rules import default_rules, evaluate_rules
from ml_pipeline.artifacts import LoadedModel
from scripts.download_dataset import sha256


def tx(**changes):
    return {
        "step": 10,
        "type": "TRANSFER",
        "amount": 200.0,
        "nameOrig": "Cfixture",
        "nameDest": "Cdest",
        **changes,
    }


def test_official_source_checksum_and_schema():
    meta = json.loads((RAW / "metadata.json").read_text(encoding="utf-8"))
    assert meta["dataset"] == "ealaxi/paysim1"
    assert sha256(RAW / meta["file"]) == meta["sha256"]
    assert set(pd.read_csv(RAW / meta["file"], nrows=0).columns) == set(RAW_COLUMNS)


def test_split_no_step_overlap_and_fixed_test():
    split = json.loads((PROCESSED / "split_manifest.json").read_text(encoding="utf-8"))
    assert (
        split["splits"]["train"]["max_step"] < split["splits"]["validation"]["min_step"]
    )
    assert (
        split["splits"]["validation"]["max_step"] < split["splits"]["test"]["min_step"]
    )
    assert split["tuning_end"] < split["calibration_end"] < split["validation_end"]
    assert split["test_locked_before_fit"]
    assert sum(s["rows"] for s in split["splits"].values()) == 6362620


def test_no_label_balance_or_account_leakage():
    frame = pd.DataFrame(
        [tx(isFraud=0, isFlaggedFraud=0, oldbalanceOrg=1, newbalanceOrig=0)]
    )
    baseline = features(frame)
    frame["isFraud"] = 1
    frame["isFlaggedFraud"] = 1
    frame["oldbalanceOrg"] = 999999
    frame["nameOrig"] = "OTHER"
    np.testing.assert_array_equal(features(frame), baseline)
    assert not any(
        "balance" in name or "Fraud" in name or name == "nameOrig" for name in FEATURES
    )


@pytest.mark.parametrize(
    "change",
    [
        {"amount": -1},
        {"amount": float("inf")},
        {"amount": float("nan")},
        {"type": "UNKNOWN"},
        {"step": 0},
        {"step": 1.5},
    ],
)
def test_feature_validation(change):
    with pytest.raises(ValueError):
        features(pd.DataFrame([tx(**change)]))


def test_feature_order_and_hour_boundaries():
    X = features(pd.DataFrame([tx(step=1), tx(step=25)]))
    assert X.shape == (2, len(FEATURES)) and X.dtype == np.float32
    assert (
        X[0, FEATURES.index("day_index")] == 0
        and X[1, FEATURES.index("day_index")] == 1
    )
    np.testing.assert_allclose(X[0, 2:4], X[1, 2:4])


def test_rules_missing_future_same_step_disabled_and_weights():
    rules = default_rules(100, 100)
    first = evaluate_rules(tx(), rules)
    assert first["score"] == 70 and len(first["triggered"]) == 2
    assert set(first["unavailable"]) == {"R002", "R003", "R004", "R005", "R007"}
    same = [tx(step=10), tx(step=11), tx(step=10)]
    assert evaluate_rules(tx(), rules, same) == first
    for rule in rules:
        rule["enabled"] = False
    assert evaluate_rules(tx(), rules)["score"] == 0


def test_history_rules_use_strictly_past():
    rules = default_rules(1e9, 1e9)
    for rule in rules:
        rule["enabled"] = rule["code"] == "R004"
        rule["threshold"] = 2
    history = [tx(step=8, amount=10), tx(step=8, amount=20), tx(step=9, amount=10)]
    assert evaluate_rules(tx(amount=100), rules, history)["score"] == 20
    assert evaluate_rules(tx(amount=100), rules, history[:2])["score"] == 0


@pytest.mark.parametrize("name", ["xgboost", "lightgbm", "logistic_regression", "best"])
def test_native_hdf5_valid_and_roundtrip_recorded(name, paysim_fixture):
    path = MODELS / (name + "_model.h5")
    assert h5py.is_hdf5(path)
    loaded = LoadedModel(path)
    assert "threshold" in loaded.metadata
    result = loaded.predict(features(paysim_fixture))
    assert np.isfinite(result).all() and ((result >= 0) & (result <= 1)).all()
    training = json.loads(
        (REPORTS / "training_summary.json").read_text(encoding="utf-8")
    )
    assert (
        training["training"][loaded.metadata["model_type"]]["roundtrip_max_abs_error"]
        < 1e-5
    )


def test_artifact_path_not_trusted(tmp_path):
    with pytest.raises(ValueError):
        LoadedModel(tmp_path / "untrusted.h5")


@pytest.mark.parametrize("corruption", ["payload", "schema", "version"])
def test_tampered_artifact_rejected(corruption):
    import shutil, uuid

    path = MODELS / ("__test_" + uuid.uuid4().hex + ".h5")
    try:
        shutil.copy2(MODELS / "best_model.h5", path)
        with h5py.File(path, "r+") as h5:
            if corruption == "payload":
                h5["native_payload"][0] = int(h5["native_payload"][0]) ^ 1
            else:
                meta = json.loads(h5["metadata_json"][()].decode())
                if corruption == "schema":
                    meta["feature_schema"]["features"] = list(
                        reversed(meta["feature_schema"]["features"])
                    )
                else:
                    meta["library_version"] = "invalid-test-version"
                h5["metadata_json"][()] = json.dumps(meta)
        with pytest.raises(ValueError):
            LoadedModel(path)
    finally:
        path.unlink(missing_ok=True)


def test_report_metrics_consistent():
    report = json.loads((REPORTS / "final_evaluation.json").read_text(encoding="utf-8"))
    for result in report["test"].values():
        assert (
            result["tp"] + result["tn"] + result["fp"] + result["fn"] == result["rows"]
        )
        assert (
            abs(result["recall"] - result["tp"] / (result["tp"] + result["fn"])) < 1e-10
        )
        assert 0 <= result["pr_auc"] <= 1

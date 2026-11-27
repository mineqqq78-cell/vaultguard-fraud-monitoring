"""HDF5 thật, native payload, không unpickle; xác minh schema/hash/thư viện."""

import hashlib
import importlib.metadata
import json
import h5py
import numpy as np
from sklearn.linear_model import LogisticRegression
from ml_pipeline.config import MODELS, now
from ml_pipeline.features import FEATURES, SCHEMA

LIBRARIES = {
    "xgboost": "xgboost",
    "lightgbm": "lightgbm",
    "logistic_regression": "scikit-learn",
}


def finalize_packages(thresholds):
    """Gắn ngưỡng kiểm định vào HDF5 thật, không thay đổi native payload."""
    import shutil

    for name in LIBRARIES:
        path = MODELS / f"{name}_model.h5"
        with h5py.File(path, "r+") as h5:
            metadata = json.loads(h5["metadata_json"][()].decode("utf-8"))
            metadata["threshold"] = thresholds[name]
            metadata["deployment"] = {
                "hybrid_alpha": thresholds["alpha"],
                "hybrid_threshold": thresholds["hybrid"],
                "best_model": thresholds["best_model"],
                "policy": thresholds["policy"],
            }
            del h5["metadata_json"]
            h5.create_dataset(
                "metadata_json",
                data=json.dumps(metadata, ensure_ascii=False, allow_nan=False),
            )
    shutil.copy2(
        MODELS / f"{thresholds['best_model']}_model.h5", MODELS / "best_model.h5"
    )


def package_model(model, name, metadata, scaler=None, calibration=None):
    native = MODELS / "native"
    native.mkdir(exist_ok=True)
    if name == "xgboost":
        path = native / "xgboost.ubj"
        model.save_model(path)
        payload = path.read_bytes()
    elif name == "lightgbm":
        path = native / "lightgbm.txt"
        model.booster_.save_model(str(path))
        payload = path.read_bytes()
    else:
        payload = json.dumps(
            {
                "coef": model.coef_.tolist(),
                "intercept": model.intercept_.tolist(),
                "classes": model.classes_.tolist(),
                "mean": scaler.mean_.tolist(),
                "scale": scaler.scale_.tolist(),
            }
        ).encode()
        (native / "logistic_regression.json").write_bytes(payload)
    metadata = {
        **metadata,
        "model_type": name,
        "format_version": 1,
        "created_at": now(),
        "library": LIBRARIES[name],
        "library_version": importlib.metadata.version(LIBRARIES[name]),
        "feature_schema": SCHEMA,
        "payload_sha256": hashlib.sha256(payload).hexdigest(),
        "calibration": calibration,
        "trusted_source": "local-project-training",
    }
    output = MODELS / f"{name}_model.h5"
    with h5py.File(output, "w") as h5:
        h5.create_dataset(
            "native_payload",
            data=np.frombuffer(payload, dtype=np.uint8),
            compression="gzip",
        )
        h5.create_dataset(
            "metadata_json", data=json.dumps(metadata, ensure_ascii=False)
        )
    return output, metadata


class LoadedModel:
    def __init__(self, path):
        path = __import__("pathlib").Path(path).resolve()
        if path.parent != MODELS.resolve() or path.suffix != ".h5":
            raise ValueError("Chỉ cho phép artifact trong thư mục models của dự án.")
        with h5py.File(path, "r") as h5:
            self.metadata = json.loads(h5["metadata_json"][()].decode("utf-8"))
            payload = h5["native_payload"][()].tobytes()
        meta = self.metadata
        if hashlib.sha256(payload).hexdigest() != meta["payload_sha256"]:
            raise ValueError("Checksum payload HDF5 không hợp lệ.")
        if meta["feature_schema"] != SCHEMA or meta["format_version"] != 1:
            raise ValueError("Schema/thứ tự đặc trưng không tương thích.")
        kind = meta["model_type"]
        if kind not in LIBRARIES or meta["library"] != LIBRARIES[kind]:
            raise ValueError("Kiểu mô hình không được phép.")
        if importlib.metadata.version(LIBRARIES[kind]) != meta["library_version"]:
            raise ValueError(
                "Phiên bản thư viện khác artifact. Hãy dùng requirements-lock.txt."
            )
        if kind == "xgboost":
            import xgboost as xgb

            self.model = xgb.Booster()
            self.model.load_model(bytearray(payload))
        elif kind == "lightgbm":
            import lightgbm as lgb

            self.model = lgb.Booster(model_str=payload.decode())
        else:
            self.model = json.loads(payload)

    def raw_predict(self, X):
        kind = self.metadata["model_type"]
        if kind == "xgboost":
            import xgboost as xgb

            return self.model.predict(
                xgb.DMatrix(X),
                iteration_range=(0, self.metadata.get("best_iteration", 0)),
            )
        if kind == "lightgbm":
            return self.model.predict(X, num_threads=2)
        coef = np.asarray(self.model["coef"])[0]
        z = ((X - self.model["mean"]) / self.model["scale"]) @ coef + self.model[
            "intercept"
        ][0]
        return 1 / (1 + np.exp(-np.clip(z, -40, 40)))

    def predict(self, X):
        p = self.raw_predict(X)
        calibration = self.metadata.get("calibration")
        if calibration:
            logit = np.log(np.clip(p, 1e-7, 1 - 1e-7) / np.clip(1 - p, 1e-7, 1))
            p = 1 / (
                1
                + np.exp(
                    -np.clip(
                        calibration["coef"] * logit + calibration["intercept"], -40, 40
                    )
                )
            )
        return p

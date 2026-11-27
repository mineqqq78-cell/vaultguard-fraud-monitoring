import json
import numpy as np
from ml_pipeline.config import MODELS, PROCESSED, REPORTS, write_json
from ml_pipeline.artifacts import LoadedModel
from scripts.download_dataset import sha256


def verify():
    manifest = json.loads((MODELS / "model_manifest.json").read_text(encoding="utf-8"))
    active = LoadedModel(MODELS / manifest["artifacts"][manifest["active"]])
    cache = PROCESSED / (
        "full.npz" if active.metadata["mode"] == "FULL_MODE" else "fast.npz"
    )
    X = np.load(cache)["X_test"][:1000]
    checks = {}
    for name, file in manifest["artifacts"].items():
        assert sha256(MODELS / file) == manifest["checksums"][name]
        loaded = LoadedModel(MODELS / file)
        p = loaded.predict(X)
        assert len(p) == len(X) and np.isfinite(p).all() and ((p >= 0) & (p <= 1)).all()
        checks[name] = {
            "checksum": True,
            "HDF5": True,
            "rows": len(X),
            "probability_valid": True,
        }
    write_json(REPORTS / "artifact_verification.json", checks)
    print(json.dumps(checks, ensure_ascii=False))
    return checks


if __name__ == "__main__":
    verify()

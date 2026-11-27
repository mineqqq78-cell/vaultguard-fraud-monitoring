"""Benchmark thật, không chỉnh mô hình/ngưỡng. Chỉ gọi API đọc dữ liệu."""

import time
import statistics
import json
import httpx
import pandas as pd
import psutil
from sqlalchemy import select
from backend.app.db import SessionLocal
from backend.app.models import User
from backend.app.auth import issue_token
from ml_pipeline.config import ROOT, MODELS, REPORTS, write_json, now
from ml_pipeline.features import features
from ml_pipeline.artifacts import LoadedModel


def benchmark():
    model = LoadedModel(MODELS / "best_model.h5")
    frame = pd.read_csv(ROOT / "data/demo/paysim_demo.csv")
    results = {
        "created_at": now(),
        "environment": "Windows / CPU, local machine",
        "inference_includes": "Native model + calibration, không gồm feature engineering/luật/DB/API",
        "api_includes": "HTTP loopback + FastAPI JWT + SQLite queries + serialization; GET read-only",
        "inference": {},
        "api": {},
        "memory_rss_bytes": psutil.Process().memory_info().rss,
    }
    for count in [1, 100, 1000, 12000]:
        X = features(frame.iloc[:count])
        model.predict(X[:1])
        timings = []
        for _ in range(5):
            start = time.perf_counter()
            model.predict(X)
            timings.append((time.perf_counter() - start) * 1000)
        results["inference"][str(count)] = {
            "median_ms": statistics.median(timings),
            "min_ms": min(timings),
            "runs": 5,
        }
    with SessionLocal() as db:
        admin = db.scalar(select(User).where(User.active == True).order_by(User.id))
        if not admin:
            raise RuntimeError("Chạy seed trước benchmark.")
        token = issue_token(admin)
    with httpx.Client(
        base_url="http://127.0.0.1:8000",
        headers={"Authorization": "Bearer " + token},
        timeout=120,
    ) as client:
        for path in [
            "/api/dashboard",
            "/api/transactions?page=1&page_size=15",
            "/api/transactions?type=TRANSFER&page_size=15",
        ]:
            timings = []
            for _ in range(5):
                start = time.perf_counter()
                response = client.get(path)
                response.raise_for_status()
                timings.append((time.perf_counter() - start) * 1000)
            results["api"][path] = {
                "median_ms": statistics.median(timings),
                "min_ms": min(timings),
                "runs": 5,
            }
    write_json(REPORTS / "benchmark.json", results)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return results


if __name__ == "__main__":
    benchmark()

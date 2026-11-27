"""Đóng gói thực hiện ngay trong training để so sánh round-trip với đối tượng gốc.
Script này xác minh artifact đã đóng gói; không nạp pickle hoặc train ngầm.
"""

import json
from ml_pipeline.artifacts import finalize_packages
from ml_pipeline.config import MODELS, write_json
from scripts.download_dataset import sha256
from scripts.verify_models import verify


def package():
    thresholds = json.loads(
        (MODELS / "risk_thresholds.json").read_text(encoding="utf-8")
    )
    thresholds["risk_high"] = thresholds["hybrid"] * 100
    thresholds["risk_levels_note"] = (
        "Cao nếu đạt ngưỡng cảnh báo validation; nghiêm trọng từ 90; trung bình từ 40 nếu chưa cảnh báo; còn lại thấp. Mức hiển thị là ưu tiên nghiệp vụ, không phải xác suất."
    )
    write_json(MODELS / "risk_thresholds.json", thresholds)
    finalize_packages(thresholds)
    manifest = json.loads((MODELS / "model_manifest.json").read_text(encoding="utf-8"))
    manifest["checksums"] = {
        name: sha256(MODELS / file) for name, file in manifest["artifacts"].items()
    }
    write_json(MODELS / "model_manifest.json", manifest)
    return verify()


if __name__ == "__main__":
    package()

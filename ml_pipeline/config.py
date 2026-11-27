from pathlib import Path
import json
import math
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PROCESSED = ROOT / "data/processed"
REPORTS = ROOT / "outputs/reports"
FIGURES = ROOT / "outputs/figures"
MODELS = ROOT / "models"
SEED = 42
TYPES = ["CASH_IN", "CASH_OUT", "DEBIT", "PAYMENT", "TRANSFER"]
RAW_COLUMNS = [
    "step",
    "type",
    "amount",
    "nameOrig",
    "oldbalanceOrg",
    "newbalanceOrig",
    "nameDest",
    "oldbalanceDest",
    "newbalanceDest",
    "isFraud",
    "isFlaggedFraud",
]


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: Path, data: dict | list) -> None:
    def normalize(value):
        if isinstance(value, dict):
            return {str(k): normalize(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [normalize(v) for v in value]
        if hasattr(value, "item"):
            value = value.item()
        if isinstance(value, float) and not math.isfinite(value):
            return None
        return value

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(normalize(data), ensure_ascii=False, indent=2, allow_nan=False),
        encoding="utf-8",
    )


for folder in (RAW, PROCESSED, REPORTS, FIGURES, MODELS, ROOT / "data/demo"):
    folder.mkdir(parents=True, exist_ok=True)

import csv
import hashlib
import io
import json
import logging
import time
import threading
from pathlib import Path
import numpy as np
import pandas as pd
from pydantic import ValidationError
from fastapi import HTTPException
from sqlalchemy import select, func, or_
from backend.app.models import *
from backend.app.ml.model_loader import LoadedModel
from backend.app.schemas import TransactionInput
from ml_pipeline.features import features, FEATURES
from ml_pipeline.rules import evaluate_rules
from ml_pipeline.config import MODELS, REPORTS

log = logging.getLogger(__name__)


def as_dict(row, exclude=()):
    return {
        column.name: getattr(row, column.name)
        for column in row.__table__.columns
        if column.name not in exclude
    }


def audit(db, user, action, detail):
    db.add(AuditLog(user_id=user.id if user else None, action=action, detail=detail))


class Runtime:
    def __init__(self):
        self.model = None
        self.error = None
        self.manifest = None
        self.thresholds = None
        self.lock = threading.RLock()

    def load(self, name=None):
        try:
            manifest = json.loads(
                (MODELS / "model_manifest.json").read_text(encoding="utf-8")
            )
            selected = name or manifest["active"]
            filename = manifest["artifacts"].get(selected)
            if not filename:
                raise ValueError("Mô hình chưa đăng ký.")
            path = MODELS / filename
            if (
                hashlib.sha256(path.read_bytes()).hexdigest()
                != manifest["checksums"][selected]
            ):
                raise ValueError("Checksum artifact không khớp registry.")
            loaded = LoadedModel(path)
            thresholds = json.loads(
                (MODELS / "risk_thresholds.json").read_text(encoding="utf-8")
            )
            with self.lock:
                self.model = loaded
                self.manifest = manifest
                self.thresholds = thresholds
                self.name = selected
                self.error = None
        except Exception as error:
            self.error = str(error)
            if not self.model:
                log.error("Không thể nạp mô hình: %s", error)
            raise

    def require(self):
        if not self.model:
            raise HTTPException(
                503,
                "Chưa có mô hình hợp lệ. Chạy notebook/huấn luyện và xác minh HDF5 trước.",
            )

    def snapshot(self):
        with self.lock:
            self.require()
            return self.model, self.name, self.thresholds.copy()

    def explain(self, X, loaded=None):
        loaded = loaded or self.model
        kind = loaded.metadata["model_type"]
        if kind == "xgboost":
            import xgboost as xgb

            values = loaded.model.predict(
                xgb.DMatrix(X),
                pred_contribs=True,
                iteration_range=(0, loaded.metadata.get("best_iteration", 0)),
            )[:, :-1]
        elif kind == "lightgbm":
            values = loaded.model.predict(X, pred_contrib=True, num_threads=2)[:, :-1]
        else:
            model = loaded.model
            values = (X - model["mean"]) / model["scale"] * np.asarray(model["coef"])[0]
        result = []
        for row, contributions in zip(X, values):
            ordered = np.argsort(-np.abs(contributions))[:4]
            result.append(
                [
                    {
                        "feature": FEATURES[int(i)],
                        "value": float(row[i]),
                        "contribution": float(contributions[i]),
                        "direction": "tang" if contributions[i] > 0 else "giam",
                    }
                    for i in ordered
                ]
            )
        return result


runtime = Runtime()


def tx_query(
    db,
    q="",
    type=None,
    step_min=None,
    step_max=None,
    risk_level=None,
    status=None,
    amount_min=None,
    amount_max=None,
):
    stmt = select(Transaction, RiskPrediction).outerjoin(
        RiskPrediction, RiskPrediction.transaction_id == Transaction.id
    )
    if q:
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        predicates = [
            Transaction.nameOrig.ilike("%" + escaped + "%", escape="\\"),
            Transaction.nameDest.ilike("%" + escaped + "%", escape="\\"),
        ]
        cleaned = q.upper().replace("TX-", "")
        if cleaned.isdigit():
            predicates.append(Transaction.id == int(cleaned))
        stmt = stmt.where(or_(*predicates))
    for value, column, operator in [
        (type, Transaction.type, "eq"),
        (step_min, Transaction.step, "min"),
        (step_max, Transaction.step, "max"),
        (risk_level, RiskPrediction.risk_level, "eq"),
        (status, Transaction.status, "eq"),
        (amount_min, Transaction.amount, "min"),
        (amount_max, Transaction.amount, "max"),
    ]:
        if value is not None:
            stmt = stmt.where(
                column == value
                if operator == "eq"
                else column >= value
                if operator == "min"
                else column <= value
            )
    return stmt


def tx_view(tx, prediction=None):
    result = as_dict(tx, exclude=("isFraud",))
    # Nhãn không được trả về trên màn hình quyết định trực tuyến.
    result["code"] = f"TX-{tx.id:07d}"
    result["prediction"] = as_dict(prediction) if prediction else None
    return result


def analyze_many(db, transactions, user):
    loaded, model_name, thresholds = runtime.snapshot()
    if not transactions:
        return []
    existing = {
        p.transaction_id: p
        for p in db.scalars(
            select(RiskPrediction).where(
                RiskPrediction.transaction_id.in_([t.id for t in transactions])
            )
        )
    }
    pending = [tx for tx in transactions if tx.id not in existing]
    if pending:
        rules = [
            as_dict(r, exclude=("created_at", "updated_at", "id"))
            for r in db.scalars(select(BusinessRule))
        ]
        rule_ids = {r.code: r.id for r in db.scalars(select(BusinessRule))}
        senders = list({tx.nameOrig for tx in pending})
        history = {sender: [] for sender in senders}
        low = min(t.step for t in pending) - 24
        high = max(t.step for t in pending)
        for item in db.scalars(
            select(Transaction).where(
                Transaction.nameOrig.in_(senders),
                Transaction.step >= low,
                Transaction.step < high,
            )
        ):
            history[item.nameOrig].append(as_dict(item))
        frame = pd.DataFrame(
            [
                {
                    "amount": t.amount,
                    "step": t.step,
                    "type": t.type,
                    "nameDest": t.nameDest,
                }
                for t in pending
            ]
        )
        X = features(frame)
        probabilities = loaded.predict(X)
        explanations = runtime.explain(X, loaded)
        registered = db.scalar(
            select(ModelVersion).where(ModelVersion.name == model_name)
        )
        if not registered or registered.version != loaded.metadata["version"]:
            raise HTTPException(
                503,
                "Registry CSDL chưa khớp phiên bản artifact. Khởi tạo CSDL phù hợp trước khi phân tích.",
            )
        best = model_name == thresholds["best_model"]
        alpha = thresholds["alpha"] if best else 1.0
        threshold = thresholds["hybrid"] if best else thresholds[model_name]
        for tx, probability, explanation in zip(pending, probabilities, explanations):
            evaluated = evaluate_rules(as_dict(tx), rules, history[tx.nameOrig])
            score = alpha * float(probability) * 100 + (1 - alpha) * evaluated["score"]
            flagged = score >= threshold * 100
            # Cảnh báo theo ngưỡng validation; mức ưu tiên hiển thị không phải xác suất.
            level = (
                "nghiem_trong"
                if score >= 90
                else "cao"
                if flagged
                else "trung_binh"
                if score >= 40
                else "thap"
            )
            details = {
                "rules": evaluated["triggered"],
                "unavailable_rules": evaluated["unavailable"],
                "features": explanation,
                "alpha": alpha,
                "alert_threshold": threshold * 100,
                "model": model_name,
                "explanation_space": "Đóng góp vào đầu ra gốc trước hiệu chỉnh; không chứng minh nguyên nhân.",
                "rules_config": rules,
                "threshold_policy": "Ngưỡng offline; luật lịch sử và cấu hình chỉnh sửa cần kiểm định riêng.",
            }
            prediction = RiskPrediction(
                transaction_id=tx.id,
                model_id=registered.id,
                ml_probability=float(probability),
                rule_score=evaluated["score"],
                hybrid_score=score,
                risk_level=level,
                model_version=loaded.metadata["version"],
                details=details,
            )
            db.add(prediction)
            db.flush()
            for rule in evaluated["triggered"]:
                db.add(
                    RuleTrigger(
                        prediction_id=prediction.id,
                        rule_id=rule_ids[rule["code"]],
                        rule_version=rule["version"],
                        reason=rule["reason"],
                    )
                )
            if flagged:
                db.add(FraudAlert(prediction_id=prediction.id))
            tx.status = "da_phan_tich"
            existing[tx.id] = prediction
        audit(
            db,
            user,
            "phan_tich_giao_dich",
            f"Phân tích {len(pending)} giao dịch; mô hình {model_name}.",
        )
        db.commit()
    return [tx_view(tx, existing[tx.id]) for tx in transactions]


def import_csv(db, content, filename, user, source="CSV người dùng"):
    digest = hashlib.sha256(content).hexdigest()
    previous = db.scalar(
        select(TransactionImport).where(TransactionImport.sha256 == digest)
    )
    if previous:
        return as_dict(previous)
    try:
        header = pd.read_csv(io.BytesIO(content), nrows=0).columns
        required = {"step", "type", "amount", "nameOrig", "nameDest"}
        if not required.issubset(header):
            raise ValueError("CSV phải có step, type, amount, nameOrig, nameDest.")
        count = 0
        for chunk in pd.read_csv(io.BytesIO(content), chunksize=5000):
            count += len(chunk)
            if count > 100000:
                raise ValueError(
                    "Tối đa 100.000 dòng mỗi tệp; chia nhỏ CSV để nhập theo lô."
                )
            for row in chunk.to_dict("records"):
                step = row["step"]
                if not np.isfinite(step) or int(step) != step:
                    raise ValueError("Step phải nguyên dương.")
                TransactionInput.model_validate(
                    {key: int(step) if key == "step" else row[key] for key in required}
                )
                if "isFraud" in row and row["isFraud"] not in (0, 1):
                    raise ValueError("Nhãn đối chiếu isFraud chỉ nhận 0/1.")
        if count == 0:
            raise ValueError("CSV không có giao dịch.")
    except ValidationError as error:
        raise HTTPException(
            422,
            "CSV có giá trị không hợp lệ. Kiểm tra số tiền không âm, step nguyên dương, loại giao dịch và mã tài khoản.",
        ) from error
    except Exception as error:
        raise HTTPException(422, "CSV không hợp lệ: " + str(error)) from error
    entry = TransactionImport(
        filename=Path(filename).name, sha256=digest, user_id=user.id, source=source
    )
    db.add(entry)
    db.flush()
    offset = 0
    try:
        for chunk in pd.read_csv(io.BytesIO(content), chunksize=5000):
            rows = []
            for row in chunk.to_dict("records"):
                offset += 1
                rows.append(
                    {
                        "import_id": entry.id,
                        "source_row": int(row.get("source_row", offset))
                        if source.startswith("PaySim")
                        else offset,
                        "step": int(row["step"]),
                        "type": row["type"],
                        "amount": float(row["amount"]),
                        "nameOrig": str(row["nameOrig"]),
                        "nameDest": str(row["nameDest"]),
                        "isFraud": int(row["isFraud"]) if "isFraud" in row else None,
                        "status": "chua_phan_tich",
                    }
                )
            db.execute(__import__("sqlalchemy").insert(Transaction), rows)
        entry.rows = count
        entry.status = "hoan_thanh"
        audit(
            db,
            user,
            "nhap_csv",
            f"{entry.filename} · {count} giao dịch · SHA256 {digest}",
        )
        db.commit()
        return as_dict(entry)
    except Exception as error:
        db.rollback()
        log.exception("Import thất bại")
        raise HTTPException(
            400, "Không nhập được CSV; mọi thay đổi đã được hoàn tác."
        ) from error


def csv_bytes(rows, columns):
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(columns)
    for row in rows:
        values = []
        for column in columns:
            value = row.get(column, "")
            # Tránh công thức khi CSV được mở bằng spreadsheet.
            if isinstance(value, str) and value.startswith(
                ("=", "+", "-", "@", "\t", "\r")
            ):
                value = "'" + value
            values.append(value)
        writer.writerow(values)
    return ("\ufeff" + stream.getvalue()).encode("utf-8")

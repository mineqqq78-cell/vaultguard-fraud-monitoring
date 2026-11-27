from contextlib import asynccontextmanager
from collections import defaultdict, deque
import json
import logging
import time
import csv
import io
import threading
from fastapi import FastAPI, Depends, HTTPException, Query, UploadFile, File, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import Response, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, func, case, or_, desc
from sqlalchemy.orm import Session
from backend.app.db import get_db, SessionLocal, engine
from backend.app.config import get_settings
from backend.app.models import *
from backend.app.auth import (
    current_user,
    admin_user,
    issue_token,
    user_view,
    password_hasher,
)
from backend.app.schemas import *
from backend.app.services import *
from backend.app.chatbot import build_chat_context, ask_gemini
from ml_pipeline.config import REPORTS, MODELS

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
)
login_attempts = defaultdict(deque)
login_lock = threading.Lock()
dummy_hash = password_hasher.hash(__import__("secrets").token_urlsafe(24))


@asynccontextmanager
async def lifespan(app):
    try:
        with SessionLocal() as db:
            active = db.scalar(
                select(ModelVersion.name).where(ModelVersion.active == True)
            )
        runtime.load(active)
    except Exception:
        logging.exception("Mô hình/registry chưa sẵn sàng, API phân tích trả 503.")
    yield


app = FastAPI(
    title="VaultGuard · API giám sát rủi ro", version="1.0.0", lifespan=lifespan
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(RequestValidationError)
async def invalid_input(request, error):
    names = {
        "step": "step mô phỏng",
        "amount": "giá trị giao dịch",
        "type": "loại giao dịch",
        "nameOrig": "tài khoản gửi",
        "nameDest": "tài khoản nhận",
        "email": "email",
        "password": "mật khẩu",
        "role": "vai trò",
        "weight": "trọng số",
        "threshold": "giá trị ngưỡng",
        "condition": "điều kiện luật",
        "page": "trang",
        "page_size": "số dòng mỗi trang",
        "isFraud": "nhãn đối chiếu (không được dùng trong dự đoán)",
        "transaction_ids": "danh sách giao dịch",
        "message": "nội dung câu hỏi",
    }
    fields = list(
        dict.fromkeys(
            names.get(str(item["loc"][-1]), str(item["loc"][-1]))
            for item in error.errors()
        )
    )
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Dữ liệu đầu vào không hợp lệ. Vui lòng kiểm tra: "
            + ", ".join(fields)
            + "."
        },
    )


@app.exception_handler(Exception)
async def unexpected_error(request, error):
    logging.exception("Lỗi chưa xử lý tại %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Có lỗi xử lý. Vui lòng kiểm tra nhật ký backend."},
    )


@app.get("/api/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(__import__("sqlalchemy").text("SELECT 1"))
        database = "ok"
    except Exception:
        database = "unavailable"
    return {
        "status": "ok" if database == "ok" and runtime.model else "degraded",
        "database": database,
        "database_engine": engine.dialect.name,
        "model_loaded": runtime.model is not None,
        "environment": get_settings().app_env,
    }


@app.post("/api/auth/login")
def login(body: LoginInput, request: Request, db: Session = Depends(get_db)):
    key = request.client.host if request.client else "local"
    now = time.monotonic()
    with login_lock:
        queue = login_attempts[key]
        while queue and now - queue[0] > 300:
            queue.popleft()
        if len(queue) >= 10:
            raise HTTPException(
                429, "Quá nhiều lần đăng nhập. Vui lòng thử lại sau 5 phút."
            )
        queue.append(now)
    user = db.scalar(select(User).where(User.email == body.email.lower().strip()))
    valid = password_hasher.verify(
        body.password, user.password_hash if user else dummy_hash
    )
    if not user or not valid or not user.active:
        audit(db, None, "dang_nhap_that_bai", "Thông tin đăng nhập không hợp lệ.")
        db.commit()
        raise HTTPException(401, "Email hoặc mật khẩu không chính xác.")
    audit(db, user, "dang_nhap", "Đăng nhập thành công.")
    db.commit()
    with login_lock:
        login_attempts[key].clear()
    return {
        "access_token": issue_token(user),
        "token_type": "bearer",
        "expires_in": get_settings().access_token_minutes * 60,
        "user": user_view(user, db),
    }


@app.get("/api/auth/me")
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return user_view(user, db)


@app.post("/api/auth/logout")
def logout(user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.token_version += 1
    audit(db, user, "dang_xuat", "Thu hồi phiên đăng nhập.")
    db.commit()
    return {"message": "Đã đăng xuất."}


@app.get("/api/transactions")
def transactions(
    q: str = Query("", max_length=100),
    type: TransactionType | None = None,
    step_min: int | None = Query(None, ge=1),
    step_max: int | None = Query(None, ge=1),
    risk_level: str | None = None,
    status: str | None = None,
    amount_min: float | None = Query(None, ge=0),
    amount_max: float | None = Query(None, ge=0),
    page: int = Query(1, ge=1),
    page_size: int = Query(15, ge=1, le=100),
    sort: str = "recent",
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    stmt = tx_query(
        db, q, type, step_min, step_max, risk_level, status, amount_min, amount_max
    )
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    order = (
        RiskPrediction.hybrid_score.desc()
        if sort == "risk"
        else Transaction.amount.desc()
        if sort == "amount"
        else Transaction.id.desc()
    )
    rows = db.execute(
        stmt.order_by(order, Transaction.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return {
        "items": [tx_view(t, p) for t, p in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@app.get("/api/transactions/export")
def export_transactions(
    q: str = "",
    type: TransactionType | None = None,
    step_min: int | None = None,
    step_max: int | None = None,
    risk_level: str | None = None,
    status: str | None = None,
    amount_min: float | None = None,
    amount_max: float | None = None,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        tx_query(
            db, q, type, step_min, step_max, risk_level, status, amount_min, amount_max
        ).limit(100000)
    ).all()
    output = []
    for tx, p in rows:
        result = tx_view(tx, p)
        result.pop("prediction")
        if p:
            result.update(
                {
                    "ml_probability": p.ml_probability,
                    "rule_score": p.rule_score,
                    "hybrid_score": p.hybrid_score,
                    "risk_level": p.risk_level,
                    "model_version": p.model_version,
                }
            )
        output.append(result)
    columns = [
        "code",
        "source_row",
        "step",
        "type",
        "amount",
        "nameOrig",
        "nameDest",
        "status",
        "ml_probability",
        "rule_score",
        "hybrid_score",
        "risk_level",
        "model_version",
    ]
    audit(db, user, "xuat_csv", f"{len(output)} dòng giao dịch, tối đa 100.000/lần.")
    db.commit()
    return Response(
        csv_bytes(output, columns),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="vaultguard-transactions.csv"'
        },
    )


@app.post("/api/transactions/import")
def upload_csv(
    file: UploadFile = File(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(422, "Chỉ hỗ trợ tệp CSV.")
    content = file.file.read(get_settings().max_upload_mb * 1024 * 1024 + 1)
    if len(content) > get_settings().max_upload_mb * 1024 * 1024:
        raise HTTPException(413, "CSV vượt giới hạn 20 MB.")
    return import_csv(db, content, file.filename, user)


@app.get("/api/imports")
def imports(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [
        as_dict(item)
        for item in db.scalars(
            select(TransactionImport).order_by(TransactionImport.id.desc()).limit(30)
        )
    ]


@app.get("/api/transactions/{transaction_id}")
def transaction_detail(
    transaction_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    tx = db.get(Transaction, transaction_id)
    if not tx:
        raise HTTPException(404, "Không tìm thấy giao dịch.")
    prediction = db.scalar(
        select(RiskPrediction).where(RiskPrediction.transaction_id == transaction_id)
    )
    result = tx_view(tx, prediction)
    imported = db.get(TransactionImport, tx.import_id) if tx.import_id else None
    result["source"] = (
        imported.source
        if imported
        else "Giao dịch nhập tay · không phải bản ghi PaySim gốc"
    )
    result["source_file"] = imported.filename if imported else None
    if prediction:
        alert = db.scalar(
            select(FraudAlert).where(FraudAlert.prediction_id == prediction.id)
        )
        result["alert_id"] = alert.id if alert else None
    return result


@app.post("/api/transactions/analyze-batch")
def batch(
    body: BatchInput, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    items = list(
        db.scalars(select(Transaction).where(Transaction.id.in_(body.transaction_ids)))
    )
    if len(items) != len(set(body.transaction_ids)):
        raise HTTPException(404, "Có giao dịch không tồn tại.")
    return {"items": analyze_many(db, items, user), "processed": len(items)}


@app.post("/api/detection/predict")
def predict(
    body: TransactionInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    runtime.require()
    tx = Transaction(**body.model_dump())
    db.add(tx)
    db.flush()
    return analyze_many(db, [tx], user)[0]


@app.post("/api/detection/predict-batch")
def predict_batch(
    body: PredictionBatch,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    runtime.require()
    items = [Transaction(**row.model_dump()) for row in body.transactions]
    db.add_all(items)
    db.flush()
    return {"items": analyze_many(db, items, user), "processed": len(items)}


@app.get("/api/dashboard")
def dashboard(
    type: TransactionType | None = None,
    step_min: int | None = Query(None, ge=1),
    step_max: int | None = Query(None, ge=1),
    risk_level: str | None = None,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    base = tx_query(
        db, type=type, step_min=step_min, step_max=step_max, risk_level=risk_level
    )
    tx_ids = base.with_only_columns(Transaction.id).subquery()
    scope = Transaction.id.in_(select(tx_ids.c.id))
    total, amount, low, high = db.execute(
        select(
            func.count(),
            func.coalesce(func.sum(Transaction.amount), 0),
            func.min(Transaction.step),
            func.max(Transaction.step),
        ).where(scope)
    ).one()
    analyzed = db.scalar(
        select(func.count())
        .select_from(RiskPrediction)
        .where(RiskPrediction.transaction_id.in_(select(tx_ids.c.id)))
    )
    alerts_base = (
        select(FraudAlert)
        .join(RiskPrediction)
        .where(RiskPrediction.transaction_id.in_(select(tx_ids.c.id)))
    )
    flagged = db.scalar(select(func.count()).select_from(alerts_base.subquery()))
    open_alerts = db.scalar(
        select(func.count()).select_from(
            alerts_base.where(
                FraudAlert.status.not_in(["da_xu_ly", "da_dong"])
            ).subquery()
        )
    )
    flagged_amount = db.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0))
        .join(RiskPrediction)
        .join(FraudAlert)
        .where(scope)
    )
    risk_rows = db.execute(
        select(RiskPrediction.risk_level, func.count())
        .where(RiskPrediction.transaction_id.in_(select(tx_ids.c.id)))
        .group_by(RiskPrediction.risk_level)
    ).all()
    types = db.execute(
        select(Transaction.type, func.count(), func.sum(Transaction.amount))
        .where(scope)
        .group_by(Transaction.type)
    ).all()
    # Bucket theo step, phù hợp phạm vi lọc; không giả timestamp real-time.
    width = max(1, ((high or 1) - (low or 1)) // 14 + 1)
    bucket = func.floor((Transaction.step - (low or 1)) / width)
    timeline = db.execute(
        select(
            bucket.label("bucket"),
            func.count(Transaction.id),
            func.count(RiskPrediction.id),
            func.count(FraudAlert.id),
        )
        .select_from(Transaction)
        .outerjoin(RiskPrediction, RiskPrediction.transaction_id == Transaction.id)
        .outerjoin(FraudAlert, FraudAlert.prediction_id == RiskPrediction.id)
        .where(scope)
        .group_by(bucket)
        .order_by(bucket)
    ).all()
    contributors = db.execute(
        select(BusinessRule.code, BusinessRule.name, func.count(RuleTrigger.id))
        .join(RuleTrigger, RuleTrigger.rule_id == BusinessRule.id)
        .join(RiskPrediction, RuleTrigger.prediction_id == RiskPrediction.id)
        .where(RiskPrediction.transaction_id.in_(select(tx_ids.c.id)))
        .group_by(BusinessRule.code, BusinessRule.name)
        .order_by(func.count(RuleTrigger.id).desc())
        .limit(5)
    ).all()
    recent = db.execute(
        base.join(FraudAlert, FraudAlert.prediction_id == RiskPrediction.id)
        .order_by(RiskPrediction.hybrid_score.desc(), Transaction.id.desc())
        .limit(5)
    ).all()
    distribution = [{"name": level, "value": count} for level, count in risk_rows]
    average = (
        db.scalar(
            select(func.avg(RiskPrediction.hybrid_score)).where(
                RiskPrediction.transaction_id.in_(select(tx_ids.c.id))
            )
        )
        or 0
    )
    return {
        "total_transactions": total,
        "analyzed": analyzed,
        "flagged": flagged,
        "high_risk": sum(n for l, n in risk_rows if l in ("cao", "nghiem_trong")),
        "open_alerts": open_alerts,
        "alert_rate": flagged / max(1, total) * 100,
        "total_amount": amount,
        "flagged_amount": flagged_amount,
        "average_risk": average,
        "step_min": low,
        "step_max": high,
        "source": "Giao dịch đã nhập và nhập tay trong hệ thống; không phải toàn bộ PaySim",
        "risk_distribution": distribution,
        "type_distribution": [
            {"name": t, "value": c, "amount": a} for t, c, a in types
        ],
        "timeline": [
            {
                "step": int((low or 1) + int(b) * width),
                "transactions": c,
                "analyzed": p,
                "alerts": a,
            }
            for b, c, p, a in timeline
        ],
        "top_rules": [{"code": c, "name": n, "count": v} for c, n, v in contributors],
        "recent": [tx_view(t, p) for t, p in recent],
        "alert_statuses": [
            {"name": s, "value": c}
            for s, c in db.execute(
                select(FraudAlert.status, func.count())
                .where(FraudAlert.id.in_(alerts_base.with_only_columns(FraudAlert.id)))
                .group_by(FraudAlert.status)
            )
        ],
    }


def alert_statement():
    return (
        select(FraudAlert, RiskPrediction, Transaction, User.name)
        .join(RiskPrediction, FraudAlert.prediction_id == RiskPrediction.id)
        .join(Transaction, RiskPrediction.transaction_id == Transaction.id)
        .outerjoin(User, FraudAlert.owner_id == User.id)
    )


def alert_view(alert, pred, tx, owner):
    return {**as_dict(alert), "owner_name": owner, "transaction": tx_view(tx, pred)}


@app.get("/api/alerts")
def alerts(
    status: str | None = None,
    risk_level: str | None = None,
    type: TransactionType | None = None,
    q: str = "",
    page: int = Query(1, ge=1),
    page_size: int = Query(15, ge=1, le=100),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    stmt = alert_statement()
    if status:
        stmt = stmt.where(FraudAlert.status == status)
    if risk_level:
        stmt = stmt.where(RiskPrediction.risk_level == risk_level)
    if type:
        stmt = stmt.where(Transaction.type == type)
    if q:
        stmt = stmt.where(Transaction.nameOrig.contains(q, autoescape=True))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.execute(
        stmt.order_by(FraudAlert.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return {
        "items": [alert_view(*row) for row in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@app.get("/api/alerts/export")
def export_alerts(
    status: str | None = None,
    risk_level: str | None = None,
    type: TransactionType | None = None,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    stmt = alert_statement()
    if status:
        stmt = stmt.where(FraudAlert.status == status)
    if risk_level:
        stmt = stmt.where(RiskPrediction.risk_level == risk_level)
    if type:
        stmt = stmt.where(Transaction.type == type)
    output = [
        {
            "id": a.id,
            "transaction": f"TX-{t.id:07d}",
            "risk": p.hybrid_score,
            "status": a.status,
            "conclusion": a.conclusion,
            "owner": owner or "",
        }
        for a, p, t, owner in db.execute(stmt.limit(100000))
    ]
    audit(db, user, "xuat_canh_bao", f"{len(output)} cảnh báo.")
    db.commit()
    return Response(
        csv_bytes(
            output, ["id", "transaction", "risk", "status", "conclusion", "owner"]
        ),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="vaultguard-alerts.csv"'},
    )


@app.get("/api/alerts/{alert_id}")
def alert_detail(
    alert_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    row = db.execute(alert_statement().where(FraudAlert.id == alert_id)).first()
    if not row:
        raise HTTPException(404, "Không tìm thấy cảnh báo.")
    result = alert_view(*row)
    result["notes"] = [
        {**as_dict(note), "author": name}
        for note, name in db.execute(
            select(AlertNote, User.name)
            .join(User)
            .where(AlertNote.alert_id == alert_id)
            .order_by(AlertNote.id)
        )
    ]
    result["history"] = [
        {**as_dict(item), "author": name}
        for item, name in db.execute(
            select(AlertHistory, User.name)
            .join(User)
            .where(AlertHistory.alert_id == alert_id)
            .order_by(AlertHistory.id)
        )
    ]
    return result


@app.patch("/api/alerts/{alert_id}")
def update_alert(
    alert_id: int,
    body: AlertUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    alert = db.get(FraudAlert, alert_id)
    if not alert:
        raise HTTPException(404, "Không tìm thấy cảnh báo.")
    if body.owner_id:
        owner = db.get(User, body.owner_id)
        if not owner or not owner.active:
            raise HTTPException(422, "Nhân viên không hợp lệ.")
    before = {
        "status": alert.status,
        "owner_id": alert.owner_id,
        "conclusion": alert.conclusion,
    }
    for key, value in body.model_dump().items():
        setattr(alert, key, value)
    db.add(
        AlertHistory(
            alert_id=alert_id,
            user_id=user.id,
            event=json.dumps(
                {"before": before, "after": body.model_dump()}, ensure_ascii=False
            ),
        )
    )
    audit(
        db,
        user,
        "xu_ly_canh_bao",
        f"Cảnh báo #{alert_id}: {body.status}, kết luận {body.conclusion}.",
    )
    db.commit()
    return alert_detail(alert_id, user, db)


@app.post("/api/alerts/{alert_id}/notes")
def add_note(
    alert_id: int,
    body: NoteInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if not db.get(FraudAlert, alert_id):
        raise HTTPException(404, "Không tìm thấy cảnh báo.")
    if not body.content.strip():
        raise HTTPException(422, "Ghi chú không được để trống.")
    db.add(AlertNote(alert_id=alert_id, user_id=user.id, content=body.content.strip()))
    audit(db, user, "ghi_chu_dieu_tra", f"Thêm ghi chú cảnh báo #{alert_id}.")
    db.commit()
    return {"message": "Đã lưu ghi chú."}


@app.get("/api/rules")
def rules(user: User = Depends(current_user), db: Session = Depends(get_db)):
    output = []
    for rule in db.scalars(select(BusinessRule).order_by(BusinessRule.code)):
        output.append(
            {
                **as_dict(rule),
                "trigger_count": db.scalar(
                    select(func.count())
                    .select_from(RuleTrigger)
                    .where(RuleTrigger.rule_id == rule.id)
                ),
            }
        )
    return output


@app.post("/api/rules")
def create_rule(
    body: RuleCreate, user: User = Depends(admin_user), db: Session = Depends(get_db)
):
    if db.scalar(select(BusinessRule).where(BusinessRule.code == body.code)):
        raise HTTPException(409, "Mã luật đã tồn tại. Chọn mã Rxxx khác.")
    rule = BusinessRule(**body.model_dump(), severity="cao", version=1)
    db.add(rule)
    db.flush()
    db.add(
        RuleVersion(
            rule_id=rule.id, user_id=user.id, version=1, config=body.model_dump()
        )
    )
    audit(
        db,
        user,
        "tao_luat",
        f"Tạo {rule.code} từ điều kiện {body.condition}; cần kiểm định riêng.",
    )
    db.commit()
    return as_dict(rule)


@app.patch("/api/rules/{rule_id}")
def update_rule(
    rule_id: int,
    body: RuleUpdate,
    user: User = Depends(admin_user),
    db: Session = Depends(get_db),
):
    rule = db.get(BusinessRule, rule_id)
    if not rule:
        raise HTTPException(404, "Không tìm thấy luật.")
    if rule.code in ("R002", "R005") and (
        body.threshold < 1 or int(body.threshold) != body.threshold
    ):
        raise HTTPException(422, "Ngưỡng số giao dịch/tài khoản phải là số nguyên >=1.")
    if rule.code == "R007" and body.threshold > 12:
        raise HTTPException(422, "Độ lệch giờ tròn không vượt 12.")
    for key, value in body.model_dump().items():
        setattr(rule, key, value)
    rule.version += 1
    db.add(
        RuleVersion(
            rule_id=rule.id,
            user_id=user.id,
            version=rule.version,
            config=as_dict(rule, exclude=("created_at", "updated_at")),
        )
    )
    audit(
        db,
        user,
        "thay_doi_luat",
        f"{rule.code} phiên bản {rule.version}; chỉ áp dụng phân tích mới, cần kiểm định ngưỡng lại.",
    )
    db.commit()
    return as_dict(rule)


@app.get("/api/rules/{rule_id}/history")
def rule_history(
    rule_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    return [
        as_dict(item)
        for item in db.scalars(
            select(RuleVersion)
            .where(RuleVersion.rule_id == rule_id)
            .order_by(RuleVersion.version.desc())
        )
    ]


@app.get("/api/models")
def models(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {
        "items": [as_dict(item) for item in db.scalars(select(ModelVersion))],
        "active": getattr(runtime, "name", None),
        "loaded": runtime.model is not None,
        "error": runtime.error,
        "thresholds": runtime.thresholds,
        "feature_schema": runtime.manifest["feature_schema"]
        if runtime.manifest
        else None,
    }


@app.get("/api/models/evaluation")
def evaluation(user: User = Depends(current_user)):
    if not (REPORTS / "final_evaluation.json").exists():
        raise HTTPException(503, "Chưa có kết quả đánh giá. Chạy notebook trước.")
    result = json.loads((REPORTS / "final_evaluation.json").read_text(encoding="utf-8"))
    result["feature_importance"] = pd.read_csv(
        REPORTS / "feature_importance.csv"
    ).to_dict("records")
    result["shap"] = json.loads(
        (REPORTS / "shap_summary.json").read_text(encoding="utf-8")
    )
    result["training"] = json.loads(
        (REPORTS / "training_summary.json").read_text(encoding="utf-8")
    )
    return result


@app.post("/api/models/activate")
def activate(
    body: ModelSelect, user: User = Depends(admin_user), db: Session = Depends(get_db)
):
    item = db.scalar(select(ModelVersion).where(ModelVersion.name == body.name))
    if not item:
        raise HTTPException(422, "Artifact chưa đăng ký.")
    try:
        runtime.load(body.name)
    except Exception as error:
        raise HTTPException(422, "Artifact không hợp lệ: " + str(error))
    for row in db.scalars(select(ModelVersion)):
        row.active = row.name == body.name
    audit(
        db,
        user,
        "chuyen_mo_hinh",
        f"Kích hoạt {body.name}; mô hình phụ sử dụng alpha=1 và ngưỡng ML validation tương ứng.",
    )
    db.commit()
    return {"active": body.name, "loaded": True}


@app.get("/api/team")
def team(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [
        {"id": u.id, "name": u.name}
        for u in db.scalars(select(User).where(User.active == True))
    ]


@app.get("/api/users")
def users(q: str = "", user: User = Depends(admin_user), db: Session = Depends(get_db)):
    stmt = select(User)
    if q:
        stmt = stmt.where(
            or_(
                User.name.contains(q, autoescape=True),
                User.email.contains(q, autoescape=True),
            )
        )
    return [
        user_view(item, db) for item in db.scalars(stmt.order_by(User.id).limit(200))
    ]


@app.post("/api/users")
def create_user(
    body: UserInput, user: User = Depends(admin_user), db: Session = Depends(get_db)
):
    if db.scalar(select(User).where(User.email == body.email.lower())):
        raise HTTPException(409, "Email đã tồn tại.")
    row = User(
        email=body.email.lower(),
        name=body.name,
        password_hash=password_hasher.hash(body.password),
        role_id=db.scalar(select(Role.id).where(Role.name == body.role)),
    )
    db.add(row)
    db.flush()
    audit(db, user, "tao_tai_khoan", f"Tạo tài khoản #{row.id} vai trò {body.role}.")
    db.commit()
    return user_view(row, db)


@app.patch("/api/users/{user_id}")
def update_user(
    user_id: int,
    body: UserUpdate,
    user: User = Depends(admin_user),
    db: Session = Depends(get_db),
):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(404, "Không tìm thấy tài khoản.")
    if target.id == user.id and (not body.active or body.role != "admin"):
        raise HTTPException(422, "Không thể tự khóa/hạ quyền phiên quản trị đang dùng.")
    target.name = body.name
    target.active = body.active
    target.role_id = db.scalar(select(Role.id).where(Role.name == body.role))
    target.token_version += 1
    if body.password:
        target.password_hash = password_hasher.hash(body.password)
    audit(
        db,
        user,
        "cap_nhat_tai_khoan",
        f"Cập nhật tài khoản #{target.id}; thu hồi các phiên cũ.",
    )
    db.commit()
    return user_view(target, db)


@app.get("/api/audit")
def audit_logs(
    q: str = "",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(admin_user),
    db: Session = Depends(get_db),
):
    stmt = select(AuditLog, User.name).outerjoin(User, AuditLog.user_id == User.id)
    if q:
        stmt = stmt.where(
            or_(
                AuditLog.action.contains(q, autoescape=True),
                AuditLog.detail.contains(q, autoescape=True),
            )
        )
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    return {
        "items": [
            {**as_dict(item), "user_name": name or "Hệ thống"}
            for item, name in db.execute(
                stmt.order_by(AuditLog.id.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@app.get("/api/settings")
def settings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(SystemSetting, "general")
    return {
        "general": row.value if row else {},
        "environment": get_settings().app_env,
        "database": engine.dialect.name,
        "version": "1.0.0",
        "model": getattr(runtime, "name", None),
        "session_minutes": get_settings().access_token_minutes,
        "max_upload_mb": get_settings().max_upload_mb,
        "source": "PaySim / Kaggle · ealaxi/paysim1",
    }


@app.patch("/api/settings")
def save_settings(
    body: SettingsUpdate,
    user: User = Depends(admin_user),
    db: Session = Depends(get_db),
):
    row = db.get(SystemSetting, "general")
    if row:
        row.value = body.model_dump()
    else:
        db.add(SystemSetting(key="general", value=body.model_dump()))
    audit(db, user, "thay_doi_cau_hinh", "Cập nhật tổ chức và tùy chọn thông báo.")
    db.commit()
    return {"message": "Đã lưu cài đặt."}


@app.get("/api/reports/evaluation")
def report(user: User = Depends(current_user), db: Session = Depends(get_db)):
    file = REPORTS / "final_evaluation.json"
    if not file.exists():
        raise HTTPException(503, "Chưa có báo cáo.")
    audit(db, user, "tai_bao_cao", "Tải kết quả đánh giá mô hình.")
    db.commit()
    return Response(
        file.read_bytes(),
        media_type="application/json",
        headers={
            "Content-Disposition": 'attachment; filename="vaultguard-evaluation.json"'
        },
    )


@app.post("/api/chat")
def chat(
    body: ChatRequest,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if not body.message.strip():
        raise HTTPException(422, "Vui lòng nhập nội dung câu hỏi.")
    context, summary = build_chat_context(
        db, body.message, body.alert_id, body.transaction_id
    )
    reply, model = ask_gemini(body.message, context, body.history)
    audit(
        db,
        user,
        "hoi_tro_ly_ai",
        f"alert_id={summary['alert_id']}, transaction_id={summary['transaction_id']}",
    )
    db.commit()
    return {"reply": reply, "model": model, "context_summary": summary}

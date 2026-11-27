import io
import json
import numpy as np
from sqlalchemy import select, func
from backend.app.models import *
from backend.app.services import runtime


def request_tx(system):
    row = system["sample"].iloc[-1]
    return {
        "step": int(row.step),
        "type": str(row.type),
        "amount": float(row.amount),
        "nameOrig": row.nameOrig,
        "nameDest": row.nameDest,
    }


def analyze(system):
    ids = list(system["db"].scalars(select(Transaction.id)))
    response = system["client"].post(
        "/api/transactions/analyze-batch",
        json={"transaction_ids": ids},
        headers=system["headers"],
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_authentication_and_expiry(system):
    c = system["client"]
    assert c.get("/api/transactions").status_code == 401
    assert (
        c.get(
            "/api/transactions", headers={"Authorization": "Bearer invalid"}
        ).status_code
        == 401
    )
    bad = c.post(
        "/api/auth/login", json={"email": "admin@test.local", "password": "incorrect"}
    )
    assert bad.status_code == 401
    response = c.post(
        "/api/auth/login",
        json={"email": "admin@test.local", "password": "TestOnly-Password42"},
    )
    assert response.status_code == 200
    assert response.json()["expires_in"] == 1800
    token = response.json()["access_token"]
    header = {"Authorization": "Bearer " + token}
    assert c.get("/api/auth/me", headers=header).json()["role"] == "admin"
    assert c.post("/api/auth/logout", headers=header).status_code == 200
    assert c.get("/api/auth/me", headers=header).status_code == 401


def test_expired_token_rejected(system):
    import jwt
    from backend.app.config import get_settings

    token = jwt.encode(
        {"sub": str(system["admin"].id), "ver": 0, "exp": 1},
        get_settings().jwt_secret,
        algorithm="HS256",
    )
    assert (
        system["client"]
        .get("/api/auth/me", headers={"Authorization": "Bearer " + token})
        .status_code
        == 401
    )


def test_authorization_checked_at_backend(system):
    c, h = system["client"], system["analyst_headers"]
    assert c.get("/api/users", headers=h).status_code == 403
    assert c.get("/api/audit", headers=h).status_code == 403
    assert (
        c.patch(
            "/api/rules/1",
            json={"threshold": 10, "weight": 10, "enabled": True},
            headers=h,
        ).status_code
        == 403
    )
    assert (
        c.post("/api/models/activate", json={"name": "xgboost"}, headers=h).status_code
        == 403
    )
    assert c.get("/api/transactions", headers=h).status_code == 200


def test_pagination_filters_sort_and_sql_input(system):
    c, h = system["client"], system["headers"]
    first = c.get("/api/transactions", params={"page_size": 2}, headers=h).json()
    second = c.get(
        "/api/transactions", params={"page_size": 2, "page": 2}, headers=h
    ).json()
    assert len(first["items"]) == 2 and first["total"] == len(system["sample"])
    assert {x["id"] for x in first["items"]}.isdisjoint(
        {x["id"] for x in second["items"]}
    )
    assert (
        c.get("/api/transactions", params={"q": "' OR 1=1 --"}, headers=h).json()[
            "total"
        ]
        == 0
    )
    assert c.get("/api/transactions", params={"page": 0}, headers=h).status_code == 422
    assert (
        c.get("/api/transactions", params={"amount_min": 1e14}, headers=h).json()[
            "total"
        ]
        == 0
    )
    row = system["sample"].iloc[0]
    filtered = c.get(
        "/api/transactions",
        params={"type": row.type, "step_min": int(row.step), "step_max": int(row.step)},
        headers=h,
    ).json()
    assert all(
        x["type"] == row.type and x["step"] == row.step for x in filtered["items"]
    )


def test_csv_duplicate_rows_preserved_file_idempotent_and_invalid_atomic(system):
    c, h = system["client"], system["headers"]
    raw = b"step,type,amount,nameOrig,nameDest\n1,TRANSFER,100,Cunit1,Cunit2\n1,TRANSFER,100,Cunit1,Cunit2\n"
    result = c.post(
        "/api/transactions/import",
        files={"file": ("unit-only.csv", raw, "text/csv")},
        headers=h,
    )
    assert result.status_code == 200 and result.json()["rows"] == 2
    result2 = c.post(
        "/api/transactions/import",
        files={"file": ("unit-only.csv", raw, "text/csv")},
        headers=h,
    )
    assert result2.json()["id"] == result.json()["id"]
    before = system["db"].scalar(select(func.count()).select_from(Transaction))
    bad = b"step,type,amount,nameOrig,nameDest\n1,TRANSFER,10,C1,C2\n2,TRANSFER,-1,C1,C2\n"
    assert (
        c.post(
            "/api/transactions/import",
            files={"file": ("bad.csv", bad, "text/csv")},
            headers=h,
        ).status_code
        == 422
    )
    assert system["db"].scalar(select(func.count()).select_from(Transaction)) == before
    assert (
        c.post(
            "/api/transactions/import",
            files={"file": ("bad.txt", raw, "text/plain")},
            headers=h,
        ).status_code
        == 422
    )


def test_prediction_matches_artifact_ignores_ground_truth_and_validates(system):
    c, h = system["client"], system["headers"]
    body = request_tx(system)
    response = c.post("/api/detection/predict", json=body, headers=h)
    assert response.status_code == 200, response.text
    p = response.json()["prediction"]
    assert 0 <= p["ml_probability"] <= 1 and 0 <= p["hybrid_score"] <= 100
    assert p["details"]["model"] == runtime.name and "isFraud" not in response.json()
    assert (
        c.post(
            "/api/detection/predict", json={**body, "isFraud": 1}, headers=h
        ).status_code
        == 422
    )
    assert (
        c.post(
            "/api/detection/predict", json={**body, "amount": -1}, headers=h
        ).status_code
        == 422
    )
    assert (
        c.post(
            "/api/detection/predict", json={**body, "type": "UNKNOWN"}, headers=h
        ).status_code
        == 422
    )
    assert (
        c.post(
            "/api/detection/predict", json={**body, "step": 1.5}, headers=h
        ).status_code
        == 422
    )


def test_missing_model_returns_503_without_saving(system):
    c, h = system["client"], system["headers"]
    model = runtime.model
    runtime.model = None
    before = system["db"].scalar(select(func.count()).select_from(Transaction))
    try:
        assert (
            c.post(
                "/api/detection/predict", json=request_tx(system), headers=h
            ).status_code
            == 503
        )
    finally:
        runtime.model = model
    assert system["db"].scalar(select(func.count()).select_from(Transaction)) == before


def test_batch_idempotent_dashboard_aggregates_and_details(system):
    analyzed = analyze(system)
    db = system["db"]
    c, h = system["client"], system["headers"]
    assert analyzed["processed"] == len(system["sample"])
    count = db.scalar(select(func.count()).select_from(RiskPrediction))
    analyze(system)
    assert db.scalar(select(func.count()).select_from(RiskPrediction)) == count
    response = c.get("/api/dashboard", headers=h)
    assert response.status_code == 200, response.text
    d = response.json()
    assert d["total_transactions"] == len(system["sample"]) and d["analyzed"] == count
    assert sum(t["transactions"] for t in d["timeline"]) == d["total_transactions"]
    assert sum(t["value"] for t in d["risk_distribution"]) == count
    assert sum(t["value"] for t in d["type_distribution"]) == len(system["sample"])
    for tx in analyzed["items"]:
        detail = c.get("/api/transactions/" + str(tx["id"]), headers=h)
        assert (
            detail.status_code == 200 and detail.json()["prediction"]["model_version"]
        )


def test_raw_prediction_batch(system):
    response = system["client"].post(
        "/api/detection/predict-batch",
        json={"transactions": [request_tx(system), request_tx(system)]},
        headers=system["headers"],
    )
    assert response.status_code == 200, response.text
    assert response.json()["processed"] == 2


def test_alert_status_assignment_note_history_and_export(system):
    analyze(system)
    c, h = system["client"], system["headers"]
    response = c.get("/api/alerts", headers=h)
    assert response.status_code == 200, response.text
    alerts = response.json()
    assert alerts["total"] > 0
    a = alerts["items"][0]
    id = a["id"]
    response = c.patch(
        "/api/alerts/" + str(id),
        json={
            "status": "dang_xem_xet",
            "owner_id": system["analyst"].id,
            "conclusion": "chua_xac_dinh",
        },
        headers=h,
    )
    assert response.status_code == 200, response.text
    assert (
        response.json()["owner_name"] == system["analyst"].name
        and response.json()["history"]
    )
    assert (
        c.post(
            f"/api/alerts/{id}/notes",
            json={"content": "Ghi chú chỉ dùng kiểm thử."},
            headers=h,
        ).status_code
        == 200
    )
    detail = c.get("/api/alerts/" + str(id), headers=h).json()
    assert detail["notes"][0]["content"] == "Ghi chú chỉ dùng kiểm thử."
    assert c.get("/api/alerts/export", headers=h).status_code == 200


def test_rules_new_template_version_disabled_and_permissions(system):
    c, h = system["client"], system["headers"]
    r = c.get("/api/rules", headers=h).json()[0]
    response = c.patch(
        "/api/rules/" + str(r["id"]),
        json={"threshold": 100, "weight": 25, "enabled": False},
        headers=h,
    )
    assert response.status_code == 200, response.text
    assert response.json()["version"] == 2
    assert len(c.get("/api/rules/" + str(r["id"]) + "/history", headers=h).json()) == 2
    new = {
        "code": "R008",
        "condition": "R006",
        "name": "Luật đơn vị kiểm thử",
        "threshold": 500,
        "weight": 20,
        "enabled": True,
    }
    assert c.post("/api/rules", json=new, headers=h).status_code == 200
    assert c.post("/api/rules", json=new, headers=h).status_code == 409
    assert (
        c.post(
            "/api/rules",
            json={**new, "code": "R009", "condition": "__import__"},
            headers=h,
        ).status_code
        == 422
    )


def test_users_lifecycle_sessions_and_audit(system):
    c, h = system["client"], system["headers"]
    created = c.post(
        "/api/users",
        json={
            "name": "Tài khoản kiểm thử",
            "email": "new@test.local",
            "password": "Secure-TestOnly42",
            "role": "analyst",
        },
        headers=h,
    )
    assert created.status_code == 200, created.text
    user = created.json()
    assert "password_hash" not in user
    login = c.post(
        "/api/auth/login",
        json={"email": user["email"], "password": "Secure-TestOnly42"},
    ).json()
    token = {"Authorization": "Bearer " + login["access_token"]}
    assert c.get("/api/auth/me", headers=token).status_code == 200
    assert (
        c.patch(
            "/api/users/" + str(user["id"]),
            json={"name": user["name"], "role": "analyst", "active": False},
            headers=h,
        ).status_code
        == 200
    )
    assert c.get("/api/auth/me", headers=token).status_code == 401
    assert (
        c.patch(
            "/api/users/" + str(system["admin"].id),
            json={"name": "Admin", "role": "analyst", "active": False},
            headers=h,
        ).status_code
        == 422
    )
    assert c.get("/api/audit", headers=h).json()["total"] > 0


def test_settings_export_models_and_cors(system):
    c, h = system["client"], system["headers"]
    assert (
        c.patch(
            "/api/settings",
            json={"organization": "Tổ chức kiểm thử", "analyst_alerts": False},
            headers=h,
        ).status_code
        == 200
    )
    assert (
        c.get("/api/settings", headers=h).json()["general"]["organization"]
        == "Tổ chức kiểm thử"
    )
    assert c.get("/api/transactions/export", headers=h).content.startswith(
        b"\xef\xbb\xbf"
    )
    assert c.get("/api/models/evaluation", headers=h).status_code == 200
    assert (
        c.post("/api/models/activate", json={"name": "lightgbm"}, headers=h).status_code
        == 200
    )
    assert c.get("/api/models", headers=h).json()["active"] == "lightgbm"
    assert (
        c.post(
            "/api/models/activate", json={"name": "../../evil"}, headers=h
        ).status_code
        == 422
    )
    cors = c.options(
        "/api/transactions",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" not in cors.headers


def test_chat_auth_validation_and_missing_key(system, monkeypatch):
    from backend.app.config import get_settings

    c, h = system["client"], system["analyst_headers"]
    assert c.post("/api/chat", json={"message": "Tổng quan?"}).status_code == 401
    assert c.post("/api/chat", json={"message": "   "}, headers=h).status_code == 422
    assert (
        c.post("/api/chat", json={"message": "a" * 1001}, headers=h).status_code == 422
    )

    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    try:
        res = c.post("/api/chat", json={"message": "Có bao nhiêu giao dịch?"}, headers=h)
        assert res.status_code == 503
        assert "GEMINI_API_KEY" in res.json()["detail"]
    finally:
        get_settings.cache_clear()


def test_chat_with_mocked_gemini_and_error_handling(system, monkeypatch):
    import httpx
    from backend.app.config import get_settings

    c, h = system["client"], system["analyst_headers"]
    analyze(system)
    alert = system["db"].scalar(select(FraudAlert).limit(1))
    assert alert is not None

    monkeypatch.setenv("GEMINI_API_KEY", "test-fake-key-do-not-log")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
    get_settings.cache_clear()

    captured = {}

    class FakeResponse:
        def __init__(self, status_code, payload):
            self.status_code = status_code
            self._payload = payload

        def json(self):
            return self._payload

    def fake_post(url, headers, payload, timeout):
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = payload
        return FakeResponse(
            200,
            {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"text": "Đề xuất: Xem xét thủ công cảnh báo này."}
                            ]
                        }
                    }
                ]
            },
        )

    try:
        monkeypatch.setattr("backend.app.chatbot._post_gemini", fake_post)
        res = c.post(
            "/api/chat",
            json={"message": "Phân tích cảnh báo này", "alert_id": alert.id},
            headers=h,
        )
        assert res.status_code == 200, res.text
        data = res.json()
        assert "Xem xét thủ công" in data["reply"]
        assert data["context_summary"]["alert_id"] == alert.id
        assert data["context_summary"]["total_transactions"] == len(system["sample"])
        assert captured["headers"]["x-goog-api-key"] == "test-fake-key-do-not-log"
        prompt_text = captured["json"]["contents"][-1]["parts"][0]["text"]
        assert "focused_item" in prompt_text
        assert "isFraud" not in prompt_text

        def fake_timeout(url, headers, payload, timeout):
            raise httpx.TimeoutException("timed out")

        monkeypatch.setattr("backend.app.chatbot._post_gemini", fake_timeout)
        assert (
            c.post("/api/chat", json={"message": "Tổng quan?"}, headers=h).status_code
            == 504
        )

        def fake_quota(url, headers, payload, timeout):
            return FakeResponse(429, {"error": "quota"})

        monkeypatch.setattr("backend.app.chatbot._post_gemini", fake_quota)
        assert (
            c.post("/api/chat", json={"message": "Tổng quan?"}, headers=h).status_code
            == 429
        )
    finally:
        get_settings.cache_clear()

import json
import httpx
from backend.app.config import get_settings
from ml_pipeline.config import REPORTS, write_json, now


def smoke():
    settings = get_settings()
    checks = {}
    fixtures = {}
    with httpx.Client(base_url="http://127.0.0.1:5173", timeout=120) as client:
        health = client.get("/api/health")
        health.raise_for_status()
        fixtures["/health"] = health.json()
        login = client.post(
            "/api/auth/login",
            json={"email": settings.admin_email, "password": settings.admin_password},
        )
        login.raise_for_status()
        checks["login"] = login.status_code
        client.headers["Authorization"] = "Bearer " + login.json()["access_token"]
        fixtures["user"] = login.json()["user"]
        for path in [
            "/auth/me",
            "/dashboard",
            "/transactions",
            "/alerts",
            "/rules",
            "/models",
            "/models/evaluation",
            "/users",
            "/team",
            "/audit",
            "/settings",
            "/imports",
        ]:
            response = client.get("/api" + path)
            response.raise_for_status()
            fixtures[path] = response.json()
            checks[path] = response.status_code
        for path in [
            "/",
            "/transactions",
            "/detection",
            "/alerts",
            "/analytics",
            "/evaluation",
            "/rules",
            "/models",
            "/users",
            "/audit",
            "/settings",
            "/fonts/BeVietnamPro-Regular.ttf",
        ]:
            response = client.get(path)
            response.raise_for_status()
            checks["frontend" + path] = response.status_code
        for path in ["/transactions/export", "/alerts/export", "/reports/evaluation"]:
            response = client.get("/api" + path)
            response.raise_for_status()
            assert len(response.content) > 0
            checks[path] = response.status_code
    write_json(
        REPORTS / "http_smoke.json",
        {
            "created_at": now(),
            "checks": checks,
            "database": fixtures["/health"]["database_engine"],
            "transactions": fixtures["/dashboard"]["total_transactions"],
            "alerts": fixtures["/dashboard"]["flagged"],
            "note": "HTTP + Vite proxy; chưa thay thế kiểm tra trực quan trong trình duyệt.",
        },
    )
    write_json(REPORTS / "ui_fixture.json", fixtures)
    print(
        f"HTTP smoke: {len(checks)} endpoints/static routes thành công; {fixtures['/dashboard']['total_transactions']} giao dịch local."
    )


if __name__ == "__main__":
    smoke()

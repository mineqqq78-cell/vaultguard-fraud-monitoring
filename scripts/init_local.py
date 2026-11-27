"""Tạo cấu hình development riêng. Không in secret/mật khẩu ra log."""

import secrets
from ml_pipeline.config import ROOT


def initialize():
    path = ROOT / ".env"
    if path.exists():
        print(".env đã tồn tại, giữ nguyên.")
        return
    secret = secrets.token_urlsafe(48)
    password = secrets.token_urlsafe(18)
    path.write_text(
        "APP_ENV=development\nDATABASE_URL=sqlite:///./data/fraud_monitoring.db\n"
        f"JWT_SECRET={secret}\nADMIN_EMAIL=admin@vaultguard.local\nADMIN_PASSWORD={password}\n",
        encoding="utf-8",
    )
    runtime = ROOT / ".runtime"
    runtime.mkdir(exist_ok=True)
    (runtime / "local-account.txt").write_text(
        f"Tài khoản local minh họa nghiệp vụ\nEmail: admin@vaultguard.local\nMật khẩu: {password}\n"
        "Đọc cục bộ, không chia sẻ hoặc commit tệp này.\n",
        encoding="utf-8",
    )
    print("Đã tạo .env và .runtime/local-account.txt. Mật khẩu không được in ra log.")


if __name__ == "__main__":
    initialize()

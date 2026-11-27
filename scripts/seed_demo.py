import json
from sqlalchemy import select
from backend.app.config import get_settings
from backend.app.db import SessionLocal
from backend.app.models import *
from backend.app.auth import password_hasher
from backend.app.services import import_csv, analyze_many, runtime
from ml_pipeline.config import ROOT, MODELS


def seed():
    settings = get_settings()
    with SessionLocal() as db:
        for name in ["admin", "analyst"]:
            if not db.scalar(select(Role).where(Role.name == name)):
                db.add(Role(name=name))
        db.commit()
        admin = db.scalar(select(User).where(User.email == settings.admin_email))
        if not admin:
            if len(settings.admin_password) < 12:
                raise ValueError(
                    "Cần ADMIN_PASSWORD ít nhất 12 ký tự trong .env để seed."
                )
            admin = User(
                email=settings.admin_email,
                name="Quản trị viên",
                role_id=db.scalar(select(Role.id).where(Role.name == "admin")),
                password_hash=password_hasher.hash(settings.admin_password),
            )
            db.add(admin)
            db.commit()
        manifest = json.loads(
            (MODELS / "model_manifest.json").read_text(encoding="utf-8")
        )
        for name, file in manifest["artifacts"].items():
            registered = db.scalar(
                select(ModelVersion).where(ModelVersion.name == name)
            )
            if registered and registered.version != manifest["version"]:
                raise RuntimeError(
                    "CSDL đang chứa phiên bản nghiên cứu khác. Tạo CSDL mới hoặc migration lưu trữ phiên bản; không ghi đè kết quả cũ."
                )
            if registered and registered.version == manifest["version"]:
                from ml_pipeline.artifacts import LoadedModel

                registered.checksum = manifest["checksums"][name]
                registered.metadata_json = LoadedModel(MODELS / file).metadata
            if not registered:
                from ml_pipeline.artifacts import LoadedModel

                loaded = LoadedModel(MODELS / file)
                db.add(
                    ModelVersion(
                        name=name,
                        version=manifest["version"],
                        artifact=file,
                        checksum=manifest["checksums"][name],
                        active=name == manifest["active"],
                        metadata_json=loaded.metadata,
                    )
                )
        rules = json.loads((MODELS / "rules_config.json").read_text(encoding="utf-8"))[
            "rules"
        ]
        for rule in rules:
            rule.setdefault("condition", rule["code"])
            if not db.scalar(
                select(BusinessRule).where(BusinessRule.code == rule["code"])
            ):
                row = BusinessRule(**rule)
                db.add(row)
                db.flush()
                db.add(
                    RuleVersion(
                        rule_id=row.id, user_id=admin.id, version=1, config=rule
                    )
                )
        if not db.get(SystemSetting, "general"):
            db.add(
                SystemSetting(
                    key="general",
                    value={"organization": "VaultGuard", "analyst_alerts": True},
                )
            )
        db.commit()
        runtime.load()
        path = ROOT / "data/demo/paysim_demo.csv"
        imported = import_csv(
            db,
            path.read_bytes(),
            path.name,
            admin,
            source="PaySim · mẫu test ngẫu nhiên seed 42",
        )
        ids = list(
            db.scalars(
                select(Transaction.id).where(Transaction.import_id == imported["id"])
            )
        )
        for start in range(0, len(ids), 500):
            items = list(
                db.scalars(
                    select(Transaction).where(
                        Transaction.id.in_(ids[start : start + 500])
                    )
                )
            )
            analyze_many(db, items, admin)
            print(
                f"Đã phân tích {min(start + 500, len(ids))}/{len(ids)} giao dịch demo.",
                flush=True,
            )
        print(
            "Seed hoàn tất. Đây là mẫu PaySim thực, không phải toàn bộ dataset.",
            flush=True,
        )


if __name__ == "__main__":
    seed()

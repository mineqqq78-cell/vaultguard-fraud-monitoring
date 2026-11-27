import json
import pytest
import pandas as pd
import numpy as np
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from backend.app.db import Base, get_db
from backend.app.models import (
    Role,
    User,
    ModelVersion,
    BusinessRule,
    RuleVersion,
    SystemSetting,
)
from backend.app.main import app
from backend.app.services import runtime, import_csv, analyze_many
from backend.app.auth import password_hasher, issue_token
from ml_pipeline.config import ROOT, MODELS
from ml_pipeline.rules import offline_scores
from ml_pipeline.features import features


@pytest.fixture(scope="session")
def paysim_fixture():
    frame = pd.read_csv(ROOT / "data/demo/paysim_demo.csv")
    runtime.load()
    rules = json.loads((MODELS / "rules_config.json").read_text(encoding="utf-8"))[
        "rules"
    ]
    p = runtime.model.predict(features(frame))
    scores = runtime.thresholds["alpha"] * p + (
        1 - runtime.thresholds["alpha"]
    ) * offline_scores(frame, rules)
    # Mẫu kiểm thử từ PaySim thật, gồm các điểm cao; không thay đổi demo hay đánh giá.
    idx = np.unique(np.r_[np.arange(5), np.argsort(-scores)[:3]])
    return frame.iloc[idx].copy()


@pytest.fixture
def system(paysim_fixture):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, expire_on_commit=False)()
    session.add_all([Role(id=1, name="admin"), Role(id=2, name="analyst")])
    session.flush()
    admin = User(
        email="admin@test.local",
        name="Quản trị kiểm thử",
        password_hash=password_hasher.hash("TestOnly-Password42"),
        role_id=1,
    )
    analyst = User(
        email="analyst@test.local",
        name="Chuyên viên kiểm thử",
        password_hash=password_hasher.hash("TestOnly-Analyst42"),
        role_id=2,
    )
    session.add_all([admin, analyst])
    session.flush()
    runtime.load()
    for name, file in runtime.manifest["artifacts"].items():
        session.add(
            ModelVersion(
                name=name,
                version=runtime.manifest["version"],
                artifact=file,
                checksum=runtime.manifest["checksums"][name],
                active=name == runtime.name,
                metadata_json={},
            )
        )
    for rule in json.loads((MODELS / "rules_config.json").read_text(encoding="utf-8"))[
        "rules"
    ]:
        rule.setdefault("condition", rule["code"])
        row = BusinessRule(**rule)
        session.add(row)
        session.flush()
        session.add(
            RuleVersion(rule_id=row.id, user_id=admin.id, version=1, config=rule)
        )
    session.add(
        SystemSetting(
            key="general", value={"organization": "Kiểm thử", "analyst_alerts": True}
        )
    )
    session.commit()
    imported = import_csv(
        session, paysim_fixture.to_csv(index=False).encode(), "paysim-test.csv", admin
    )

    def override():
        yield session

    app.dependency_overrides[get_db] = override
    with TestClient(app) as client:
        headers = {"Authorization": "Bearer " + issue_token(admin)}
        analyst_headers = {"Authorization": "Bearer " + issue_token(analyst)}
        yield {
            "client": client,
            "db": session,
            "admin": admin,
            "analyst": analyst,
            "headers": headers,
            "analyst_headers": analyst_headers,
            "sample": paysim_fixture,
        }
    app.dependency_overrides.clear()
    session.close()
    engine.dispose()
    runtime.load()

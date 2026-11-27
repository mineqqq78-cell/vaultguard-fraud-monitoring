"""Biên dịch schema MySQL 8 và ERD từ metadata, không cần mật khẩu MySQL."""

from sqlalchemy.schema import CreateTable, CreateIndex
from sqlalchemy.dialects import mysql
from backend.app.db import Base
import backend.app.models
from ml_pipeline.config import ROOT


def export():
    dialect = mysql.dialect()
    sql = [
        "-- Schema MySQL 8 sinh từ SQLAlchemy metadata. Dùng migration để vận hành.",
        "CREATE DATABASE IF NOT EXISTS fraud_monitoring_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;",
        "USE fraud_monitoring_db;",
    ]
    diagram = ["erDiagram"]
    for table in Base.metadata.sorted_tables:
        sql.append(str(CreateTable(table).compile(dialect=dialect)) + ";")
        for index in table.indexes:
            sql.append(str(CreateIndex(index).compile(dialect=dialect)) + ";")
        diagram.append("    " + table.name + " {")
        for column in table.columns:
            diagram.append(
                "        "
                + (
                    "int"
                    if "INT" in str(column.type)
                    else "string"
                    if "VARCHAR" in str(column.type)
                    else "json"
                    if str(column.type) == "JSON"
                    else "value"
                )
                + " "
                + column.name
                + (
                    " PK"
                    if column.primary_key
                    else " FK"
                    if column.foreign_keys
                    else ""
                )
            )
        diagram.append("    }")
        for fk in table.foreign_keys:
            diagram.append(
                "    "
                + fk.column.table.name
                + " ||--o{ "
                + table.name
                + " : "
                + fk.parent.name
            )
    (ROOT / "database/schema.sql").write_text("\n\n".join(sql), encoding="utf-8")
    (ROOT / "database/erd.mmd").write_text("\n".join(diagram), encoding="utf-8")
    print(f"Đã xuất schema MySQL và ERD ({len(Base.metadata.tables)} bảng).")


if __name__ == "__main__":
    export()

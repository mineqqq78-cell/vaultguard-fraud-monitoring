"""Cho phép tạo luật mới từ các điều kiện an toàn đã hỗ trợ."""

from alembic import op
import sqlalchemy as sa

revision = "002_rule_templates"
down_revision = "001_initial"
branch_labels = None
depends_on = None


def upgrade():
    columns = {
        c["name"] for c in sa.inspect(op.get_bind()).get_columns("business_rules")
    }
    if "condition" not in columns:
        op.add_column(
            "business_rules",
            sa.Column(
                "condition", sa.String(16), nullable=False, server_default="R001"
            ),
        )
    op.execute(
        sa.text(
            "UPDATE business_rules SET `condition` = code WHERE code IN ('R001','R002','R003','R004','R005','R006','R007')"
        )
    )


def downgrade():
    op.drop_column("business_rules", "condition")

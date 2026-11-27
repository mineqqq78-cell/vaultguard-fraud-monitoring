"""Schema ban đầu đầy đủ 15 bảng, chung SQLite/MySQL."""

from alembic import op
from backend.app.db import Base
import backend.app.models

revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    Base.metadata.create_all(bind=op.get_bind())


def downgrade():
    Base.metadata.drop_all(bind=op.get_bind())

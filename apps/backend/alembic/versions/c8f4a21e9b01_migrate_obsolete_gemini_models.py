"""Migrate obsolete or malformed Gemini model names to gemini-3.5-flash-lite.

Revision ID: c8f4a21e9b01
Revises: b2d7f8142b9a
Create Date: 2026-12-30 03:24:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "c8f4a21e9b01"
down_revision: Union[str, None] = "b2d7f8142b9a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TARGET_MODEL = "gemini-3.5-flash-lite"
OBSOLETE_MODELS = (
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
    "gemini-1.5-pro",
)


def upgrade() -> None:
    conn = op.get_bind()
    placeholders = ", ".join(f":m{i}" for i in range(len(OBSOLETE_MODELS)))
    params = {f"m{i}": m for i, m in enumerate(OBSOLETE_MODELS)}
    params["target"] = TARGET_MODEL
    params["malformed"] = f"{TARGET_MODEL}#%"

    conn.execute(
        sa.text(
            f"UPDATE user_settings SET preferred_model = :target "
            f"WHERE LOWER(preferred_model) IN ({placeholders}) OR preferred_model LIKE :malformed"
        ),
        params,
    )
    conn.execute(
        sa.text(
            f"UPDATE conversations SET model = :target "
            f"WHERE LOWER(model) IN ({placeholders}) OR model LIKE :malformed"
        ),
        params,
    )


def downgrade() -> None:
    # Data normalization is intentionally non-destructive; no downgrade needed.
    pass

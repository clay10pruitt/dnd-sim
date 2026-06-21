"""add_encounter_description

Revision ID: d4e8f2a1b3c5
Revises: b7a3f1c9e2d0
Create Date: 2026-06-21

Adds optional description text to encounters for tier/enemy context.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d4e8f2a1b3c5"
down_revision: Union[str, Sequence[str], None] = "b7a3f1c9e2d0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("encounters", sa.Column("description", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("encounters", "description")

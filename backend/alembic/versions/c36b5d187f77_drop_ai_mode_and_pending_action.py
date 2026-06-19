"""drop_ai_mode_and_pending_action

Revision ID: c36b5d187f77
Revises: 
Create Date: 2026-06-19 19:08:31.229660

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c36b5d187f77'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("combat_runs") as batch_op:
        batch_op.drop_column("ai_mode")
        batch_op.drop_column("pending_action")


def downgrade() -> None:
    with op.batch_alter_table("combat_runs") as batch_op:
        batch_op.add_column(sa.Column("pending_action", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("ai_mode", sa.String(length=20), nullable=False, server_default="simple"))

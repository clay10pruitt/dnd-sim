"""add_spells_table

Revision ID: b7a3f1c9e2d0
Revises: c36b5d187f77
Create Date: 2026-06-21

Adds the spells table for the 2024 PHB spell catalogue.
Creature.spell_list semantics change from list[dict] to list[int] (spell IDs),
but the JSON column type is unchanged — handled by seed.py --reset.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b7a3f1c9e2d0"
down_revision: Union[str, Sequence[str], None] = "c36b5d187f77"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "spells",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("level", sa.Integer(), nullable=False),
        sa.Column("school", sa.String(length=50), nullable=False),
        sa.Column("casting_time", sa.String(length=20), nullable=False, server_default="action"),
        sa.Column("range_type", sa.String(length=20), nullable=False, server_default="ranged"),
        sa.Column("range_ft", sa.Integer(), nullable=True),
        sa.Column("target_type", sa.String(length=20), nullable=False, server_default="enemy"),
        sa.Column("attack_type", sa.String(length=20), nullable=True),
        sa.Column("save_ability", sa.String(length=20), nullable=True),
        sa.Column("damage_dice", sa.String(length=50), nullable=True),
        sa.Column("damage_type", sa.String(length=30), nullable=True),
        sa.Column("damage_on_save_half", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("add_spellcasting_mod_to_damage", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("secondary_damage_dice", sa.String(length=50), nullable=True),
        sa.Column("secondary_damage_type", sa.String(length=30), nullable=True),
        sa.Column("healing_dice", sa.String(length=50), nullable=True),
        sa.Column("add_spellcasting_mod_to_heal", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("heal_aoe", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("aoe_type", sa.String(length=20), nullable=True),
        sa.Column("aoe_size_ft", sa.Integer(), nullable=True),
        sa.Column("aoe_affects_allies", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("aoe_affects_enemies", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("duration_rounds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("concentration", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("conditions", sa.JSON(), nullable=True),
        sa.Column("effects", sa.JSON(), nullable=True),
        sa.Column("classes", sa.JSON(), nullable=True),
        sa.Column("tags", sa.JSON(), nullable=True),
        sa.Column("source", sa.String(length=50), nullable=False, server_default="2024_PHB"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index(op.f("ix_spells_id"), "spells", ["id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_spells_id"), table_name="spells")
    op.drop_table("spells")

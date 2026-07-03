from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class Encounter(Base):
    """Saved encounter template: a map plus initial creature placements."""

    __tablename__ = "encounters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    map_id: Mapped[int] = mapped_column(Integer, ForeignKey("maps.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)

    creature_placements: Mapped[list[EncounterCreature]] = relationship(
        "EncounterCreature", back_populates="encounter", cascade="all, delete-orphan"
    )
    combat_runs: Mapped[list[CombatRun]] = relationship(
        "CombatRun", back_populates="encounter", cascade="all, delete-orphan"
    )


class EncounterCreature(Base):
    """A creature placed at a starting position within an encounter."""

    __tablename__ = "encounter_creatures"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    encounter_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("encounters.id"), nullable=False, index=True
    )
    creature_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("creatures.id"), nullable=False
    )
    start_x: Mapped[int] = mapped_column(Integer, nullable=False)
    start_y: Mapped[int] = mapped_column(Integer, nullable=False)

    # Optional team label (e.g. "players", "monsters", "neutral")
    team: Mapped[str | None] = mapped_column(String(50), nullable=True)

    encounter: Mapped[Encounter] = relationship("Encounter", back_populates="creature_placements")


class CombatRun(Base):
    """
    A single execution of an encounter.
    seed makes runs reproducible; same seed + encounter = identical outcome.
    status: "pending" | "running" | "complete"
    difficulty: 1 (simple) → 2 (tactical)
    """

    __tablename__ = "combat_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    encounter_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("encounters.id"), nullable=False, index=True
    )
    seed: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # 1=Simple, 2=Tactical
    difficulty: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    # "pending" | "running" | "complete"
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Snapshot of creature states at the start of the run (JSON)
    initial_state: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    encounter: Mapped[Encounter] = relationship("Encounter", back_populates="combat_runs")
    events: Mapped[list[CombatEvent]] = relationship(
        "CombatEvent", back_populates="run", cascade="all, delete-orphan",
        order_by="CombatEvent.sequence"
    )


class CombatEvent(Base):
    """
    One entry in the turn-by-turn combat log.
    event_type examples: "initiative", "move", "attack", "damage", "death", "death_save",
                         "spell_cast", "saving_throw", "zone_created", "zone_removed",
                         "bonus_action", "reaction", "condition",
                         "round_start", "combat_end"
    details is a free-form JSON payload specific to the event_type.
    """

    __tablename__ = "combat_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    run_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("combat_runs.id"), nullable=False, index=True
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)  # global ordering within run
    round_number: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    turn_order: Mapped[int | None] = mapped_column(Integer, nullable=True)  # initiative position
    actor_id: Mapped[int | None] = mapped_column(Integer, nullable=True)   # creature id
    actor_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    run: Mapped[CombatRun] = relationship("CombatRun", back_populates="events")

from __future__ import annotations

from datetime import datetime
from typing import Optional
from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class Encounter(Base):
    """Saved encounter template: a map plus initial creature placements."""

    __tablename__ = "encounters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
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
    team: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    encounter: Mapped[Encounter] = relationship("Encounter", back_populates="creature_placements")


class CombatRun(Base):
    """
    A single execution of an encounter.
    seed makes runs reproducible; same seed + encounter = identical outcome.
    ai_mode is mutable so it can be changed mid-run.
    status: "pending" | "running" | "complete" | "paused"
    difficulty: 1 (mindless) → 2 (simple) → 3 (tactical) → 4 (legendary)
    """

    __tablename__ = "combat_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    encounter_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("encounters.id"), nullable=False, index=True
    )
    seed: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # "simple" | "full_5e" | "manual"
    ai_mode: Mapped[str] = mapped_column(String(20), nullable=False, default="simple")

    # 1=Mindless, 2=Simple, 3=Tactical, 4=Legendary
    difficulty: Mapped[int] = mapped_column(Integer, nullable=False, default=2)

    # "pending" | "running" | "paused" | "complete"
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Snapshot of creature states at the start of the run (JSON)
    initial_state: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Pending manual action input (used in manual AI mode)
    pending_action: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    encounter: Mapped[Encounter] = relationship("Encounter", back_populates="combat_runs")
    events: Mapped[list[CombatEvent]] = relationship(
        "CombatEvent", back_populates="run", cascade="all, delete-orphan",
        order_by="CombatEvent.sequence"
    )


class CombatEvent(Base):
    """
    One entry in the turn-by-turn combat log.
    event_type examples: "initiative", "move", "attack", "damage", "death",
                         "spell_cast", "bonus_action", "reaction", "condition",
                         "round_start", "combat_end", "waiting_for_input"
    details is a free-form JSON payload specific to the event_type.
    """

    __tablename__ = "combat_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    run_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("combat_runs.id"), nullable=False, index=True
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)  # global ordering within run
    round_number: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    turn_order: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # initiative position
    actor_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)   # creature id
    actor_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    run: Mapped[CombatRun] = relationship("CombatRun", back_populates="events")

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class EncounterCreatureCreate(BaseModel):
    creature_id: int
    start_x: int = Field(ge=0)
    start_y: int = Field(ge=0)
    team: str | None = None


class EncounterCreatureResponse(EncounterCreatureCreate):
    id: int
    encounter_id: int

    model_config = {"from_attributes": True}


class EncounterCreate(BaseModel):
    name: str
    description: str | None = None
    map_id: int
    creature_placements: list[EncounterCreatureCreate] = Field(default_factory=list)


class EncounterUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    map_id: int | None = None
    creature_placements: list[EncounterCreatureCreate] | None = None


class EncounterResponse(BaseModel):
    id: int
    name: str
    description: str | None = None
    map_id: int
    created_at: datetime
    creature_placements: list[EncounterCreatureResponse] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class CombatRunCreate(BaseModel):
    encounter_id: int
    seed: int | None = None
    difficulty: int = Field(default=1, ge=1, le=2)


class CombatEventResponse(BaseModel):
    id: int
    run_id: int
    sequence: int
    round_number: int
    turn_order: int | None = None
    actor_id: int | None = None
    actor_name: str | None = None
    event_type: str
    description: str
    details: dict | None = None

    model_config = {"from_attributes": True}


class CombatRunResponse(BaseModel):
    id: int
    encounter_id: int
    seed: int | None = None
    difficulty: int = 1
    status: str
    created_at: datetime
    completed_at: datetime | None = None
    initial_state: dict | None = None
    events: list[CombatEventResponse] = Field(default_factory=list)

    model_config = {"from_attributes": True}

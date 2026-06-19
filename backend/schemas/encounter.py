from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field


class EncounterCreatureCreate(BaseModel):
    creature_id: int
    start_x: int = Field(ge=0)
    start_y: int = Field(ge=0)
    team: Optional[str] = None


class EncounterCreatureResponse(EncounterCreatureCreate):
    id: int
    encounter_id: int

    model_config = {"from_attributes": True}


class EncounterCreate(BaseModel):
    name: str
    map_id: int
    creature_placements: list[EncounterCreatureCreate] = Field(default_factory=list)


class EncounterUpdate(BaseModel):
    name: Optional[str] = None
    map_id: Optional[int] = None
    creature_placements: Optional[list[EncounterCreatureCreate]] = None


class EncounterResponse(BaseModel):
    id: int
    name: str
    map_id: int
    created_at: datetime
    creature_placements: list[EncounterCreatureResponse] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class CombatRunCreate(BaseModel):
    encounter_id: int
    seed: Optional[int] = None
    ai_mode: str = Field(default="simple", pattern="^(simple|full_5e|manual)$")
    difficulty: int = Field(default=2, ge=1, le=4)


class CombatRunPatch(BaseModel):
    ai_mode: Optional[str] = Field(default=None, pattern="^(simple|full_5e|manual)$")
    pending_action: Optional[dict[str, Any]] = None


class CombatEventResponse(BaseModel):
    id: int
    run_id: int
    sequence: int
    round_number: int
    turn_order: Optional[int] = None
    actor_id: Optional[int] = None
    actor_name: Optional[str] = None
    event_type: str
    description: str
    details: Optional[dict] = None

    model_config = {"from_attributes": True}


class CombatRunResponse(BaseModel):
    id: int
    encounter_id: int
    seed: Optional[int] = None
    ai_mode: str
    difficulty: int = 2
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    initial_state: Optional[dict] = None
    events: list[CombatEventResponse] = Field(default_factory=list)

    model_config = {"from_attributes": True}

from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Shared base
# ---------------------------------------------------------------------------

class CreatureBase(BaseModel):
    name: str
    max_hp: int = Field(gt=0)
    ac: int = Field(gt=0)
    speed: int = Field(ge=0, default=30)

    strength: int = Field(ge=1, le=30, default=10)
    dexterity: int = Field(ge=1, le=30, default=10)
    constitution: int = Field(ge=1, le=30, default=10)
    intelligence: int = Field(ge=1, le=30, default=10)
    wisdom: int = Field(ge=1, le=30, default=10)
    charisma: int = Field(ge=1, le=30, default=10)

    proficiency_bonus: int = Field(ge=2, default=2)
    saving_throw_proficiencies: list[str] = Field(default_factory=list)
    skill_proficiencies: dict[str, str] = Field(default_factory=dict)

    reactions: list[dict[str, Any]] = Field(default_factory=list)
    bonus_actions: list[dict[str, Any]] = Field(default_factory=list)

    condition_immunities: list[str] = Field(default_factory=list)
    damage_resistances: list[str] = Field(default_factory=list)
    damage_immunities: list[str] = Field(default_factory=list)
    damage_vulnerabilities: list[str] = Field(default_factory=list)

    senses: dict[str, Any] = Field(default_factory=dict)
    languages: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# PC
# ---------------------------------------------------------------------------

class PCCreate(CreatureBase):
    creature_type: Literal["pc"] = "pc"

    pc_class: str
    level: int = Field(ge=1, le=20)
    pc_subclass: Optional[str] = None
    race: Optional[str] = None
    background: Optional[str] = None
    alignment: Optional[str] = None
    personality_traits: Optional[str] = None
    ideals: Optional[str] = None
    bonds: Optional[str] = None
    flaws: Optional[str] = None

    spell_slots: Optional[dict[str, dict[str, int]]] = None
    spell_list: Optional[list[dict[str, Any]]] = None
    equipment: Optional[list[dict[str, Any]]] = None
    class_features: Optional[list[dict[str, Any]]] = None
    inspiration: bool = False
    exhaustion_level: int = Field(ge=0, le=6, default=0)


class PCUpdate(PCCreate):
    pass


# ---------------------------------------------------------------------------
# Monster
# ---------------------------------------------------------------------------

class MonsterCreate(CreatureBase):
    creature_type: Literal["monster"] = "monster"

    challenge_rating: Optional[str] = None
    experience_points: Optional[int] = None
    creature_size: Optional[str] = None
    creature_subtype: Optional[str] = None
    hit_dice: Optional[str] = None

    actions: Optional[list[dict[str, Any]]] = None
    legendary_actions: Optional[dict[str, Any]] = None
    traits: Optional[list[dict[str, Any]]] = None


class MonsterUpdate(MonsterCreate):
    pass


# ---------------------------------------------------------------------------
# Response
# ---------------------------------------------------------------------------

class CreatureResponse(BaseModel):
    id: int
    creature_type: str
    name: str
    max_hp: int
    ac: int
    speed: int
    strength: int
    dexterity: int
    constitution: int
    intelligence: int
    wisdom: int
    charisma: int
    proficiency_bonus: int
    saving_throw_proficiencies: Optional[list] = None
    skill_proficiencies: Optional[dict] = None
    reactions: Optional[list] = None
    bonus_actions: Optional[list] = None
    condition_immunities: Optional[list] = None
    damage_resistances: Optional[list] = None
    damage_immunities: Optional[list] = None
    damage_vulnerabilities: Optional[list] = None
    senses: Optional[dict] = None
    languages: Optional[list] = None

    # PC fields
    pc_class: Optional[str] = None
    pc_subclass: Optional[str] = None
    level: Optional[int] = None
    race: Optional[str] = None
    background: Optional[str] = None
    alignment: Optional[str] = None
    personality_traits: Optional[str] = None
    ideals: Optional[str] = None
    bonds: Optional[str] = None
    flaws: Optional[str] = None
    spell_slots: Optional[dict] = None
    spell_list: Optional[list] = None
    equipment: Optional[list] = None
    class_features: Optional[list] = None
    inspiration: Optional[bool] = None
    exhaustion_level: Optional[int] = None

    # Monster fields
    challenge_rating: Optional[str] = None
    experience_points: Optional[int] = None
    creature_size: Optional[str] = None
    creature_subtype: Optional[str] = None
    hit_dice: Optional[str] = None
    actions: Optional[list] = None
    legendary_actions: Optional[dict] = None
    traits: Optional[list] = None

    model_config = {"from_attributes": True}

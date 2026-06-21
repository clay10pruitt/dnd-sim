from __future__ import annotations

from typing import Any, Literal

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
    pc_subclass: str | None = None
    race: str | None = None
    background: str | None = None
    alignment: str | None = None
    personality_traits: str | None = None
    ideals: str | None = None
    bonds: str | None = None
    flaws: str | None = None

    spell_slots: dict[str, dict[str, int]] | None = None
    spell_list: list[int] | None = None  # list of Spell.id references
    equipment: list[dict[str, Any]] | None = None
    class_features: list[dict[str, Any]] | None = None
    inspiration: bool = False
    exhaustion_level: int = Field(ge=0, le=6, default=0)


class PCUpdate(PCCreate):
    pass


# ---------------------------------------------------------------------------
# Monster
# ---------------------------------------------------------------------------

class MonsterCreate(CreatureBase):
    creature_type: Literal["monster"] = "monster"

    challenge_rating: str | None = None
    experience_points: int | None = None
    creature_size: str | None = None
    creature_subtype: str | None = None
    hit_dice: str | None = None

    actions: list[dict[str, Any]] | None = None
    legendary_actions: dict[str, Any] | None = None
    traits: list[dict[str, Any]] | None = None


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
    saving_throw_proficiencies: list | None = None
    skill_proficiencies: dict | None = None
    reactions: list | None = None
    bonus_actions: list | None = None
    condition_immunities: list | None = None
    damage_resistances: list | None = None
    damage_immunities: list | None = None
    damage_vulnerabilities: list | None = None
    senses: dict | None = None
    languages: list | None = None

    # PC fields
    pc_class: str | None = None
    pc_subclass: str | None = None
    level: int | None = None
    race: str | None = None
    background: str | None = None
    alignment: str | None = None
    personality_traits: str | None = None
    ideals: str | None = None
    bonds: str | None = None
    flaws: str | None = None
    spell_slots: dict | None = None
    spell_list: list | None = None
    equipment: list | None = None
    class_features: list | None = None
    inspiration: bool | None = None
    exhaustion_level: int | None = None

    # Monster fields
    challenge_rating: str | None = None
    experience_points: int | None = None
    creature_size: str | None = None
    creature_subtype: str | None = None
    hit_dice: str | None = None
    actions: list | None = None
    legendary_actions: dict | None = None
    traits: list | None = None

    model_config = {"from_attributes": True}

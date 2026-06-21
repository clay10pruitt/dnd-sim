from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class SpellBase(BaseModel):
    name: str
    level: int = Field(ge=0, le=9)
    school: str
    casting_time: str = "action"
    range_type: str = "ranged"
    range_ft: int | None = None
    target_type: str = "enemy"

    attack_type: str | None = None
    save_ability: str | None = None

    damage_dice: str | None = None
    damage_type: str | None = None
    damage_on_save_half: bool = False
    add_spellcasting_mod_to_damage: bool = False

    secondary_damage_dice: str | None = None
    secondary_damage_type: str | None = None

    healing_dice: str | None = None
    add_spellcasting_mod_to_heal: bool = True
    heal_aoe: bool = False

    aoe_type: str | None = None
    aoe_size_ft: int | None = None
    aoe_affects_allies: bool = True
    aoe_affects_enemies: bool = True

    duration_rounds: int = 0
    concentration: bool = False

    conditions: list[str] | None = None
    effects: list[dict[str, Any]] | None = None

    classes: list[str] | None = None
    tags: list[str] | None = None

    source: str = "2024_PHB"
    description: str | None = None


class SpellCreate(SpellBase):
    source: str = "custom"


class SpellUpdate(SpellBase):
    pass


class SpellResponse(SpellBase):
    id: int

    model_config = {"from_attributes": True}

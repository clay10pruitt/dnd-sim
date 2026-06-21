"""
Spell model — canonical spell definitions for the 2024 PHB spell catalogue.

Each row represents a single spell. Creatures reference spell IDs in their
spell_list JSON column (list[int]).
"""
from __future__ import annotations

from sqlalchemy import JSON, Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class Spell(Base):
    __tablename__ = "spells"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    level: Mapped[int] = mapped_column(Integer, nullable=False)  # 0 = cantrip
    school: Mapped[str] = mapped_column(String(50), nullable=False)

    # "action" | "bonus_action" | "reaction"
    casting_time: Mapped[str] = mapped_column(String(20), nullable=False, default="action")

    # Range
    # "self" | "touch" | "ranged"
    range_type: Mapped[str] = mapped_column(String(20), nullable=False, default="ranged")
    range_ft: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # For non-AoE spells: who can this spell target?
    # "enemy" | "ally" | "self" | "any"
    target_type: Mapped[str] = mapped_column(String(20), nullable=False, default="enemy")

    # Attack roll or saving throw?
    # "ranged_spell" | "melee_spell" | None (for save-based or auto-hit)
    attack_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    # "strength" | "dexterity" | "constitution" | "intelligence" | "wisdom" | "charisma"
    save_ability: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # Primary damage
    damage_dice: Mapped[str | None] = mapped_column(String(50), nullable=True)
    damage_type: Mapped[str | None] = mapped_column(String(30), nullable=True)
    # True → half damage on successful save (Fireball-style)
    damage_on_save_half: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # True → add caster's spellcasting modifier to damage (Spiritual Weapon)
    add_spellcasting_mod_to_damage: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Secondary damage (e.g., Acid Arrow follow-up on next turn)
    secondary_damage_dice: Mapped[str | None] = mapped_column(String(50), nullable=True)
    secondary_damage_type: Mapped[str | None] = mapped_column(String(30), nullable=True)

    # Healing
    healing_dice: Mapped[str | None] = mapped_column(String(50), nullable=True)
    # True → add caster's spellcasting modifier to healing (Cure Wounds, Healing Word)
    add_spellcasting_mod_to_heal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # True → healing applies to all allies in AoE (Mass Cure Wounds)
    heal_aoe: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Area of Effect
    # "sphere" | "cube" | "cone" | "line" | "cylinder" | None
    aoe_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    aoe_size_ft: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Control which factions the AoE targets
    aoe_affects_allies: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    aoe_affects_enemies: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Duration
    # 0=instantaneous, positive=fixed rounds, -1=concentration (until dropped)
    duration_rounds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    concentration: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Conditions applied to target on hit / failed save
    # e.g. ["paralyzed"], ["blinded"], ["restrained", "poisoned"]
    conditions: Mapped[list | None] = mapped_column(JSON, nullable=True)

    # Data-driven special effects interpreted by the engine.
    # Each dict has at minimum {"type": str}; see engine/combat.py for supported types.
    effects: Mapped[list | None] = mapped_column(JSON, nullable=True)

    # Class access list, e.g. ["wizard", "sorcerer"]
    classes: Mapped[list | None] = mapped_column(JSON, nullable=True)

    # AI decision hints: "damage" | "healing" | "control" | "buff" | "debuff" | "aoe"
    tags: Mapped[list | None] = mapped_column(JSON, nullable=True)

    # "2024_PHB" for seeded spells; "custom" for user-created spells
    source: Mapped[str] = mapped_column(String(50), nullable=False, default="2024_PHB")

    description: Mapped[str | None] = mapped_column(Text, nullable=True)

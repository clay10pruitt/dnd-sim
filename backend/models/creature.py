from __future__ import annotations

from sqlalchemy import JSON, Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class Creature(Base):
    """
    Polymorphic table for both Player Characters and Monsters.
    creature_type discriminator: "pc" | "monster"
    """

    __tablename__ = "creatures"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    creature_type: Mapped[str] = mapped_column(String(10), nullable=False)  # "pc" | "monster"
    name: Mapped[str] = mapped_column(String(100), nullable=False)

    # --- Shared: Hit Points ---
    max_hp: Mapped[int] = mapped_column(Integer, nullable=False)

    # --- Shared: Armor Class & Speed ---
    ac: Mapped[int] = mapped_column(Integer, nullable=False)
    speed: Mapped[int] = mapped_column(Integer, nullable=False, default=30)

    # --- Shared: Ability Scores ---
    strength: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    dexterity: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    constitution: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    intelligence: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    wisdom: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    charisma: Mapped[int] = mapped_column(Integer, nullable=False, default=10)

    # --- Shared: Proficiency Bonus ---
    proficiency_bonus: Mapped[int] = mapped_column(Integer, nullable=False, default=2)

    # --- Shared: Saving Throw Proficiencies (list of ability names) ---
    saving_throw_proficiencies: Mapped[list | None] = mapped_column(JSON, nullable=True, default=list)

    # --- Shared: Skill Proficiencies ---
    # {"acrobatics": "proficient"|"expert"|null, ...}
    skill_proficiencies: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=dict)

    # --- Shared: Reactions, Bonus Actions ---
    # List of {name, description, uses_per_rest, current_uses, action_type}
    reactions: Mapped[list | None] = mapped_column(JSON, nullable=True, default=list)
    bonus_actions: Mapped[list | None] = mapped_column(JSON, nullable=True, default=list)

    # --- Shared: Condition Immunities & Damage Resistances ---
    condition_immunities: Mapped[list | None] = mapped_column(JSON, nullable=True, default=list)
    damage_resistances: Mapped[list | None] = mapped_column(JSON, nullable=True, default=list)
    damage_immunities: Mapped[list | None] = mapped_column(JSON, nullable=True, default=list)
    damage_vulnerabilities: Mapped[list | None] = mapped_column(JSON, nullable=True, default=list)

    # --- Shared: Senses & Languages ---
    senses: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=dict)
    languages: Mapped[list | None] = mapped_column(JSON, nullable=True, default=list)

    # =========================================================================
    # PC-only fields (null for monsters)
    # =========================================================================
    pc_class: Mapped[str | None] = mapped_column(String(50), nullable=True)
    pc_subclass: Mapped[str | None] = mapped_column(String(100), nullable=True)
    level: Mapped[int | None] = mapped_column(Integer, nullable=True)
    race: Mapped[str | None] = mapped_column(String(50), nullable=True)
    background: Mapped[str | None] = mapped_column(String(100), nullable=True)
    alignment: Mapped[str | None] = mapped_column(String(50), nullable=True)
    personality_traits: Mapped[str | None] = mapped_column(Text, nullable=True)
    ideals: Mapped[str | None] = mapped_column(Text, nullable=True)
    bonds: Mapped[str | None] = mapped_column(Text, nullable=True)
    flaws: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Spell slots: {"1": {"max": 4, "current": 4}, "2": {...}, ...}
    spell_slots: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Spell list: list of spell names/objects
    spell_list: Mapped[list | None] = mapped_column(JSON, nullable=True)

    # Equipment: list of {name, type, equipped, properties...}
    equipment: Mapped[list | None] = mapped_column(JSON, nullable=True)

    # Class features: list of {name, description, action_type, uses_per_rest, current_uses}
    class_features: Mapped[list | None] = mapped_column(JSON, nullable=True)

    # Inspiration, Exhaustion
    inspiration: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)
    exhaustion_level: Mapped[int | None] = mapped_column(Integer, nullable=True, default=0)

    # =========================================================================
    # Monster-only fields (null for PCs)
    # =========================================================================
    challenge_rating: Mapped[str | None] = mapped_column(String(10), nullable=True)
    experience_points: Mapped[int | None] = mapped_column(Integer, nullable=True)
    creature_size: Mapped[str | None] = mapped_column(String(20), nullable=True)  # Tiny/Small/Medium/etc.
    creature_subtype: Mapped[str | None] = mapped_column(String(100), nullable=True)  # e.g. "humanoid (goblinoid)"

    # Actions JSON taxonomy:
    #   Attack action — attack_bonus and/or damage_dice, no save_dc
    #   Pure save action — save_dc + save_ability (+ optional damage_dice, conditions, duration_rounds)
    # Reserved for later: on-hit save riders, recharge, damage_on_save_half
    actions: Mapped[list | None] = mapped_column(JSON, nullable=True)

    # Legendary Actions: {actions_per_round, list of {name, cost, description}}
    legendary_actions: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Traits: list of {name, description}
    traits: Mapped[list | None] = mapped_column(JSON, nullable=True)

    # Hit dice string, e.g. "2d8+2"
    hit_dice: Mapped[str | None] = mapped_column(String(20), nullable=True)

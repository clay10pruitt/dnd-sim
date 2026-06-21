"""
Unit tests for the Spell model and CRUD helpers.
Tests operate directly on the SQLAlchemy model layer without HTTP overhead.
"""
from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base
from models.spell import Spell

# ---------------------------------------------------------------------------
# In-memory SQLite fixture
# ---------------------------------------------------------------------------

TEST_DB_URL = "sqlite:///:memory:"


@pytest.fixture
def db():
    engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = Session()
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _phb_spell(db, name="Fire Bolt") -> Spell:
    s = Spell(
        name=name, level=0, school="evocation",
        range_type="ranged", range_ft=120, target_type="enemy",
        attack_type="ranged_spell",
        damage_dice="2d10", damage_type="fire",
        classes=["wizard", "sorcerer"],
        tags=["damage"],
        source="2024_PHB",
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


def _custom_spell(db, name="Custom Zap") -> Spell:
    s = Spell(
        name=name, level=1, school="evocation",
        range_type="ranged", range_ft=60, target_type="enemy",
        damage_dice="1d6", damage_type="fire",
        source="custom",
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


# ---------------------------------------------------------------------------
# Spell model basic CRUD
# ---------------------------------------------------------------------------

class TestSpellModelCRUD:
    def test_insert_and_retrieve(self, db):
        s = _phb_spell(db)
        retrieved = db.get(Spell, s.id)
        assert retrieved is not None
        assert retrieved.name == "Fire Bolt"
        assert retrieved.level == 0
        assert retrieved.source == "2024_PHB"

    def test_unique_name_constraint(self, db):
        _phb_spell(db, "Unique Bolt")
        from sqlalchemy.exc import IntegrityError
        with pytest.raises(IntegrityError):
            _phb_spell(db, "Unique Bolt")

    def test_json_fields_round_trip(self, db):
        s = Spell(
            name="JSON Spell", level=2, school="evocation",
            conditions=["blinded", "frightened"],
            effects=[{"type": "bane_die", "sides": 4}],
            classes=["wizard"],
            tags=["control", "debuff"],
        )
        db.add(s)
        db.commit()
        db.refresh(s)
        assert s.conditions == ["blinded", "frightened"]
        assert s.effects[0]["type"] == "bane_die"
        assert "control" in s.tags

    def test_delete_custom_spell(self, db):
        s = _custom_spell(db)
        spell_id = s.id
        db.delete(s)
        db.commit()
        assert db.get(Spell, spell_id) is None

    def test_update_custom_spell(self, db):
        s = _custom_spell(db)
        s.damage_dice = "2d8"
        db.commit()
        db.refresh(s)
        assert s.damage_dice == "2d8"


# ---------------------------------------------------------------------------
# Spell field defaults
# ---------------------------------------------------------------------------

class TestSpellDefaults:
    def test_concentration_default_false(self, db):
        s = _phb_spell(db)
        assert s.concentration is False

    def test_duration_default_zero(self, db):
        s = _phb_spell(db)
        assert s.duration_rounds == 0

    def test_damage_on_save_half_default_false(self, db):
        s = _phb_spell(db)
        assert s.damage_on_save_half is False

    def test_aoe_affects_both_by_default(self, db):
        s = _phb_spell(db)
        assert s.aoe_affects_allies is True
        assert s.aoe_affects_enemies is True

    def test_add_spellcasting_mod_to_heal_default_true(self, db):
        s = Spell(name="Cure Test", level=1, school="abjuration",
                  healing_dice="1d8", target_type="ally")
        db.add(s)
        db.commit()
        db.refresh(s)
        assert s.add_spellcasting_mod_to_heal is True


# ---------------------------------------------------------------------------
# Filtering (simulating what the API does)
# ---------------------------------------------------------------------------

class TestSpellFiltering:
    def test_filter_by_level(self, db):
        _phb_spell(db, "L0 Bolt")   # level 0
        _custom_spell(db, "L1 Zap")  # level 1
        l0 = db.query(Spell).filter(Spell.level == 0).all()
        assert len(l0) == 1
        assert l0[0].name == "L0 Bolt"

    def test_filter_by_source(self, db):
        _phb_spell(db)
        _custom_spell(db)
        phb = db.query(Spell).filter(Spell.source == "2024_PHB").all()
        assert len(phb) == 1

    def test_filter_by_class_in_python(self, db):
        _phb_spell(db)       # classes=["wizard","sorcerer"]
        _custom_spell(db)    # classes=None
        all_spells = db.query(Spell).all()
        wizard_spells = [s for s in all_spells if s.classes and "wizard" in s.classes]
        assert len(wizard_spells) == 1
        assert wizard_spells[0].name == "Fire Bolt"

    def test_filter_by_tag_in_python(self, db):
        _phb_spell(db)   # tags=["damage"]
        _custom_spell(db)  # tags=None
        all_spells = db.query(Spell).all()
        damage_spells = [s for s in all_spells if s.tags and "damage" in s.tags]
        assert len(damage_spells) == 1


# ---------------------------------------------------------------------------
# PHB read-only enforcement logic (API-level)
# ---------------------------------------------------------------------------

class TestPhbReadOnly:
    """
    The API enforces that PHB spells cannot be updated or deleted.
    These tests validate the business-logic condition, not the HTTP layer.
    """

    def test_phb_spell_source_is_2024_phb(self, db):
        s = _phb_spell(db)
        assert s.source == "2024_PHB"

    def test_custom_spell_source_is_custom(self, db):
        s = _custom_spell(db)
        assert s.source == "custom"

    def test_readonly_check_blocks_phb(self, db):
        s = _phb_spell(db)
        is_readonly = s.source == "2024_PHB"
        assert is_readonly

    def test_readonly_check_allows_custom(self, db):
        s = _custom_spell(db)
        is_readonly = s.source == "2024_PHB"
        assert not is_readonly

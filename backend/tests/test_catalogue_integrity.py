"""
Catalogue integrity tests for SPELL_CATALOGUE in seed.py.

Validates field correctness for every seeded spell without executing combat logic.
"""
from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base
from models.spell import Spell
from seed import SPELL_CATALOGUE

REQUIRED_FIELDS = (
    "name",
    "level",
    "school",
    "casting_time",
    "range_type",
    "target_type",
    "classes",
    "tags",
)

VALID_CASTING_TIMES = {"action", "bonus_action", "reaction"}
VALID_RANGE_TYPES = {"self", "touch", "ranged"}
VALID_TARGET_TYPES = {"self", "enemy", "ally", "any"}


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = Session()
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_catalogue_count():
    assert len(SPELL_CATALOGUE) == 75


def test_no_duplicate_names():
    names = [spell["name"] for spell in SPELL_CATALOGUE]
    assert len(names) == len(set(names))


def test_all_spells_insert_into_db(db):
    for spell_data in SPELL_CATALOGUE:
        db.add(Spell(**spell_data))
    db.commit()
    assert db.query(Spell).count() == 75


@pytest.mark.parametrize("spell_data", SPELL_CATALOGUE, ids=lambda spell: spell["name"])
class TestRequiredFields:
    def test_required_fields_present(self, spell_data: dict):
        for field in REQUIRED_FIELDS:
            assert field in spell_data, f"{spell_data.get('name')}: missing {field}"
            assert spell_data[field] is not None


@pytest.mark.parametrize("spell_data", SPELL_CATALOGUE, ids=lambda spell: spell["name"])
class TestEnumValues:
    def test_level_in_range(self, spell_data: dict):
        assert 0 <= spell_data["level"] <= 6

    def test_casting_time_valid(self, spell_data: dict):
        assert spell_data["casting_time"] in VALID_CASTING_TIMES

    def test_range_type_valid(self, spell_data: dict):
        assert spell_data["range_type"] in VALID_RANGE_TYPES

    def test_target_type_valid(self, spell_data: dict):
        assert spell_data["target_type"] in VALID_TARGET_TYPES


@pytest.mark.parametrize("spell_data", SPELL_CATALOGUE, ids=lambda spell: spell["name"])
class TestMechanicCompleteness:
    def test_has_combat_mechanic(self, spell_data: dict):
        has_mechanic = any(
            spell_data.get(field)
            for field in ("damage_dice", "healing_dice", "conditions", "effects")
        )
        assert has_mechanic, f"{spell_data['name']} has no combat mechanic fields"


@pytest.mark.parametrize("spell_data", SPELL_CATALOGUE, ids=lambda spell: spell["name"])
class TestAoEConsistency:
    def test_aoe_fields_consistent(self, spell_data: dict):
        if not spell_data.get("aoe_type"):
            return
        assert spell_data.get("aoe_size_ft") is not None
        assert isinstance(spell_data["aoe_affects_allies"], bool)
        assert isinstance(spell_data["aoe_affects_enemies"], bool)


@pytest.mark.parametrize("spell_data", SPELL_CATALOGUE, ids=lambda spell: spell["name"])
class TestClassAccess:
    def test_classes_non_empty(self, spell_data: dict):
        classes = spell_data["classes"]
        assert isinstance(classes, list)
        assert len(classes) > 0
        assert all(isinstance(cls, str) for cls in classes)


@pytest.mark.parametrize("spell_data", SPELL_CATALOGUE, ids=lambda spell: spell["name"])
class TestConcentrationDuration:
    def test_concentration_uses_duration_minus_one(self, spell_data: dict):
        if spell_data.get("concentration"):
            assert spell_data.get("duration_rounds") == -1

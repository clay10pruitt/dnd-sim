"""Regression tests for catalog feasibility heuristics."""

from add_catalog_feasibility import feasibility


def test_wish_exception_stays_hard():
    assert (
        feasibility(
            "Wish",
            "Exception",
            "cap.spell_options",
            "Replicate ≤8th-level spell path implementable; open-ended Wish stays Exception",
        )
        == "Hard"
    )


def test_light_oos_map_environment_hard():
    assert (
        feasibility(
            "Light",
            "OOS",
            "cap.map_environment",
            "Post-proto map layers; AI counterplay",
        )
        == "Hard"
    )


def test_jump_oos_movement_easy():
    assert feasibility("Jump", "OOS", "—", "Movement polish if maps need it") == "Easy"


def test_friends_oos_social_impossible():
    assert feasibility("Friends", "OOS", "—", "Social") == "Impossible"


def test_simulacrum_exception_impossible():
    assert (
        feasibility(
            "Simulacrum",
            "Exception",
            "cap.summons",
            "Open-ended duplicate; too large for AI sim",
        )
        == "Impossible"
    )


def test_druidcraft_oos_default_dash():
    assert feasibility("Druidcraft", "OOS", "—", "Non-combat") == "—"

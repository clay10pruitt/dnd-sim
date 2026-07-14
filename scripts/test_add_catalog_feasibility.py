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
    assert feasibility("Druidcraft", "OOS", "—", "Non-combat") == "Impossible"


def test_disguise_self_dynamic_hostility_hard():
    assert (
        feasibility(
            "Disguise Self",
            "Missing",
            "cap.dynamic_hostility",
            "Unrecognized until Study or they attack you; dynamic hostility",
        )
        == "Hard"
    )


def test_darkvision_oos_vision_easy():
    assert feasibility("Darkvision", "OOS", "—", "Vision; rare on lit maps") == "Easy"


def test_phantasmal_force_bounded_moderate():
    assert (
        feasibility(
            "Phantasmal Force",
            "Missing",
            "cap.special_effects",
            "Bounded Exception: ongoing damage + Study action to end (not full PHB subjectivity)",
        )
        == "Moderate"
    )


def test_true_polymorph_subset_hard():
    assert (
        feasibility(
            "True Polymorph",
            "Missing",
            "cap.transforms, cap.spell_options",
            "Predefined form subset; combat-duration Exception vs permanent open-ended",
        )
        == "Hard"
    )


def test_animal_friendship_oos_social_impossible():
    assert feasibility("Animal Friendship", "OOS", "—", "Social") == "Impossible"


def test_calm_emotions_social_edge_moderate():
    assert feasibility("Calm Emotions", "Missing", "—", "End charm/frighten; social edge") == "Moderate"


def test_illusionist_not_open_ended_moderate():
    result = feasibility(
        "Illusionist",
        "Missing",
        "cap.subclass_kits, cap.spell_options, cap.summons",
        "Kit via bounded illusion decoy options (not open-ended text)",
    )
    assert result != "Impossible"
    assert result == "Moderate"


def test_hat_of_disguise_dynamic_hostility_hard():
    assert (
        feasibility(
            "Hat of Disguise",
            "Missing",
            "cap.magic_items, cap.dynamic_hostility",
            "Same bounded path as Disguise Self",
        )
        == "Hard"
    )


def test_oos_exploration_default_dash():
    assert feasibility("Sample", "OOS", "—", "Exploration-leaning") == "—"
    assert feasibility("Detect Magic", "OOS", "—", "Exploration") == "Impossible"


def test_spare_the_dying_missing_easy():
    assert feasibility("Spare the Dying", "Missing", "—", "Stabilize; combat-adjacent") == "Easy"


def test_exception_empty_needs_dash():
    assert feasibility("Ability Score Improvement", "Exception", "—", "Handled as flat stats on creatures") == "—"


def test_crafter_oos_impossible():
    assert feasibility("Crafter", "OOS", "—", "Non-combat crafting") == "Impossible"


def test_skilled_missing_moderate():
    assert feasibility("Skilled", "Missing", "cap.feats", "Proficiency in 3 skills; combat via Search") == "Moderate"


def test_athlete_missing_moderate():
    assert (
        feasibility(
            "Athlete",
            "Missing",
            "cap.feats",
            "Stand from Prone 5 ft move; climb at walk speed; running long jump; STR/DEX +1 as flat stat",
        )
        == "Moderate"
    )


def test_pattern_table_regenerated_after_strip():
    from add_catalog_feasibility import strip_feasibility_column, transform_table_block

    block = [
        "| Pattern | Capability | Feasibility | Exemplar target | Status |",
        "|---------|------------|-------------|-----------------|--------|",
        "| Pack Tactics | cap.traits | Easy | Wolf | Done |",
    ]
    stripped = strip_feasibility_column("\n".join(block) + "\n")
    out = transform_table_block(stripped.splitlines())
    assert "Feasibility" in out[0]
    assert len(out) == 3

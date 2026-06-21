from engine.dice import SeededRoller, format_damage_breakdown, parse_dice_components


class TestSeededRoller:
    def test_same_seed_produces_same_sequence(self):
        a = SeededRoller(42)
        b = SeededRoller(42)
        assert [a.roll(20) for _ in range(5)] == [b.roll(20) for _ in range(5)]

    def test_different_seeds_diverge(self):
        a = SeededRoller(1)
        b = SeededRoller(2)
        assert [a.roll(20) for _ in range(10)] != [b.roll(20) for _ in range(10)]

    def test_roll_stays_in_range(self):
        roller = SeededRoller(99)
        for _ in range(50):
            assert 1 <= roller.roll(20) <= 20

    def test_roll_sum_includes_modifier(self):
        expected = SeededRoller(7).roll_dice(2, 6)
        total = SeededRoller(7).roll_sum(2, 6, modifier=3)
        assert total == sum(expected) + 3

    def test_advantage_takes_higher(self):
        roller = SeededRoller(123)
        d1, d2, result = roller.roll_advantage()
        assert result == max(d1, d2)

    def test_disadvantage_takes_lower(self):
        roller = SeededRoller(123)
        d1, d2, result = roller.roll_disadvantage()
        assert result == min(d1, d2)

    def test_ability_modifier(self):
        roller = SeededRoller()
        assert roller.ability_modifier(10) == 0
        assert roller.ability_modifier(16) == 3
        assert roller.ability_modifier(8) == -1

    def test_parse_and_roll_plain_number(self):
        assert SeededRoller(1).parse_and_roll("5") == 5

    def test_parse_and_roll_dice_expression(self):
        roller = SeededRoller(42)
        assert roller.parse_and_roll("2d6+3") == roller.roll_sum(2, 6, 3)

    def test_parse_and_roll_negative_modifier(self):
        expected = SeededRoller(42).roll_sum(1, 8, -1)
        assert SeededRoller(42).parse_and_roll("1d8-1") == expected


class TestFormatDamageBreakdown:
    def test_normal_roll_with_modifier(self):
        assert format_damage_breakdown("1d8", [4], 2) == "1d8+2=6"

    def test_crit_doubles_dice_expression(self):
        assert format_damage_breakdown("1d8", [4, 6], 2, crit=True, total=12) == "2d8+2=12"

    def test_no_modifier(self):
        assert format_damage_breakdown("8d6", [3, 5, 6, 4, 2, 1, 3, 4], 0) == "8d6=28"

    def test_parse_dice_components(self):
        assert parse_dice_components("2d6+3") == (2, 6, 3)
        assert parse_dice_components("1d8-1") == (1, 8, -1)

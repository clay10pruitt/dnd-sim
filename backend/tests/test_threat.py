from engine.ai.threat import W_DAMAGE, W_HP, W_PROXIMITY, W_REVENGE, compute_threat_score
from engine.combat import CombatState, ThreatLedger
from engine.grid import GridMap
from tests.conftest import make_creature_state


def _state_with_combatants(
    actor_pos: tuple[int, int],
    enemy_positions: list[tuple[int, int]],
    *,
    round_number: int = 3,
    ledger: ThreatLedger | None = None,
) -> tuple:
    grid = GridMap(20, 20, set(), set())
    actor = make_creature_state(1, name="Hero", team="heroes", position=actor_pos)
    enemies = [
        make_creature_state(i + 2, name=f"Enemy {i}", team="monsters", position=pos)
        for i, pos in enumerate(enemy_positions)
    ]
    state = CombatState(
        grid=grid,
        creatures=[actor, *enemies],
        round_number=round_number,
        threat=ledger or ThreatLedger(),
    )
    return actor, enemies, state


class TestThreatLedger:
    def test_record_damage_accumulates(self):
        ledger = ThreatLedger()
        ledger.record_damage(10, 20, 5)
        ledger.record_damage(10, 20, 3)
        assert ledger.damage[10][20] == 8

    def test_record_kill_appends(self):
        ledger = ThreatLedger()
        ledger.record_kill(5, 6, "monsters", 2)
        assert ledger.kills == [(5, 6, "monsters", 2)]


class TestComputeThreatScore:
    def test_closer_enemy_scores_higher(self):
        actor, enemies, state = _state_with_combatants((5, 5), [(6, 5), (10, 5)])
        near, far = enemies
        assert compute_threat_score(actor, near, state) > compute_threat_score(actor, far, state)

    def test_full_hp_enemy_scores_higher_than_wounded(self):
        actor, enemies, state = _state_with_combatants((5, 5), [(6, 5), (7, 5)])
        healthy, wounded = enemies
        wounded.current_hp = 5
        assert compute_threat_score(actor, healthy, state) > compute_threat_score(actor, wounded, state)

    def test_team_damage_increases_threat(self):
        actor, enemies, state = _state_with_combatants((5, 5), [(6, 5), (7, 5)])
        ally = make_creature_state(99, name="Ally", team="heroes", position=(4, 5))
        state.creatures.append(ally)
        state.threat.record_damage(enemies[0].id, ally.id, 20)
        baseline = compute_threat_score(actor, enemies[1], state)
        boosted = compute_threat_score(actor, enemies[0], state)
        assert boosted > baseline

    def test_revenge_boost_after_ally_kill(self):
        ledger = ThreatLedger()
        ledger.record_kill(killer_id=2, victim_id=99, victim_team="heroes", round_num=2)
        actor, enemies, state = _state_with_combatants(
            (5, 5), [(6, 5), (8, 5)], round_number=3, ledger=ledger,
        )
        killer, other = enemies
        assert compute_threat_score(actor, killer, state) > compute_threat_score(actor, other, state)

    def test_revenge_decays_over_rounds(self):
        ledger = ThreatLedger()
        ledger.record_kill(killer_id=2, victim_id=99, victim_team="heroes", round_num=0)
        actor, enemies, state = _state_with_combatants(
            (5, 5), [(6, 5)], round_number=6, ledger=ledger,
        )
        # At round 6, revenge weight should be 0
        score = compute_threat_score(actor, enemies[0], state)
        expected_no_revenge = (
            W_PROXIMITY * (1 / 2)  # dist 1
            + W_HP * 1.0
            + W_DAMAGE * 0.0
            + W_REVENGE * 0.0
        )
        assert score == expected_no_revenge

    def test_wounded_actor_weights_personal_damage(self):
        actor, enemies, state = _state_with_combatants((5, 5), [(6, 5), (8, 5)])
        actor.current_hp = 8  # below 50% — personal damage mode
        state.threat.record_damage(enemies[0].id, actor.id, 16)
        assert compute_threat_score(actor, enemies[0], state) > compute_threat_score(actor, enemies[1], state)

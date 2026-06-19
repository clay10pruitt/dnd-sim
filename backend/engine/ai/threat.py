"""
Threat scoring for TacticalAI target selection.

compute_threat_score returns a scalar for each enemy; the enemy with the
highest score becomes the AI's chosen target for the turn.

Factors (all in range [0, 1] before weighting):
  PROXIMITY — Chebyshev distance.  Closer is more threatening.
  HP        — Remaining HP fraction.  Higher HP = more threat (juicy target
               that hasn't been whittled down yet, or dangerous fighter).
  DAMAGE    — How much total damage this enemy has dealt to the actor's team
               (or to the actor personally if survivability is low).
  REVENGE   — Whether this enemy recently killed one of the actor's allies.
               Decays from full weight to 0 between round 0 and round 6 after
               the kill event.

Weights (tuned for 5-round average combats):
  W_PROXIMITY = 3.0   dominant — keep fights local rather than kiting
  W_HP        = 1.0   tiebreaker — prefer healthier (more dangerous) enemies
  W_DAMAGE    = 2.0   important — punish high-damage dealers
  W_REVENGE   = 2.5   important — avenge recent ally kills
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engine.combat import CombatState, CreatureState, ThreatLedger

W_PROXIMITY = 3.0
W_HP = 1.0
W_DAMAGE = 2.0
W_REVENGE = 2.5

_REVENGE_DECAY_ROUNDS = 6  # weight drops linearly to 0 over this many rounds


def _chebyshev(a: tuple[int, int], b: tuple[int, int]) -> int:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def compute_threat_score(
    actor: "CreatureState",
    enemy: "CreatureState",
    state: "CombatState",
) -> float:
    """Return a threat score for *enemy* as seen from *actor*'s perspective.

    Higher = more threatening = preferred target.
    """
    ledger: "ThreatLedger" = state.threat

    # --- PROXIMITY ---
    dist = _chebyshev(actor.position, enemy.position)
    proximity_score = 1.0 / (dist + 1)

    # --- HP ---
    hp_score = enemy.current_hp / max(enemy.max_hp, 1)

    # --- DAMAGE dealt to this actor's team ---
    allies_and_self = state.living_allies_of(actor) + [actor]
    team_max_hp = sum(c.max_hp for c in allies_and_self)
    actor_max_hp = max(actor.max_hp, 1)

    # Use a survivability proxy: if actor is healthy, weigh team damage; otherwise
    # weigh damage dealt to *the actor* (personal threat feels more pressing).
    actor_hp_frac = actor.current_hp / actor_max_hp
    if actor_hp_frac >= 0.5:
        # Healthy: care about total team damage
        enemy_damage = sum(
            ledger.damage.get(enemy.id, {}).get(ally.id, 0)
            for ally in allies_and_self
        )
        damage_score = enemy_damage / max(team_max_hp, 1)
    else:
        # Wounded: focus on who hurt *me* most
        personal_damage = ledger.damage.get(enemy.id, {}).get(actor.id, 0)
        damage_score = personal_damage / actor_max_hp

    # Clamp to [0, 1]
    damage_score = min(damage_score, 1.0)

    # --- REVENGE: enemy killed an ally recently ---
    revenge_score = 0.0
    if actor.team:
        for killer_id, victim_id, victim_team, kill_round in ledger.kills:
            if killer_id != enemy.id:
                continue
            # Only avenge allies (same team as actor, not the enemy's team)
            if victim_team != actor.team:
                continue
            rounds_ago = state.round_number - kill_round
            if rounds_ago < 0:
                continue
            weight = max(0.0, 1.0 - rounds_ago / _REVENGE_DECAY_ROUNDS)
            revenge_score = max(revenge_score, weight)

    return (
        W_PROXIMITY * proximity_score
        + W_HP * hp_score
        + W_DAMAGE * damage_score
        + W_REVENGE * revenge_score
    )

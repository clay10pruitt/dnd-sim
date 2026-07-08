# D&D Combat Simulator — Todo

Prioritized backlog synthesized from the initial product prompt, agent handoffs, completed PRs, and codebase audit (Jun 2026).

**Agents:** see also `.cursor/rules/dnd-sim.mdc` for architecture and conventions; **`wiki/index.md`** (LLM Wiki compiled from this file + codebase).

**Start here for backlog:** This file (`todo.md`) is the source of truth. Key sections for combat work:
- **Spell system — current state** — what's implemented vs stubbed for spells
- **Action economy — current state** — actions, reactions, class features, what's excluded (Rage, feats, etc.)
- **P2–P7** — prioritized open work
- **AI — deferred tactical trade-offs** — future suboptimal-action AI
- **Excluded class features** — resource-pool features not on the roadmap

**Last action-economy / combat-view update:** Conditions registry step 2 on branch `cursor/conditions-step-2` (Jun 2026). Turn-skip, movement/save hooks, centralized HP-at-zero, PC death saves (backend + CombatView replay UI). Step 1: `cursor/conditions-attack-rolls` / PR #32.

**Action class hierarchy refactor (in progress, Jun 2026):** `backend/engine/actions/` package — `Action` ABC + `ActionContext`, seven action modules (`move`, `attack`, `spell`, `bonus`, `feature`, `standard`). `_execute_turn` is now a clean dispatch-free loop; AI returns `list[Action]`. Tests updated: `test_action_economy.py` and `test_class_features.py` construct Action objects directly; `test_execute_turn.py` added (42 new integration tests). **1110 passed, 12 xfailed** on `cursor/action-class-hierarchy`.

**Last spell-system update:** PR #27 merged to `main` (Jun 2026). See **Spell system — current state** below.

---

## Vision (from initial prompt)

| Goal | Status |
|------|--------|
| Create Player Characters (full sheet) and Monsters (stat block) | Done |
| Store creatures in a database | Done |
| 2D grid maps (5 ft cells), objects, difficult terrain | Done |
| Encounters: place creatures on maps | Done |
| Run encounters with D&D 5E-style rounds and initiative | Done |
| Creatures die at 0 HP | Done — monsters instant death; PCs unconscious + death saves |
| Seeded RNG for reproducible runs | Done |
| Browser GUI: create/save creatures, maps, encounters | Done |
| Turn-by-turn combat log after run completes | Done |
| Containerization (Docker + PostgreSQL) | **Deferred** until post-prototype |

---

## Spell system — current state (post PR #27)

**75 spells** seeded in `backend/seed.py` → `Spell` DB rows. Engine entry point: `_apply_spell` in `backend/engine/combat.py`. Targeting/AoE: `backend/engine/spell_targeting.py`. Tactical cast planning: `backend/engine/ai/planner.py`.

**Test coverage:** `backend/tests/test_spells_coverage.py` (172 parametrized tests) + `test_spells_engine.py`, `test_spell_targeting.py`, `test_persistent_zones.py`, `test_action_economy.py`, `test_class_features.py`, `test_execute_turn.py` (new). Full suite: **1110 passed, 12 xfailed** (post action-class-hierarchy refactor on `cursor/action-class-hierarchy`).

### Implemented end-to-end

| Category | Count | Spells | Notes |
|----------|------:|--------|-------|
| Attack + damage | 25 | Fire Bolt, Fireball, Lightning Bolt, Hold Person (save+condition), etc. | Attack rolls, saves, half-on-save, crit/fumble, damage breakdown in logs |
| Healing | 4 | Cure Wounds, Healing Word, Heal, Mass Cure Wounds | Includes heal AoE |
| Immediate AoE damage | ~18 | Fireball, Cone of Cold, etc. | Sphere/cube/line/cone templates, LOS occlusion, per-target `saving_throw` events |
| Persistent AoE zones | 7 | Wall of Fire, Spirit Guardians, Cloud of Daggers, Cloudkill, Flaming Sphere, Black Tentacles, Blade Barrier | `global_effects` with stored cell geometry; turn-start + enter-on-move ticks; `zone_created`/`zone_removed` map overlay |
| Concentration | many | Hold Person, Spirit Guardians, etc. | One active spell per caster; CON save on damage to break; cleanup removes zones/conditions |

**Combat events:** `spell_cast` (summary), `saving_throw` (one per target, staggered map labels), `zone_created`, `zone_removed`, `concentration_break`.

**AI:** Simple/Tactical filter blocked spells via `can_cast_spell_at`; Tactical uses `ActionPlanner` for move+cast and LOS pursuit; ally-safe AoE via `find_best_aoe_placement` (avoids allies **and caster** for point-origin blasts like Fireball; self-origin e.g. Lightning Bolt still excludes caster).

### Stored effects — registered but partially mechanical

These spells **cast and store** `active_effects`; only some types change rolls:

| Effect type | Applied in combat? | Spells (examples) |
|-------------|-------------------|-------------------|
| `bless_die` / `bane_die` | Yes — attacks & saves | Bless, Bane |
| `grant_advantage_attacks_against` | Yes — weapon attacks | Faerie Fire, Guiding Bolt |
| `invisible_persistent` | Stored only | Greater Invisibility |
| `caster_heal_fraction` | Yes on spell hit | Vampiric Touch |
| `speed_reduction_ft` | Stored only | Ray of Frost |
| `prevent_healing` | Stored only | Chill Touch |
| `disadvantage_on_str_attacks` | Stored only | Ray of Enfeeblement |
| `disadvantage_on_next_attack` | Stored only | Vicious Mockery |
| `save_penalty_die` / `attack_penalty_die` | Stored only | Mind Sliver, Synaptic Static |
| `bestow_curse` | Stored only | Bestow Curse |
| `ac_bonus` | Reaction path only | **Shield** — `_try_shield_reaction` +5 AC; passive `active_effects` `ac_bonus` still unused |
| `multi_ray` | **Not implemented** | **Eldritch Blast** (2 rays), **Scorching Ray** (3 rays) — single attack only today |

### Control / utility spells — conditions without full behavior

Save-based control (Hold Person, Banishment, etc.) **apply conditions on failed save** and concentration tracking works. Attack-roll modifiers are registry-driven in `engine/conditions.py` (weapon, spell attack, and OA paths). Control gaps remain **turn/movement/puppet** behavior (Slow, Web, charmed puppet, forced flee), not roll frozensets.

| Spell | Gap |
|-------|-----|
| **Dominate Person** | `charmed` applied; **no puppet AI** (target does not fight for caster) |
| **Banishment / Fear / Hypnotic Pattern / etc.** | Condition string stored; no forced flee/skip-turn logic |
| **Slow** | Condition stored; no speed/action economy change |
| **Web / Entangle** | Condition stored; no movement restriction |
| **Fog Cloud / Sleep** | Utility-path conditions — **xfail** in coverage tests |

### Special-effect spells — seeded, engine stub only (12 xfail tests)

| Spell | Effect type | What's missing |
|-------|-------------|----------------|
| Magic Missile | `auto_hit` | Auto-hit darts (no attack roll bypass) |
| Misty Step | `teleport` | Caster teleport |
| Thunderwave | `push` | Forced movement |
| Witch Bolt | `ongoing_damage` | Repeat action to deal damage |
| Sleep | `sleep_hp_pool` | HP-pool unconsciousness |
| Chain Lightning | `chain_lightning` | Secondary targets |
| Harm | `reduce_max_hp_by_damage` | Max HP reduction |
| Irresistible Dance | `dance_ac_penalty` | AC penalty + forced movement |
| Disintegrate | `disintegrate_on_kill` | Body destruction on kill |
| Sunbeam | `reusable_line_beam` | Action-to-refire while concentrating |
| **Wall of Ice** | `wall_barrier` | Cast damage works; **no movement blocking** (line zone like Wall of Fire otherwise) |

### Not seeded (2024 PHB backlog — still out of catalogue)

Includes **Haste** (double speed + extra action), **Polymorph**, **Hex**, smite spells, summons, reactions (Counterspell, Absorb Elements), etc. Full exclusion list remains in **Spell system backlog — 2024 PHB exclusions** below.

### Known simplifications (Wall of Fire)

- In-wall cells only for ongoing damage (no 10ft heated-side adjacent damage)
- Zone direction fixed at cast time (`aoe_direction` on action)

### Next spell priorities (suggested)

1. **P2 conditions** — make stored conditions affect saves, movement, and actions globally
2. **Special effects** — Magic Missile, Misty Step, Thunderwave push, multi_ray
3. **Shield `ac_bonus`** — apply during AC check window (1 round)
4. **Dominate Person** — charmed ally uses Simple AI for caster's team
5. **Wall of Ice `wall_barrier`** — block movement through line cells
6. **Haste / Polymorph** — seed + implement action-economy / stat-swap (large)

---

## Action economy — current state (Jun 2026)

Engine dispatch: `_execute_turn` in `backend/engine/combat.py` (now a clean `for action in ai.decide_turn(): action.execute(ctx)` loop — Action class hierarchy refactor, Jun 2026). AI: `SimpleAI` / `TacticalAI` + `ActionPlanner` for move+cast. Tests: `backend/tests/test_action_economy.py`, `test_class_features.py`, `test_execute_turn.py`.

### Standard actions — implemented

| Action | Engine | AI uses it? | Notes |
|--------|--------|-------------|-------|
| **Attack** | Yes | Yes | Extra Attack (N swings before `action_used`); melee reach enforced |
| **Cast spell** | Yes | Yes | Action + bonus-action spells (`is_bonus_action`) |
| **Move** | Yes | Yes | Full `walk_path` for OA checks; smooth `path` for display |
| **Dash** | Yes | Tactical (Cunning Action BA) | Doubles remaining movement |
| **Disengage** | Yes | Yes (BA prepend when OA risk) | Sets `disengaged`; blocks OAs |
| **Dodge** | Yes | Rarely | `dodging` condition; cleared turn start |
| **Grapple** | Yes | Tactical | Athletics vs Athletics/Acrobatics; `grappled` condition |
| **Shove** | Yes | Tactical | Prone or 5 ft push |
| **Hide** | Yes | Tactical / Cunning Action | Stealth vs passive Perception → `hidden` |
| **Search** | Yes | No | Perception vs hidden enemies |
| **Use feature** | Yes | Yes (Simple + Tactical) | `engine/ai/class_features.py` dispatches resource-pool features; Channel Divinity, Action Surge, etc. |
| **Skip** | Yes | Fallback | — |

### Bonus actions — implemented

| Source | Effect |
|--------|--------|
| **Two-Weapon Fighting** | Off-hand attack after main-hand hit (`_pick_twf_offhand`) |
| **Cunning Action** (Rogue) | Dash / Disengage / Hide |
| **Nimble Escape** (Goblin) | Disengage as BA (Hide via Cunning Action path for PCs only) |
| **Martial Arts** (Monk) | Unarmed strike BA |
| **Healing Word** etc. | `is_bonus_action` spells |
| **Second Wind** (Fighter) | Heal `1d10 + level`; uses scale L4/L10/L16 |
| **Lay on Hands** (Paladin) | Spend HP pool |
| **Ki features** (Monk) | Flurry, Step of Wind, Patient Defense |
| **Hunter's Mark** (Ranger) | BA concentration mark |

### Resource-pool actions — implemented (Jun 2026)

| Feature | Class | Pool type |
|---------|-------|-----------|
| Second Wind | Fighter | `class_feature_uses` |
| Action Surge | Fighter | `class_feature_uses` |
| Indomitable | Fighter | `class_feature_uses` |
| Rage | Barbarian | `class_feature_uses` + transformation |
| Bardic Inspiration | Bard | `inspiration_pool` |
| Lay on Hands | Paladin | `hp_pools` |
| Sacred Weapon | Paladin | Channel Divinity + transformation |
| Hunter's Mark | Ranger | concentration `active_effects` |
| Monk ki suite | Monk | `point_pools["Ki"]` |
| Stroke of Luck | Rogue | `class_feature_uses` |
| Innate Sorcery | Sorcerer | transformation |
| Magical Cunning | Warlock | `class_feature_uses` |

Scaling: feature-owned on action/passive classes in [`backend/engine/features/`](backend/engine/features/). Roll modifiers: [`backend/engine/roll_modifiers.py`](backend/engine/roll_modifiers.py). Tests: `test_feature_scaling.py`, `test_resource_features.py`, `test_seed_class_scaling.py`.

Scaling: feature-owned on action/passive classes in [`backend/engine/features/`](backend/engine/features/). Roll modifiers: [`backend/engine/roll_modifiers.py`](backend/engine/roll_modifiers.py). Tests: `test_feature_scaling.py`, `test_resource_features.py`, `test_seed_class_scaling.py`, `test_ai.py` (class-feature AI).

**AI class features (Jun 2026):** [`backend/engine/ai/class_features.py`](backend/engine/ai/class_features.py) — `feature_to_action()` + phased `suggest_class_features()` for Simple (use ASAP) and Tactical (smarter gates). Action Surge queued **after** first Extra Attack batch; rogues Hide before first attack when Sneak Attack needs advantage. Future: per-creature **Creature Strategies** (see AI — deferred).

**Class Roster Test** encounter: 11 PC class templates (level 9) vs 11 pirates + **4 pirate captains** (26 placements, scattered on Open Field).

### Resource-pool PR — not implemented

**Future backlog:** Metamagic (Sorcerer), Mystic Arcanum (Warlock).

**Not planned:** Tactical Mind (Fighter) — shares Second Wind charges.

---

### Reactions — implemented

| Reaction | Trigger |
|----------|---------|
| **Opportunity attack** | Leaving melee reach (unless Disengaged); consumes `reaction_used` |
| **Shield** | Incoming hit would land; +5 AC if spell slot available |
| **Uncanny Dodge** | Rogue hit; halve weapon damage |
| **Deflect Attack** | Monk melee hit; reduce by 1d10 + DEX + level |

`reaction_used` resets at start of creature's turn.

### Passive / on-attack features — implemented

| Feature | Notes |
|---------|-------|
| **Extra Attack** | Fighter levels; monster multiattack |
| **Sneak Attack** | Once/turn qualifying weapon hit |
| **Divine Smite** | Paladin spell-slot rider on weapon hit |
| **Reckless Attack** | Barbarian-style advantage + `reckless_attacking` drawback |
| **Fighting Style: TWF** | Off-hand damage includes ability mod |
| **Unarmored Defense** | Monk AC at state build |
| **Evasion** | Rogue (seeded): 0 damage on failed DEX save, half on success |
| **Channel Divinity: Turn Undead** | WIS save → `turned` |
| **Channel Divinity: Preserve Life** | Heal allies within 30 ft |

### Conditions with mechanical effect (partial)

`engine/conditions.py` registry (Jun 2026): **step 1** attack-roll adv/dis, melee auto-crit (`paralyzed`), hidden reveal — unified across weapon/spell/OA via `resolve_attack_roll`. **step 2** turn-skip (`stunned`, `incapacitated`, `paralyzed`, `unconscious`), movement (`grappled` half speed, `restrained`/Web zero speed, frightened no-closer), save modifiers + auto-fail, charm blocks + Dominate puppet (`SimpleAI` team override), `add_condition`/`remove_condition` writers.

**Still incomplete:** Slow 1-action cap (attack **or** spell per turn); replay audit for zones/conditions timing on tokens; some spell-specific condition writers still raw `.append`.

### Frontend replay

Move + attack/save animations; **zoom** (50–200%, redraw-only via `cellSizeRef`); **queued floating labels** (stack above prior popups); **opportunity attacks** interrupt movement (attacker lunge → mover damage while finishing path). `replayCreatureStats.ts` replays HP from `attack`, `spell_cast`, `bonus_action`, `opportunity_attack`, `saving_throw`. Move events log `walk_path` (OA steps) + `path` (smooth display); OA events log `mover_from` / `mover_to`. Bonus actions and most `use_feature` actions are **log-only** on canvas.

- [x] **Deferred death on map token** — turn-start snapshot until animations settle; `collectDeferredDeathIds`; chained multi-attack anims; opacity at hit frame (~70%). Verify: Tier II seed 22, R1 turn 5.
- [x] **Turn-start HP for initiative/card** — sidebar HP/death matches turn entry until `turnReplaySettled` (not end-of-turn scrub).
- [x] **Post-move token position** — active mover holds at path destination after movement anim until turn settles (no snap-back to start cell).
- [x] **Attack label linger** — floating roll/damage labels stay visible ~3s (linger phase keeps `attacking` overlay).
- [x] **Spell slot replay** — `spell_cast` events include `resource_delta.spell_slots`; creature card shows remaining/max charges.
- [x] **Spirit Guardians log order** — `spell_cast` logged before `zone_created` for persistent AoE.
- [x] **Initiative sidebar scroll** — capped at 45% height with own scrollbar (Class Roster Test scale).
- [x] **Creature card on initiative hover** — resources/prepared spells on card only, not inline on initiative chips.
- [x] **Death save replay UI** — initiative + creature card save pips; unconscious vs dead (`death` event only); `death_save` log styling.
- [x] **Spirit Guardians zone overlay flicker** — map overlay appears when cast, then vanishes partway through the turn; reappears at next turn start. Persistent AoE zones should remain visible until `zone_removed` (or combat end).
- [x] **Concentration break log order** — `"Spirit Guardians fades away (concentration)"` (zone teardown) appears **before** `"Orin the Cleric's concentration is broken!"` (`concentration_break`). Cause/effect order should be reversed: concentration break first, then zone fade.
- [x] **Animation pipeline audit** — zones folded into `replayState`; spell_cast reveals bundled `zone_created`; aura zones follow caster position during replay.

### Not implemented — resource-pool / subsystem actions

Engine supports many resource-pool features (table above); **AI** now chooses them via `class_features.py`. Still missing or partial: **Metamagic** (Sorcerer), **Mystic Arcanum** (Warlock), **Wild Shape**, and other entries in **Excluded class features** below. Monster spell actions: **P3** backlog.

### Out of scope — Feats & Fighting Styles

**Feats and Fighting Style choices are not on the roadmap** for the combat prototype. Seed data may list them descriptively (e.g. Aldric's `Protection` reaction entry, **Fighting Style: Dueling**) but they will not be implemented unless scope changes. The only Fighting Style hook in the engine today is **Two-Weapon Fighting** (off-hand damage modifier) — incidental to TWF mechanics, not a general feat system.

---

Fix before adding new features.

- [x] **Spell slot tracking** — `_has_spell_slot` reads `actor.raw.spell_slots` but combat consumes `actor.spell_slots` (`backend/engine/ai/tactical.py` vs `backend/engine/combat.py`)
- [x] **Class feature / limited-use tracking** — `_action_available` reads template `current_uses`; `_apply_feature` increments `actor.class_feature_uses` (`backend/engine/ai/simple.py`)
- [x] **No-team combat end** — `len({c.team for c in initiative_order if c.team}) <= 1` ends combat when all teams are `None` (`backend/engine/combat.py` ~L288)
- [x] **Healing spells** — Tactical AI casts them; `_apply_spell` only applies `damage_dice` — no HP restored
- [x] **Dodge condition** — `dodging` appended on Dodge; never cleared at turn/round end

---

## P1 — Repo hygiene

Quick wins.

- [x] Configure GitHub **branch protection** on `main` (require `backend-unit`, `backend-lint`, `backend-smoke`, `frontend`)
- [x] Triage **10 open Dependabot PRs** (#14–#23)
- [x] Remove dead **`waiting_for_input`** styling from `frontend/src/components/CombatView/CombatView.tsx`
- [x] Add missing **`.env.example`** (README references it; see `backend/config.py` for vars)
- [x] Add **`target_hp` unit test** for spell/bonus events in `backend/tests/test_combat.py`

---

## P2 — Core 5E mechanics

Recurring across every agent handoff.

- [x] **Death saving throws for PCs** — `combat_damage.apply_hp_change`; turn-start `death_save` events; CombatView unconscious vs dead + save tracker
- [x] **Conditions system (step 2)** — turn-skip, movement gates, save modifiers, charm puppet, centralized HP-at-zero. **Partial:** Slow 1-action cap deferred; full conditions replay audit still open
- [x] **Opportunity attacks** — step-by-step `walk_path`; `reaction_used`; mid-movement CombatView animation
- [ ] **Reactions (full)** — OA, Shield, Uncanny Dodge, Deflect Attack implemented; **not** Counterspell, Hellish Rebuke, monster reactions, Fire Shield, … (Feats/Fighting Styles e.g. Protection — out of scope)
- [ ] **Legendary actions** — stored in monster data; not in engine

---

## P3 — Combat engine depth

Incremental rules depth. **Spell architecture (PR #27) addressed many items below** — see **Spell system — current state**.

- [x] Control spells: **condition action economy** — Hold Person skip-turn, Web restrained speed 0, Dominate charmed puppet, frightened/turned movement (partial Slow cap deferred)
- [x] **AoE spell resolution** — templates, LOS, persistent zones, saving throws (Fireball, Wall of Fire, Spirit Guardians, …)
- [x] **Saving throw resolution for spells** — per-target saves, half damage, `saving_throw` events
- [ ] Saving throw resolution for **monster actions** (`save_dc` on stat-block actions — e.g. Mummy Dreadful Glare)
- [ ] Damage resist / immunity / vulnerability (fields exist; never applied)
- [x] **Concentration tracking and breaks** — one spell per caster; CON save on damage; zone/condition cleanup
- [ ] **Combat event logging architecture review** — event ordering is ad hoc (e.g. `zone_removed` before `concentration_break`, prior Spirit Guardians `spell_cast`/`zone_created` fix). Re-evaluate logging pipeline end-to-end (emit order, replay contract, UI scrub) with a high-tier model before more spell/zone work.
- [ ] Ranged **max-range** enforcement for **weapon** attacks (spell range enforced via `within_spell_range`)
- [ ] Flanking **attack advantage** (flanking affects movement only today)
- [ ] Inspiration / exhaustion (stored; unused)
- [ ] Monster traits (Pack Tactics, Magic Resistance, etc.) — descriptive only
- [ ] **100-round cap** — stalemates end artificially (`_MAX_ROUNDS = 100`)
- [ ] **Synchronous runs** — no background worker for long fights

### Tiered default encounters — seeded but not enforced

PC class features and monster abilities from the Tier I–IV seed data that appear in stat blocks but have no engine effect yet.

#### PC class features (seed roster)
- [x] **Sneak Attack** (Rogue) — bonus dice on qualifying weapon hits
- [x] **Extra Attack** (Fighter L5+) — multiple attacks per Attack action
- [x] **Channel Divinity** (Cleric) — Turn Undead + Preserve Life
- [x] **Uncanny Dodge** (Rogue L5+) — reaction halves weapon damage
- [x] **Cunning Action** (Rogue) — BA Dash / Disengage / Hide
- [x] **Martial Arts** (Monk) — BA unarmed strike
- [x] **Reckless Attack** (Barbarian pattern) — engine supports; no Barbarian PC in seed yet
- [x] **Divine Smite** (Paladin) — spell-slot rider on hit

#### Tier I — Goblins (Open Field)
- [ ] **Goblin — Pack Tactics** — trait descriptive only (see Monster traits above)
- [ ] **Goblin Boss — Redirect Attack** — reaction; not in combat loop
- [x] **Goblin — Nimble Escape** — BA Disengage (prepended before provoking moves)

#### Tier II — Pirates (Dungeon Corridors)
- [ ] **Pirate — Enthralling Panache** — WIS save charm; action seeded, `charmed` not applied
- [ ] **Pirate Captain — Captain's Charm** — same as above

#### Tier III — Cultists (Castle Gate)
- [ ] **Fiend Cultist — Hellish Rebuke** — reaction spell; reaction loop exists but Rebuke not wired
- [ ] **Fiend Cultist — Pact Axe fire rider** — slashing only; extra 3d8 fire not modeled
- [ ] **Cultist Hierophant — spell stand-ins** — `Flame Strike` / `Dominate Person` used in place of Jallarzi's Storm / Mass Suggestion (not in catalogue)
- [x] **Roster rebalance** — 5× Cultist (CR 2), 1× Fiend Cultist, 1× Cultist Hierophant (was 4× Fiend + 1× Hierophant)

#### Tier IV — Mummy Lord (Chaotic Cavern)
- [ ] **Mummy Lord — Dreadful Glare** — save-based monster action; `save_dc` on actions not resolved
- [ ] **Mummy Lord — legendary actions** — Dread Command, Glare, Necrotic Strike (see P2 Legendary actions)
- [ ] **Mummy Lord — Whirlwind of Sand** — reaction teleport + blind; not implemented
- [ ] **Mummy Lord — Undead Restoration / Legendary Resistance** — traits descriptive only
- [ ] **Mummy Lord — spell stand-ins** — `Harm` / `Circle of Death` used in place of at-will Dispel Magic / Insect Plague
- [ ] **Damage resistances/immunities/vulnerabilities** — Mummy Lord fire vulnerability and necrotic/poison immunity not applied (see P3)

---

## Spell system backlog — 2024 PHB exclusions (reference)

Spells from the 2024 Player's Handbook **not yet seeded** in `SPELL_CATALOGUE`. PR #27 landed the architecture; these remain future catalogue additions.

### Reaction-based spells (partial reaction system — see P2 Reactions)
- [ ] **Absorb Elements** (L1 — abjuration, wizard/druid/ranger): halves incoming elemental damage and stores it for next melee attack
- [ ] **Counterspell** (L3 — abjuration, wizard/sorcerer/warlock): reaction to negate a spell being cast
- [ ] **Fire Shield** (L4 — evocation, wizard): triggered cold/fire damage when struck in melee
- [ ] **Soul Cage** (L6 — necromancy, wizard/warlock): reaction triggered on creature death
- [ ] **Hellish Rebuke** — seeded on Fiend Cultist; not wired to reaction dispatch

### Weapon-attack modifier spells (need `_apply_attack` rider layer)
These buff a weapon attack in flight rather than acting as standalone spells.
- [ ] **Booming Blade** (C — evocation, wizard/sorcerer/warlock): bonus thunder damage if target moves
- [ ] **Green-Flame Blade** (C — evocation, wizard/sorcerer/warlock): splash to adjacent target
- [ ] **True Strike** (C — divination, wizard/sorcerer/bard): weapon attack using spellcasting mod
- [ ] **Divine Favor** (L1 — evocation, paladin): concentration, +1d4 radiant on weapon attacks
- [ ] **Hex** (L1 — enchantment, warlock): concentration bonus action, +1d6 necrotic + disadvantage on chosen ability
- [ ] **Hunter's Mark** (L1 — divination, ranger): concentration bonus action, +1d6 to weapon attacks, track quarry
- [ ] **Searing Smite** (L1 — evocation, paladin): concentration, fire rider on weapon hit
- [ ] **Thunderous Smite** (L1 — evocation, paladin): concentration, thunder rider + 10ft push
- [ ] **Wrathful Smite** (L1 — evocation, paladin): concentration, psychic rider + frightened condition
- [ ] **Magic Weapon** (L2 — transmutation, wizard/paladin): weapon counts as magical, +1 to hit/damage
- [ ] **Elemental Weapon** (L3 — transmutation, wizard/paladin/druid): elemental rider + resistance bypass

### Summon / Transform mechanics (out of scope — no multi-creature summon or stat-block swap)
- [ ] **Find Familiar** (L1 — conjuration, wizard): summon a familiar creature
- [ ] **Find Steed** (L2 — conjuration, paladin): summon a mount
- [ ] **Animate Dead** (L3 — necromancy, wizard/cleric/warlock): create skeleton/zombie servants
- [ ] **Conjure Animals** (L3 — conjuration, druid/ranger): summon beast swarms
- [ ] **Conjure Minor Elementals** (L4 — conjuration, wizard/druid): summon small elementals
- [ ] **Giant Insect** (L4 — transmutation, druid): transform insects into combat creatures
- [ ] **Animate Objects** (L5 — transmutation, wizard/sorcerer/bard): animate up to 10 objects
- [ ] **Conjure Elemental** (L5 — conjuration, wizard/druid): summon an elemental
- [ ] **Steel Wind Strike** (L5 — conjuration, wizard/ranger): teleport and melee-attack 5 targets
- [ ] **Conjure Fey** (L6 — conjuration, druid/warlock): summon a fey creature
- [ ] **Create Undead** (L6 — necromancy, wizard/cleric/warlock): create powerful undead minions
- [ ] **Planar Ally** (L6 — conjuration, cleric): summon a celestial/fiend/elemental

### Complex action-economy / engine-overhaul required
- [ ] **Mirror Image** (L2 — illusion, wizard/sorcerer/warlock): three illusions, per-hit probability redirect
- [ ] **Enlarge/Reduce** (L2 — transmutation, wizard/sorcerer/druid): resize creature, scale attack dice
- [ ] **Haste** (L3 — transmutation, wizard/sorcerer/druid): double speed + extra action per turn; concentration
- [ ] **Blink** (L3 — transmutation, wizard/sorcerer): 50% chance per turn to shift to Ethereal Plane
- [ ] **Polymorph** (L4 — transmutation, wizard/sorcerer/bard/druid): full stat-block replacement; concentration
- [ ] **Far Step** (L5 — conjuration, wizard/sorcerer/warlock): teleport + re-use as bonus action each turn
- [ ] **Contingency** (L6 — evocation, wizard): pre-set a spell that fires when a condition triggers
- [ ] **Globe of Invulnerability** (L6 — abjuration, wizard/sorcerer): immunity to ≤5th-level spells; requires spell-intercept system
- [ ] **Tenser's Transformation** (L6 — transmutation, wizard): full combat stat overhaul; concentration
- [ ] **Tasha's Otherworldly Guise** (L6 — transmutation, warlock): resistance/immunity + multi-stat transform

### Partially implemented — seeded but incomplete special rules
- [ ] **Dominate Person** (L5): WIS save, `charmed` — **controlled-ally AI not implemented**; target does not fight for caster
- [ ] **Shield** (L1): reaction +5 AC in combat loop works; passive `ac_bonus` in `active_effects` path still unused
- [ ] **Eldritch Blast / Scorching Ray**: `multi_ray` in seed data; engine fires **one** attack ray only
- [ ] **Wall of Ice** (L6): cast damage + concentration zone; **`wall_barrier` does not block movement**
- [ ] **Mass Suggestion** — not in catalogue; Dominate Person used as Hierophant stand-in

### Utility spells (no combat simulation effect)
Too numerous to list individually; full list is in `.cursor/plans/spell_architecture_overhaul_3d658104.plan.md`. Representative examples by level:
- **Cantrip:** Guidance, Light, Mending, Message, Minor Illusion, Prestidigitation, Spare the Dying, Thaumaturgy
- **L1:** Alarm, Animal Friendship, Charm Person, Command, Comprehend Languages, Detect Magic, Disguise Self, Expeditious Retreat, Find Familiar, Goodberry, Identify, Jump, Longstrider, Speak with Animals, Tenser's Floating Disk, Unseen Servant
- **L2:** Aid, Animal Messenger, Arcane Lock, Augury, Darkvision, Detect Thoughts, Enhance Ability, Enthrall, Find Traps, Gentle Repose, Invisibility, Knock, Lesser Restoration, Locate Object, Magic Mouth, Pass Without Trace, Prayer of Healing, Protection from Poison, Rope Trick, See Invisibility, Silence, Spider Climb, Suggestion
- **L3:** Beacon of Hope, Catnap, Clairvoyance, Create Food and Water, Daylight, Dispel Magic, Fly, Gaseous Form, Glyph of Warding, Leomund's Tiny Hut, Meld into Stone, Nondetection, Phantom Steed, Plant Growth, Remove Curse, Revivify, Sending, Speak with Dead, Tongues, Water Breathing, Water Walk
- **L4:** Arcane Eye, Aura of Life, Aura of Purity, Charm Monster, Compulsion, Control Water, Death Ward, Dimension Door, Divination, Fabricate, Freedom of Movement, Guardian of Faith, Hallucinatory Terrain, Locate Creature, Stone Shape, Stoneskin, Zone of Truth
- **L5:** Antilife Shell, Commune, Contact Other Plane, Control Winds, Creation, Dispel Evil and Good, Dream, Geas, Greater Restoration, Hallow, Legend Lore, Mislead, Modify Memory, Passwall, Planar Binding, Raise Dead, Reincarnate, Scrying, Seeming, Skill Empowerment, Swift Quiver, Telekinesis, Teleportation Circle, Transmute Rock, Tree Stride, Wall of Stone, Wall of Force, Wrath of Nature
- **L6:** Arcane Gate, Find the Path, Forbiddance, Guards and Wards, Heroes' Feast, Instant Summons, Magic Jar, Move Earth, Programmed Illusion, Scatter, Transport via Plants, True Seeing, Wind Walk, Word of Recall

---

## P4 — Pathfinding & movement

Partially addressed in PR #7/#9 (reverse Dijkstra, candidate-pool `_choose_move`). User-reported issues may remain.

- [ ] **Clogged hallways / multi-round approach** — reproduce on Castle Gate; creatures may still fail to route around walls/allies over multiple turns
- [ ] **Tier-2 guide path** — backward walk along A* guide may pick poor steps when all adj-to-target cells blocked
- [ ] **Ally squeeze-past / wait logic** — allies hard-block in `reachable_cells`; no squeeze or wait
- [ ] **Difficult terrain edge cases** — Castle Gate top/bottom rows; subtle routing effects
- [ ] **Strict diagonals** — `strict_diagonals` exists in grid but not wired from map model

Target switching expansion is **done** via threat scoring (PR #11).

---

## P5 — Frontend / UX

- [x] **Damage roll breakdown in logs** — `format_damage_breakdown`; spell/attack descriptions include `(8d6=28)` style text
- [x] **Spell save floating labels** — per-target `saving_throw` events; staggered above tokens (initiative-style)
- [x] **Persistent AoE map overlay** — `zone_created`/`zone_removed` replay in CombatView
- [x] **Spirit Guardians zone overlay flicker** — overlay disappears mid-turn after cast, returns next turn; should stay visible (see Frontend replay)
- [x] **Concentration break log order** — zone fade message precedes `concentration_break` in combat log (see Frontend replay)
- [x] **Queued floating combat labels** — stack above prior popups at same anchor; snap down when earlier expires (PR #28)
- [x] **Combat zoom** — percentage steps 50–200%; zoom redraws canvas without restarting turn animations (PR #28)
- [x] **Creature card docked beside map** — shrink-wrap map row; card adjacent to grid (not viewport edge)
- [x] **Class feature charge display** — creature card shows **remaining/max** (not consumed/max)
- [ ] **Weapon attack floating labels** — verify/polish full `NdS + mod = total` on floating labels (spells improved; weapons may lag)
- [ ] **Bonus-action / feature canvas animations** — move + attack/save + OA animated; Cunning Action Hide, Channel Divinity, Grapple, etc. mostly log-only
- [ ] **Run history UI** — `getRunsForEncounter` exists; `initialRunId` unused; no resume/replay from encounter list
- [ ] **PC spell editor** — add `healing` / `control` flags for Tactical AI spell matching
- [ ] **Shortbow preset bug** — `PCSheet.tsx` uses `properties: 'ranged'` string but engine checks `ranged: true` boolean
- [ ] **Encounter setup** — no overlap/blocked-cell validation; no drag-to-reposition placements
- [ ] **Map editor** — no move/resize existing objects; single-click doesn't place 1×1 object
- [ ] **Legacy difficulty display** — maps old 3/4 → "Tactical" in CombatView (cosmetic cleanup)

---

## P6 — Testing & CI

- [ ] `CombatRunner` integration test (full `execute()` path)
- [ ] FastAPI `TestClient` for CRUD + run creation
- [ ] Raise pytest coverage threshold (`--cov-fail-under=0` today)
- [ ] CI: `alembic upgrade head` path for legacy DBs (today only `stamp head` after seed)
- [ ] Frontend tests (Vitest) — optional
- [ ] E2E (Playwright) — optional

---

## P7 — Infrastructure & docs (post-prototype)

Per initial prompt: containerization planned but deferred during prototyping.

- [ ] **Dockerfile + docker-compose** with PostgreSQL (swap `DATABASE_URL`)
- [ ] Baseline **Alembic migration** matching current models; reduce reliance on `create_all` in production
- [ ] **Background task queue** for long runs
- [ ] **README** gaps: limitations/simplifications, `run_sim.py`, `seed.py --reset`, architecture overview, Vite `/api` proxy, Alembic vs `create_all` (partially covered by `todo.md` + Cursor rules now)
- [ ] **Deploy/CD** — no hosting target yet

---

## Completed (reference)

### Initial prompt goals

- Creatures (PC sheet + monster stat block) CRUD
- Maps (grid, objects, difficult terrain) CRUD + editor
- Encounters (place creatures on maps) CRUD + setup
- Seeded reproducible combat runs
- Browser GUI + turn-by-turn log with round scrubber

### Subsequent work (PRs #1–#27)

- Placement-based combat IDs; suffixed duplicate names ("Goblin A/B")
- A* pathfinding, LOS, difficult terrain, smooth paths
- Melee adjacency + ranged LOS enforcement
- Combat animations (move, pause, attack, initiative labels, crit/fumble, deferred death)
- HP/AC on canvas tokens and initiative tracker (`replayCreatureStats.ts`)
- `target_hp` logged on spell/bonus damage events (initiative HP replay accuracy)
- Four seeded maps: Open Field, Dungeon Corridors, Castle Gate, Chaotic Cavern
- Four tiered encounters: Tier I (L1 vs goblins), Tier II (L5 vs pirates), Tier III (L9 vs cultists), Tier IV (L13 vs mummy lord)
- Headless CLI (`run_sim.py`)
- Movement overhaul (candidate pool, persistent targets, flee cover)
- Threat-based targeting + Full5e merged into TacticalAI
- Two-AI model (Simple / Tactical); Manual + separate Full5e removed
- Alembic migration drops `ai_mode` / `pending_action`
- 51 unit tests + GitHub Actions CI (4 jobs) + Dependabot
- DB pinned to `backend/dnd_sim.db`
- **Project backlog doc** (`todo.md`) + **Cursor agent rules** (`.cursor/rules/dnd-sim.mdc`) — PR #25
- **Spell architecture overhaul (PR #27):** 75-spell catalogue + DB model, engine rewrite, AoE/LOS targeting, persistent zones (Wall of Fire), per-target save events, ActionPlanner, damage breakdown logs, map zone overlay
- **Action economy + combat AI/view (PR #28):** full action/bonus/reaction loop (Extra Attack, OA, Grapple/Shove/Hide, TWF, Shield, Uncanny Dodge, Sneak Attack, Channel Divinity, etc.); Tactical AI reach/OA/disengage fixes; point-origin AoE self-damage; OA mid-movement replay; reaction log ordering; CombatView zoom/HP/label queue. **1049 passed, 12 xfailed** at time of PR.
- **Resource actions UI + class feature AI (PR #30, branch `cursor/resource-actions-ui`):** feature-owned scaling + `feature_limits` snapshot; `engine/ai/class_features.py` wired to Simple/Tactical AI; Action Surge between attack batches; Sneak Attack setup (Hide before attack); spell `resource_delta` for slot replay; Spirit Guardians log order; creature card (prepared spells, remaining charges, initiative hover); combat replay timing (deferred death, turn-start HP, post-move position, label linger); initiative sidebar scroll; Class Roster Test +4 pirate captains. Vitest replay-helper tests in `replayCreatureStats.test.ts`.
- **Action class hierarchy refactor (branch `cursor/action-class-hierarchy`):** `backend/engine/actions/` package with `Action` ABC + `ActionContext`; `_execute_turn` is now a dispatch-free `for action in ai.decide_turn(): action.execute(ctx)` loop; all four AI files return `list[Action]`; `combat_helpers.py` extracted for shared utilities; 9 unused `_apply_*` wrappers removed from `combat.py`; `test_execute_turn.py` added with 42 new integration + round-trip tests. **1110 passed, 12 xfailed**.
- **Conditions registry step 1 (branch `cursor/conditions-attack-rolls`, Jun 2026):** `backend/engine/conditions.py` — `ConditionDef` registry + `attack_roll_contributions` / `melee_auto_crit` / `reveal_attacker_on_attack`; `roll_modifiers.py` delegates condition attack-roll logic; spell attack rolls and OAs use `resolve_attack_roll` (spell attacks now respect full attack-roll conditions; OA no longer plain d20); `test_conditions.py` (unit + integration). **1229 passed, 12 xfailed**.
- **Conditions registry step 2 (branch `cursor/conditions-step-2`, Jun 2026):** `combat_damage.py` centralized HP + death saves; `ConditionDef` turn/movement/save fields; combat loop skip-turn + `effective_speed`; `_roll_save` condition integration; charmed Dominate puppet; CombatView death-save replay UI (initiative/card pips, unconscious vs dead).

### UI polish (formerly in handoff backlog)

- HP bars on grid tokens and initiative tracker (smooth drain during attack anim; flip above token on bottom rows)
- Animated movement (600ms Catmull-Rom spline, move → pause → attack; OA segments interrupt path)
- Initiative roll floating labels
- Staggered spell save labels + persistent AoE zone overlay (PR #27)
- Queued floating labels + zoom controls (PR #28)
- Combat replay polish (PR #30): deferred death, turn-start HP sync, post-move token hold, 3s attack labels, initiative scroll, creature card hover + prepared spells

---

---

## Excluded class features (full 5e Action Economy — Jun 2026)

Many resource-pool features **landed in Jun 2026** (see Resource-pool actions above). Remaining exclusions:

| Class | Feature | Level | Excluded because |
|-------|---------|-------|-----------------|
| Fighter | Tactical Mind | 2 (2024) | Shares Second Wind charges — **not planned** |
| Barbarian | Danger Sense | 2 | Requires active perception / surprise system |
| Barbarian | Frenzy | 3 (Berserker) | Exhaustion subsystem dependency |
| Bard | Jack of All Trades | 2 | Requires skill-check proficiency tracking |
| Bard | Countercharm | 6 | Charm/frighten immunity duration system |
| Bard | Song of Rest | 2 | Short-rest mechanic |
| Cleric | Divine Intervention | 10 | RNG table + free-form effect; not simulatable |
| Druid | Wild Shape | 2 | Full stat-block swap — out of scope |
| Druid | Beast Spells | 18 | Depends on Wild Shape |
| Druid | Timeless Body | 18 | Passive age benefit — no combat relevance |
| Paladin | Aura of Protection | 6 | Party-wide saving throw modifier system needed |
| Paladin | Aura of Courage | 10 | Passive fear immunity — needs fear subsystem |
| Ranger | Favored Enemy | 1 | Utility / out-of-combat tracking |
| Ranger | Roving | 6 | Exploration speed bonus |
| Ranger | Evasion | 7 | Implemented for Rogues; Rangers also get this — add to ranger seed at L7 in future |
| Rogue | Reliable Talent | 11 | Skill-check minimum floor system |
| Rogue | Blindsense | 14 | Senses / blindsight system |
| Rogue | Elusive | 18 | Can never be targeted with advantage — complex edge cases |
| Sorcerer | Font of Magic | 2 | Sorcery Points pool |
| Sorcerer | Metamagic | 3 | Sorcery Points pool |
| Sorcerer | Sorcerous Restoration | 20 | Short-rest spell slot recovery |
| Warlock | Eldritch Invocations | 3 | Separate selection system |
| Warlock | Mystic Arcanum | 11 | Extra-slot system (non-standard slots) |
| Wizard | Arcane Recovery | 2 | Spell slot recovery on short rest |
| Wizard | Memorize Spell | 5 | Complex in-combat spell swap |
| Wizard | Spell Mastery | 18 | Cast specific spells at will (no slot) |
| Wizard | Signature Spell | 20 | Free cast twice per long rest |

---

## AI — deferred tactical trade-offs

The tactical AI currently **avoids** placements that would damage allies or the caster (when a safer placement exists). It does **not** yet deliberately take suboptimal or self-harming actions when the long-term payoff is worth it. Future work:

| Scenario | Desired behavior |
|----------|------------------|
| Fireball on self | Accept self-damage when the blast kills a high-value target and net HP trade is favorable |
| Opportunity attack vs. Disengage | Move through reach without Disengage when preserving the action is more valuable |
| Concentration break | Tank a hit to maintain a fight-winning concentration effect |
| Resource spend | Burn last spell slot / reaction for a kill even at personal risk |

Until this exists, casters skip damage AoE placements that would hit themselves or allies when any legal alternative exists.

### Creature Strategies (future)

Per-creature strategy config to control *when* to use class features (e.g. conserve resources, buff-before-engage). Simple AI becomes "use ASAP"; Tactical uses strategy weights. Not implemented yet.

---

## Obsolete / won't do

- **Feats & Fighting Styles** — out of scope (Protection, Dueling, etc.); seed may list them descriptively only
- **Manual AI / human-in-the-loop** — removed; no `waiting_for_input` events
- **Separate Full5eAI mode** — merged into TacticalAI at difficulty 2
- **Mid-run AI mode switching** (`PATCH /runs`, dropdown in header)
- **4-tier difficulty scale** — collapsed to Simple (1) / Tactical (2)
- **Better manual action JSON UI** — moot without Manual AI
- **Wire Full5eAI in `_get_ai`** — file deleted

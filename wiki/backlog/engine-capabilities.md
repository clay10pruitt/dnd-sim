---
type: backlog
title: Engine capabilities
description: Systems required for full 2024 combat coverage; feasibility notes
tags: [backlog, rules-coverage, engine]
updated: 2026-07-14
sources: [todo.md]
---

# Engine capabilities

Spine of Phase 5. Catalog rows reference **IDs** in the first column. Feasibility notes live here (not duplicated on every spell/monster).

Status: `Missing` | `Partial` | `Done` | `Exception`

## Core effect & condition systems

| ID | Capability | Status | Blocks | Notes |
|----|------------|--------|--------|-------|
| `cap.damage_modifiers` | Resist / immune / vulnerable on all damage paths | Done | spells, traits, items | Applied via `apply_damage_modifiers` (Phase 1.1) |
| `cap.stored_debuffs` | Wire stored effect fields on rolls/heals/attacks | Partial | spells | Phase 1.4: speed_reduction, prevent_healing, penalty dice, bestow_curse, etc. |
| `cap.special_effects` | Spell `effects[].type` handlers (teleport, push, multi_ray, …) | Partial | spells | Phase 1.3 Done: `multi_ray`, `push`, `teleport`, `sleep_hp_pool`, `auto_hit` dart split; Phase 4.2 stubs remain |
| `cap.conditions_full` | Registry for every combat condition + exhaustion | Partial | spells, monsters | `heavily_obscured` registered (Fog Cloud zone); missing: banished, confused, cursed, deafened, petrified, exhaustion levels |
| `cap.repeat_saves` | End-of-turn / end-of-duration repeat saves | Missing | control spells | Hold Person, Web, etc. (Phase 2.1) |
| `cap.slow_action_cap` | Slow: one attack **or** spell per turn | Missing | Slow spell | Phase 2.2; action-economy gate in turn loop |
| `cap.dominate` | Dominated creature fights for caster team full duration | Partial | Dominate Person | Charmed + SimpleAI override exists; full puppet incomplete |

## Monster & trait systems

| ID | Capability | Status | Blocks | Notes |
|----|------------|--------|--------|-------|
| `cap.monster_save_actions` | Resolve `save_dc` + `save_ability` on monster actions | Done | monsters | `MonsterSaveAction` + `resolve_monster_save`; AI via `engine/ai/monster_actions.py` |
| `cap.traits` | Generic trait hooks (Pack Tactics, Magic Resistance, Legendary Resistance, weapon riders) | Missing | monsters, items | Prefer data-driven flags over per-monster code |
| `cap.monster_reactions` | Monster reaction actions (Redirect, Whirlwind, …) | Missing | monsters | Reuse reaction timing; not only PC reactions |
| `cap.legendary` | Post-turn legendary action budget + AI picks | Missing | high-CR MM | Schema seeded on Mummy Lord; **no engine loop** |
| `cap.lair` | Lair action phase (initiative 20 / round rules as designed) | Missing | lair monsters | No model field yet — add + loop |
| `cap.recharge` | Recharge N–6 abilities | Missing | many MM | Track last use; roll at turn start |
| `cap.flanking` | Optional flanking / Pack Tactics advantage | Missing | Tier I identity | Phase 3.1 |
| `cap.weapon_range` | Enforce weapon max range | Missing | ranged | Phase 3.6 |

## Spell & action-economy systems

| ID | Capability | Status | Blocks | Notes |
|----|------------|--------|--------|-------|
| `cap.reaction_spells` | General reaction/interrupt spell framework | Partial | Counterspell, Absorb Elements, Rebuke, Fire Shield | Shield is special-cased; generalize interrupt points in attack/cast pipeline — **feasible** |
| `cap.economy_transformers` | Extra actions, Mirror Image, Blink, Enlarge/Reduce, … | Missing | Haste, Blink, … | Haste needs extra limited action; Mirror Image needs attack absorption layer |
| `cap.summons` | Summoned allied creatures on grid | Missing | Spiritual Weapon, Guardian of Faith, Conjure *, Animate Dead, combat familiars, Summon *, illusion decoys | Spawn allied `CreatureState` (caster team, initiative, AI, cleanup on dismiss/0 HP). Spiritual Weapon is **Partial** until a board token exists — cast/BA path alone is not Done. Illusion decoys (Minor/Silent/Major Image) share summon-like tokens until revealed |
| `cap.transforms` | Polymorph / Wild Shape combat forms | Missing | Druid, Polymorph, True Polymorph | Swap stats/actions from **predefined option subset**; revert on drop; concentration where required |
| `cap.spell_options` | Cast-time choice from a predefined option list | Missing | Alter Self, Polymorph, illusions, Wish replicate | Data-driven options (forms, decoy kinds, replicate-spell); AI picks from list — not open-ended player text |
| `cap.dynamic_hostility` | Recognition / treat-as-enemy separate from static `team` | Missing | Disguise Self, Alter Self appearance | Phase **5.8** — unrecognized until **Study** or attacked; see [[catalog-actions]] |
| `cap.weapon_riders` | Hex, Hunter’s Mark, smites, cantrip blades, Divine Favor | Partial | spells | Hunter’s Mark partial; smites/Hex/blade cantrips Missing |
| `cap.zones_barriers` | Walls that block movement / LOS | Partial | Wall of Ice, Blade Barrier polish | `wall_barrier` stub; zones tick Done |
| `cap.combat_actions` | PHB 2024 Study / Utilize / Help; expand Search | Missing | Study, Utilize, Help, Search expand | Phase **4.7** · [[catalog-actions]]; Study feeds `cap.dynamic_hostility` (5.8); Ready OOS |

## Class / feat / item systems

| ID | Capability | Status | Blocks | Notes |
|----|------------|--------|--------|-------|
| `cap.weapon_mastery` | Eight masteries on hit/miss (Cleave, Nick, …) | Missing | martials | 2024 PHB core; hooks in `AttackAction` — **feasible** |
| `cap.fighting_styles` | Archery, Defense, Dueling, Protection, … | Partial | fighters/paladins/rangers | TWF damage mod incidental; Dueling seeded descriptively only |
| `cap.feats` | Combat origin/general/epic feats as data + hooks | Missing | PCs | Partial OK — skill proficiencies (Search/Study), ritual spell lists, movement tweaks; skip pure social/downtime; BA-prefer when feat grants both |
| `cap.metamagic` | Sorcery points + Metamagic options | Missing | Sorcerer | Resource pool + cast-time modifiers |
| `cap.subclass_kits` | Maneuvers, Channel Divinity variants, auras, invocations, … | Partial | subclasses | Many chassis features Done; most subclass kits Missing |
| `cap.magic_items` | +N, charges, riders, attunement flag | Missing | DMG items | Equipment JSON cosmetic today; need item effects pipeline |
| `cap.computed_ac` | AC from armor/shield/items (optional vs flat AC) | Missing | items, armor feats | Today AC is creature stat — may stay Exception with item bonuses applied as modifiers |

## AI & polish (supporting)

| ID | Capability | Status | Blocks | Notes |
|----|------------|--------|--------|-------|
| `cap.ai_tradeoffs` | Self/ally AoE EV, Disengage skip, tank for concentration | Missing | tactics | Phase 4.6 |
| `cap.ai_lookahead` | Tactical multi-ply branching action search (beam/depth limit) | Missing | tactics | Phase **4.8** — difficulty 2 only; differentiates from Simple single-step |
| `cap.ai_resources` | Creature Strategies / resource knobs | Missing | high-CR | Phase 5 content after 4.6 / 4.8 |
| `cap.ai_personality` | PC Personality biases Tactical AI (Defensive / Offensive / Reckless, …) | Missing | PC authoring, Tactical AI | Phase **5.11** — select on PC create/edit; prototype: difficulty 2 only |
| `cap.bardic_consume` | Bardic Inspiration die consumption on rolls | Missing | Bard | Phase 4.5 |
| `cap.events_contract` | Combat event logging / replay honesty | Partial | frontend | Phase 4.1 |
| `cap.pathfinding` | Clogged halls, squeeze/wait, diagonal policy | Partial | maps | Phase 4.3 |
| `cap.stalemate` | Draw detection vs silent 100-round cap | Missing | UX | Phase 4.4 |
| `cap.map_environment` | Map light / obscurement layers + combat/AI use | Missing | lighting spells, vision | **Post-prototype P6** (#131). Per-cell or region layers; enables Light / Dancing Lights / Darkness counterplay and Tactical AI |

## Feasibility summary (hard cases)

| Concern | Verdict |
|---------|---------|
| Counterspell / interrupt timing | Possible — need cast/attack interrupt hooks + reaction economy |
| Legendary + lair loops | Possible — extend `CombatRunner` round structure |
| Summons / Wild Shape / illusion decoys | Possible but large — combatants + form/option swap; plan AI ownership |
| Spell options + dynamic hostility | Possible — predefined lists + recognition state; not open-ended text |
| Wish (replicate path only) | Partial — replicate ≤8th OK; open-ended Wish stays Exception |
| Full MM 500+ seed | Content scale, not engine-impossible; prototype bar = patterns + exemplars |
| Computed AC from armor tables | Optional; flat AC + item modifiers may be enough (document Exception) |
| Pure social / exploration with no combat redesign | `OOS` — or reclassify when a bounded combat path exists |

## Related

- [[rules-coverage]]
- `todo.md` Phase 5
- [[concepts/spell-system]]
- [[entities/conditions-registry]]
- [[entities/features-registry]]

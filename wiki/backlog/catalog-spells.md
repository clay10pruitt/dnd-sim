---
type: backlog
title: Catalog — spells
description: Combat-relevant PHB 2024 spells vs engine status
tags: [backlog, rules-coverage, spells]
updated: 2026-07-14
sources: [todo.md]
---

# Catalog — spells

Combat-relevant names from PHB 2024. Pure social/exploration spells → `OOS`.  
~75 names also appear in `backend/seed.py` `SPELL_CATALOGUE` for smoke tests — **Status** below is the implementation signal, not seed membership. Verify remaining PHB combat names against the physical book when adding data (do not paste rule text).

**Status key:** [[rules-coverage]] · **Capabilities:** [[engine-capabilities]]

## Cantrips (0)

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Acid Splash | Done | — | In seed |
| Booming Blade | Missing | `cap.weapon_riders` | |
| Chill Touch | Partial | `cap.stored_debuffs` | Anti-heal stored; in seed |
| Eldritch Blast | Stub | `cap.special_effects` | `multi_ray`; in seed |
| Fire Bolt | Done | — | In seed |
| Green-Flame Blade | Missing | `cap.weapon_riders` | |
| Mind Sliver | Done | — | In seed |
| Poison Spray | Done | — | In seed |
| Produce Flame | Missing | — | |
| Ray of Frost | Partial | `cap.stored_debuffs` | Speed reduction stored; in seed |
| Sacred Flame | Done | — | In seed |
| Shillelagh | Missing | `cap.weapon_riders` | |
| Shocking Grasp | Partial | `cap.special_effects` | `prevent_reaction`; in seed |
| Sorcerous Burst | Missing | — | |
| Starry Wisp | Missing | — | |
| Sword Burst | Missing | — | |
| Thorn Whip | Missing | `cap.special_effects` | pull |
| Thunderclap | Done | — | In seed |
| Toll the Dead | Partial | `cap.special_effects` | `empowered_if_wounded`; in seed |
| True Strike | Missing | `cap.weapon_riders` | 2024 revision |
| Vicious Mockery | Done | — | In seed |
| Word of Radiance | Missing | — | |

## Level 1

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Absorb Elements | Missing | `cap.reaction_spells` | |
| Armor of Agathys | Missing | — | Temp HP + cold retaliate |
| Bane | Done | — | In seed |
| Bless | Done | — | In seed |
| Burning Hands | Done | — | In seed |
| Chromatic Orb | Done | — | In seed |
| Compelled Duel | Missing | — | |
| Cure Wounds | Done | — | In seed |
| Detect Magic | OOS | — | |
| Divine Favor | Missing | `cap.weapon_riders` | |
| Divine Smite | Missing | `cap.weapon_riders` | 2024 spell form |
| Dissonant Whispers | Missing | `cap.special_effects` | Forced move |
| Ensnaring Strike | Missing | `cap.weapon_riders` | |
| Entangle | Partial | `cap.conditions_full` | Restrained; movement polish; in seed |
| Expeditious Retreat | Missing | `cap.economy_transformers` | |
| Faerie Fire | Done | — | In seed |
| Find Familiar (combat pet) | Missing | `cap.summons` | Combat-only use |
| Fog Cloud | Stub | `cap.conditions_full` | `heavily_obscured`; in seed |
| Grease | Missing | — | Prone terrain |
| Guiding Bolt | Done | — | In seed |
| Hail of Thorns | Missing | `cap.weapon_riders` | |
| Healing Word | Done | — | In seed |
| Hellish Rebuke | Missing | `cap.reaction_spells` | Verified by: Fiend Cultist reaction intent (in seed) |
| Hex | Missing | `cap.weapon_riders` | |
| Hunter's Mark | Partial | `cap.weapon_riders` | Feature path Partial; spell polish |
| Ice Knife | Missing | — | |
| Inflict Wounds | Done | — | In seed |
| Jump | OOS | — | Unless movement-critical |
| Mage Armor | Missing | `cap.computed_ac` | Or Exception as flat AC |
| Magic Missile | Done | — | `auto_hit`; in seed |
| Ray of Sickness | Done | — | In seed |
| Searing Smite | Missing | `cap.weapon_riders` | |
| Shield | Partial | `cap.reaction_spells` | Reaction path works; passive `ac_bonus` unused; in seed |
| Shield of Faith | Missing | — | AC bonus |
| Sleep | Stub | `cap.special_effects` | `sleep_hp_pool`; in seed |
| Speak with Animals | OOS | — | |
| Thunderous Smite | Missing | `cap.weapon_riders` | |
| Thunderwave | Stub | `cap.special_effects` | `push`; in seed |
| Witch Bolt | Stub | `cap.special_effects` | `ongoing_damage`; in seed |
| Wrathful Smite | Missing | `cap.weapon_riders` | |

## Level 2

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Acid Arrow | Done | — | In seed |
| Aid | Missing | — | HP bump |
| Blindness/Deafness | Partial | `cap.conditions_full` | Blinded Done; Deafened Missing; in seed |
| Blur | Missing | `cap.economy_transformers` | Attack dis vs self |
| Branding Smite / Shining Smite | Missing | `cap.weapon_riders` | |
| Cloud of Daggers | Done | — | Zone; in seed |
| Darkness | Missing | `cap.conditions_full` | Heavily obscured zone |
| Dragon's Breath | Missing | — | |
| Enhance Ability | OOS | — | Mostly checks |
| Enlarge/Reduce | Missing | `cap.economy_transformers` | |
| Flaming Sphere | Done | — | In seed |
| Heat Metal | Missing | — | |
| Hold Person | Partial | `cap.repeat_saves` | In seed |
| Invisibility | Missing | — | |
| Lesser Restoration | Missing | `cap.conditions_full` | |
| Magic Weapon | Missing | `cap.weapon_riders`, `cap.magic_items` | |
| Mirror Image | Missing | `cap.economy_transformers` | |
| Misty Step | Stub | `cap.special_effects` | `teleport`; in seed |
| Moonbeam | Missing | — | |
| Pass without Trace | OOS | — | |
| Phantasmal Force | Missing | — | |
| Ray of Enfeeblement | Partial | `cap.stored_debuffs` | In seed |
| Scorching Ray | Stub | `cap.special_effects` | `multi_ray`; in seed |
| Shatter | Done | — | In seed |
| Spike Growth | Missing | — | Difficult + damage terrain |
| Spiritual Weapon | Partial | `cap.summons` | Cast/BA path may exist; no allied `CreatureState` on grid; in seed |
| Web | Partial | `cap.repeat_saves` | In seed |

## Level 3

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Animate Dead | Missing | `cap.summons` | |
| Aura of Vitality | Missing | — | |
| Bestow Curse | Stub | `cap.stored_debuffs`, `cap.conditions_full` | In seed |
| Blink | Missing | `cap.economy_transformers` | |
| Call Lightning | Missing | — | |
| Conjure Animals / Barrage (2024 form) | Missing | `cap.summons` | Verify 2024 name |
| Counterspell | Missing | `cap.reaction_spells` | |
| Crusader's Mantle | Missing | `cap.weapon_riders` | |
| Dispel Magic | Missing | — | End spells/zones |
| Elemental Weapon | Missing | `cap.weapon_riders` | |
| Fear | Partial | — | Frightened Done; in seed |
| Fireball | Done | — | In seed |
| Fire Shield | Missing | `cap.reaction_spells` | |
| Fly | Missing | — | Speed/terrain |
| Haste | Missing | `cap.economy_transformers` | Extra action |
| Hypnotic Pattern | Partial | — | Incapacitated path; in seed |
| Lightning Arrow | Missing | `cap.weapon_riders` | |
| Lightning Bolt | Done | — | In seed |
| Magic Circle | Missing | — | |
| Mass Healing Word | Missing | — | |
| Protection from Energy | Missing | `cap.damage_modifiers` | |
| Remove Curse | Missing | `cap.conditions_full` | |
| Revivify | Missing | — | Combat revive |
| Slow | Partial | `cap.slow_action_cap` | In seed |
| Spirit Guardians | Done | — | Zone; in seed |
| Stinking Cloud | Partial | — | In seed |
| Vampiric Touch | Done | — | In seed |

## Level 4

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Banishment | Stub | `cap.conditions_full` | `banished`; in seed |
| Black Tentacles | Done | — | In seed |
| Blight | Done | — | In seed |
| Confusion | Stub | `cap.conditions_full` | `confused`; in seed |
| Dimension Door | Missing | `cap.special_effects` | Teleport |
| Freedom of Movement | Missing | — | |
| Greater Invisibility | Partial | `cap.stored_debuffs` | Stored Invisible; in seed |
| Guardian of Faith | Missing | `cap.summons` | Allied guardian creature on grid |
| Ice Storm | Done | — | In seed |
| Polymorph | Missing | `cap.transforms` | |
| Stoneskin | Missing | `cap.damage_modifiers` | |
| Wall of Fire | Done | — | Zone; in seed |

## Level 5

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Cloudkill | Done | — | In seed |
| Cone of Cold | Done | — | In seed |
| Contagion | Missing | `cap.conditions_full` | |
| Destructive Wave | Missing | — | |
| Dominate Person | Partial | `cap.dominate` | In seed |
| Far Step | Missing | `cap.economy_transformers`, `cap.special_effects` | |
| Flame Strike | Done | — | In seed |
| Greater Restoration | Missing | `cap.conditions_full` | |
| Hold Monster | Partial | `cap.repeat_saves` | In seed |
| Insect Plague | Missing | — | |
| Mass Cure Wounds | Done | — | In seed |
| Steel Wind Strike | Missing | `cap.special_effects` | Multi-teleport attacks |
| Synaptic Static | Done | — | In seed |
| Wall of Force | Missing | `cap.zones_barriers` | |

## Level 6

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Blade Barrier | Partial | `cap.zones_barriers` | In seed |
| Chain Lightning | Stub | `cap.special_effects` | In seed |
| Circle of Death | Done | — | In seed |
| Conjure Elemental / Fey / Celestial / etc. | Missing | `cap.summons` | Verify 2024 conjure suite |
| Disintegrate | Stub | `cap.special_effects` | In seed |
| Eyebite | Partial | — | In seed |
| Flesh to Stone | Partial | `cap.conditions_full` | Petrified Missing; in seed |
| Freezing Sphere | Done | — | In seed |
| Harm | Stub | `cap.special_effects` | max-HP reduce; in seed |
| Heal | Done | — | In seed |
| Irresistible Dance | Stub | `cap.special_effects` | In seed |
| Summon Dragon | Missing | `cap.summons` | SRD 5.2 name |
| Sunbeam | Stub | `cap.special_effects` | refire; in seed |
| Wall of Ice | Stub | `cap.zones_barriers` | `wall_barrier`; in seed |

## Level 7+

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Finger of Death | Missing | — | |
| Forcecage | Missing | `cap.zones_barriers` | |
| Meteor Swarm | Missing | — | |
| Plane Shift | OOS | — | Unless banish-like combat use |
| Power Word Kill | Missing | — | |
| Power Word Stun | Missing | — | |
| Prismatic Spray | Missing | — | |
| Reverse Gravity | Missing | — | |
| Time Stop | Missing | `cap.economy_transformers` | Hard; may Exception |
| Wish | Exception | — | Too open-ended for AI sim |

## Verification note

PHB has more combat spells than listed here. When working Phase **5.13**, walk the PHB spell chapter (combat-only), add missing **names** here, and keep descriptions out of the repo.

## Related

- [[rules-coverage]]
- [[concepts/spell-system]]
- [[entities/spell-targeting]]

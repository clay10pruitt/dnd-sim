---
type: backlog
title: Catalog — spells
description: PHB 2024 spell names vs engine status (combat + OOS/Impossible)
tags: [backlog, rules-coverage, spells]
updated: 2026-07-14
sources: [todo.md]
---

# Catalog — spells

PHB 2024 spell **names** (combat + utility/social). Do **not** omit a PHB spell because it is social or hard — use `OOS` / `Exception` and **Feasibility** (`Impossible` when the AI combat sim cannot model it).  
~75 names also appear in `backend/seed.py` `SPELL_CATALOGUE` for smoke tests — **Status** is the implementation signal, not seed membership. Verify remaining names against the physical book (do not paste rule text).

**Status key:** [[rules-coverage]] · **Capabilities:** [[engine-capabilities]] · **Feasibility:** Easy / Moderate / Hard / Impossible (see hub)

## Cantrips (0)

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Acid Splash | Done | — | — | In seed |
| Booming Blade | Missing | `cap.weapon_riders` | Easy |  |
| Chill Touch | Partial | `cap.stored_debuffs` | Easy | Anti-heal stored; in seed |
| Eldritch Blast | Stub | `cap.special_effects` | Easy | `multi_ray`; in seed |
| Fire Bolt | Done | — | — | In seed |
| Green-Flame Blade | Missing | `cap.weapon_riders` | Easy |  |
| Mind Sliver | Done | — | — | In seed |
| Poison Spray | Done | — | — | In seed |
| Produce Flame | Missing | — | Moderate |  |
| Ray of Frost | Partial | `cap.stored_debuffs` | Easy | Speed reduction stored; in seed |
| Sacred Flame | Done | — | — | In seed |
| Shillelagh | Missing | `cap.weapon_riders` | Easy |  |
| Shocking Grasp | Partial | `cap.special_effects` | Easy | `prevent_reaction`; in seed |
| Sorcerous Burst | Missing | — | Moderate |  |
| Starry Wisp | Missing | — | Moderate |  |
| Sword Burst | Missing | — | Moderate |  |
| Thorn Whip | Missing | `cap.special_effects` | Easy | pull |
| Thunderclap | Done | — | — | In seed |
| Toll the Dead | Partial | `cap.special_effects` | Easy | `empowered_if_wounded`; in seed |
| True Strike | Missing | `cap.weapon_riders` | Easy | 2024 revision |
| Vicious Mockery | Done | — | — | In seed |
| Word of Radiance | Missing | — | Moderate |  |
| Dancing Lights | OOS | `cap.map_environment` | Hard | Post-proto map layers; AI counterplay |
| Druidcraft | OOS | — | Impossible | Non-combat |
| Friends | OOS | — | Impossible | Social |
| Guidance | OOS | — | Impossible | Ability checks |
| Light | OOS | `cap.map_environment` | Hard | Post-proto map layers; AI counterplay |
| Mage Hand | OOS | — | Impossible | Object interaction |
| Mending | OOS | — | Impossible | Non-combat |
| Message | OOS | — | Impossible | Social / exploration |
| Minor Illusion | Missing | `cap.summons`, `cap.spell_options` | Moderate | Illusion decoy token; distract until revealed (small/static options) |
| Prestidigitation | OOS | — | Impossible | Open-ended utility |
| Resistance | OOS | — | Impossible | Ability checks (non-save combat use rare) |
| Spare the Dying | Missing | — | Easy | Stabilize; combat-adjacent |
| Thaumaturgy | OOS | — | Impossible | Flavor / social |

## Level 1

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Absorb Elements | Missing | `cap.reaction_spells` | Easy |  |
| Alarm | OOS | — | Impossible | Exploration |
| Animal Friendship | OOS | — | Impossible | Social |
| Armor of Agathys | Missing | — | Moderate | Temp HP + cold retaliate |
| Bane | Done | — | — | In seed |
| Bless | Done | — | — | In seed |
| Burning Hands | Done | — | — | In seed |
| Charm Person | Missing | `cap.conditions_full` | Easy | Apply Charmed on failed save; charmer attack block exists — not Dominate puppet |
| Chromatic Orb | Done | — | — | In seed |
| Color Spray | Missing | — | Moderate | Blinded / incapacitated burst |
| Command | Missing | — | Moderate | Forced one-word action |
| Compelled Duel | Missing | — | Moderate |  |
| Comprehend Languages | OOS | — | Impossible | Exploration |
| Cure Wounds | Done | — | — | In seed |
| Detect Magic | OOS | — | Impossible | Exploration |
| Disguise Self | Missing | `cap.dynamic_hostility` | Hard | Unrecognized until Study or they attack you; dynamic hostility |
| Divine Favor | Missing | `cap.weapon_riders` | Easy |  |
| Divine Smite | Missing | `cap.weapon_riders` | Easy | 2024 spell form |
| Dissonant Whispers | Missing | `cap.special_effects` | Easy | Forced move |
| Ensnaring Strike | Missing | `cap.weapon_riders` | Easy |  |
| Entangle | Partial | `cap.conditions_full` | Easy | Restrained; movement polish; in seed |
| Expeditious Retreat | Missing | `cap.economy_transformers` | Moderate |  |
| Faerie Fire | Done | — | — | In seed |
| False Life | Missing | — | Easy | Temp HP |
| Feather Fall | Missing | — | Easy | Fall damage; rare in flat maps |
| Find Familiar (combat pet) | Missing | `cap.summons` | Moderate | Combat-only use |
| Fog Cloud | Stub | `cap.conditions_full` | Easy | `heavily_obscured`; in seed; map-wide light layers → post-proto `cap.map_environment` (P6) |
| Grease | Missing | — | Moderate | Prone terrain |
| Guiding Bolt | Done | — | — | In seed |
| Hail of Thorns | Missing | `cap.weapon_riders` | Easy |  |
| Healing Word | Done | — | — | In seed |
| Hellish Rebuke | Missing | `cap.reaction_spells` | Easy | Verified by: Fiend Cultist reaction intent (in seed) |
| Heroism | Missing | — | Easy | Temp HP + frightened immunity |
| Hex | Missing | `cap.weapon_riders` | Easy |  |
| Hunter's Mark | Partial | `cap.weapon_riders` | Easy | Feature path Partial; spell polish |
| Ice Knife | Missing | — | Moderate |  |
| Identify | OOS | — | Impossible | Exploration |
| Inflict Wounds | Done | — | — | In seed |
| Jump | OOS | — | Easy | Movement polish if maps need it |
| Longstrider | Missing | — | Easy | Speed buff |
| Mage Armor | Missing | `cap.computed_ac` | Easy | Or Exception as flat AC |
| Magic Missile | Done | — | — | `auto_hit`; in seed |
| Protection from Evil and Good | Missing | — | Moderate | Typed protection |
| Ray of Sickness | Done | — | — | In seed |
| Sanctuary | Missing | — | Moderate | Attack redirection / save |
| Searing Smite | Missing | `cap.weapon_riders` | Easy |  |
| Shield | Partial | `cap.reaction_spells` | Easy | Reaction path works; passive `ac_bonus` unused; in seed |
| Shield of Faith | Missing | — | Moderate | AC bonus |
| Silent Image | Missing | `cap.summons`, `cap.spell_options` | Moderate | Illusion decoy; larger/mobile-ish options than Minor |
| Sleep | Stub | `cap.special_effects` | Easy | `sleep_hp_pool`; in seed |
| Speak with Animals | OOS | — | Impossible | Social |
| Thunderous Smite | Missing | `cap.weapon_riders` | Easy |  |
| Thunderwave | Stub | `cap.special_effects` | Easy | `push`; in seed |
| Unseen Servant | OOS | — | Impossible | Exploration utility |
| Witch Bolt | Stub | `cap.special_effects` | Easy | `ongoing_damage`; in seed |
| Wrathful Smite | Missing | `cap.weapon_riders` | Easy |  |

## Level 2

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Acid Arrow | Done | — | — | In seed |
| Aid | Missing | — | Moderate | HP bump |
| Alter Self | Missing | `cap.spell_options`, `cap.dynamic_hostility` | Moderate | Fixed options: swim speed, natural weapons, appearance≈disguise |
| Animal Messenger | OOS | — | Impossible | Exploration |
| Arcane Lock | OOS | — | Impossible | Exploration |
| Augury | OOS | — | Impossible | Divination |
| Blindness/Deafness | Partial | `cap.conditions_full` | Easy | Blinded Done; Deafened Missing; in seed |
| Blur | Missing | `cap.economy_transformers` | Moderate | Attack dis vs self |
| Branding Smite / Shining Smite | Missing | `cap.weapon_riders` | Easy |  |
| Calm Emotions | Missing | — | Moderate | End charm/frighten; social edge |
| Cloud of Daggers | Done | — | — | Zone; in seed |
| Darkness | Missing | `cap.conditions_full` | Easy | Heavily obscured zone; full map light *layers* → post-proto `cap.map_environment` (P6) |
| Darkvision | OOS | — | Easy | Vision; rare on lit maps |
| Detect Thoughts | OOS | — | Impossible | Social / exploration |
| Dragon's Breath | Missing | — | Moderate |  |
| Enhance Ability | OOS | — | Impossible | Ability checks |
| Enlarge/Reduce | Missing | `cap.economy_transformers` | Moderate |  |
| Flaming Sphere | Done | — | — | In seed |
| Gust of Wind | Missing | — | Moderate | Forced move / push |
| Heat Metal | Missing | — | Moderate |  |
| Hold Person | Partial | `cap.repeat_saves` | Easy | In seed |
| Invisibility | Missing | — | Moderate |  |
| Knock | OOS | — | Impossible | Exploration |
| Lesser Restoration | Missing | `cap.conditions_full` | Easy |  |
| Levitate | Missing | — | Moderate | Vertical / restrained-ish |
| Locate Object | OOS | — | Impossible | Exploration |
| Magic Mouth | OOS | — | Impossible | Exploration |
| Magic Weapon | Missing | `cap.weapon_riders`, `cap.magic_items` | Moderate |  |
| Mirror Image | Missing | `cap.economy_transformers` | Moderate |  |
| Misty Step | Stub | `cap.special_effects` | Easy | `teleport`; in seed |
| Moonbeam | Missing | — | Moderate |  |
| Pass without Trace | OOS | — | Impossible | Stealth exploration |
| Phantasmal Force | Missing | `cap.special_effects` | Moderate | Bounded Exception: ongoing damage + Study action to end (not full PHB subjectivity) |
| Ray of Enfeeblement | Partial | `cap.stored_debuffs` | Easy | In seed |
| Scorching Ray | Stub | `cap.special_effects` | Easy | `multi_ray`; in seed |
| See Invisibility | Missing | — | Easy | Counters Invisible |
| Shatter | Done | — | — | In seed |
| Silence | Missing | — | Moderate | No verbal spells in zone |
| Spike Growth | Missing | — | Moderate | Difficult + damage terrain |
| Spiritual Weapon | Partial | `cap.summons` | Moderate | Cast/BA path may exist; no allied `CreatureState` on grid; in seed |
| Suggestion | OOS | — | Impossible | Open-ended social command |
| Warding Bond | Missing | — | Moderate | Shared damage |
| Web | Partial | `cap.repeat_saves` | Easy | In seed |
| Zone of Truth | OOS | — | Impossible | Social |

## Level 3

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Animate Dead | Missing | `cap.summons` | Moderate |  |
| Aura of Vitality | Missing | — | Moderate |  |
| Bestow Curse | Stub | `cap.stored_debuffs`, `cap.conditions_full` | Moderate | In seed |
| Blink | Missing | `cap.economy_transformers` | Moderate |  |
| Call Lightning | Missing | — | Moderate |  |
| Conjure Animals / Barrage (2024 form) | Missing | `cap.summons` | Moderate | Verify 2024 name |
| Counterspell | Missing | `cap.reaction_spells` | Easy |  |
| Crusader's Mantle | Missing | `cap.weapon_riders` | Easy |  |
| Dispel Magic | Missing | — | Moderate | End spells/zones |
| Elemental Weapon | Missing | `cap.weapon_riders` | Easy |  |
| Fear | Partial | — | Easy | Frightened Done; in seed |
| Fireball | Done | — | — | In seed |
| Fire Shield | Missing | `cap.reaction_spells` | Easy |  |
| Fly | Missing | — | Moderate | Speed/terrain |
| Haste | Missing | `cap.economy_transformers` | Moderate | Extra action |
| Hypnotic Pattern | Partial | — | Easy | Incapacitated path; in seed |
| Lightning Arrow | Missing | `cap.weapon_riders` | Easy |  |
| Lightning Bolt | Done | — | — | In seed |
| Magic Circle | Missing | — | Moderate |  |
| Major Image | Missing | `cap.summons`, `cap.spell_options` | Moderate | Illusion decoy; longer-lived / more reveal actions than Silent |
| Mass Healing Word | Missing | — | Moderate |  |
| Protection from Energy | Missing | `cap.damage_modifiers` | Easy |  |
| Remove Curse | Missing | `cap.conditions_full` | Easy |  |
| Revivify | Missing | — | Moderate | Combat revive |
| Slow | Partial | `cap.slow_action_cap` | Easy | In seed |
| Spirit Guardians | Done | — | — | Zone; in seed |
| Stinking Cloud | Partial | — | Easy | In seed |
| Vampiric Touch | Done | — | — | In seed |

## Level 4

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Banishment | Stub | `cap.conditions_full` | Easy | `banished`; in seed |
| Black Tentacles | Done | — | — | In seed |
| Blight | Done | — | — | In seed |
| Confusion | Stub | `cap.conditions_full` | Easy | `confused`; in seed |
| Dimension Door | Missing | `cap.special_effects` | Easy | Teleport |
| Freedom of Movement | Missing | — | Moderate |  |
| Greater Invisibility | Partial | `cap.stored_debuffs` | Easy | Stored Invisible; in seed |
| Guardian of Faith | Missing | `cap.summons` | Moderate | Allied guardian creature on grid |
| Ice Storm | Done | — | — | In seed |
| Polymorph | Missing | `cap.transforms`, `cap.spell_options` | Moderate | Predefined form subset via spell options |
| Stoneskin | Missing | `cap.damage_modifiers` | Easy |  |
| Wall of Fire | Done | — | — | Zone; in seed |

## Level 5

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Cloudkill | Done | — | — | In seed |
| Cone of Cold | Done | — | — | In seed |
| Contagion | Missing | `cap.conditions_full` | Easy |  |
| Destructive Wave | Missing | — | Moderate |  |
| Dominate Person | Partial | `cap.dominate` | Easy | In seed |
| Far Step | Missing | `cap.economy_transformers`, `cap.special_effects` | Moderate |  |
| Flame Strike | Done | — | — | In seed |
| Greater Restoration | Missing | `cap.conditions_full` | Easy |  |
| Hold Monster | Partial | `cap.repeat_saves` | Easy | In seed |
| Insect Plague | Missing | — | Moderate |  |
| Mass Cure Wounds | Done | — | — | In seed |
| Steel Wind Strike | Missing | `cap.special_effects` | Easy | Multi-teleport attacks |
| Synaptic Static | Done | — | — | In seed |
| Wall of Force | Missing | `cap.zones_barriers` | Easy |  |

## Level 6

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Blade Barrier | Partial | `cap.zones_barriers` | Easy | In seed |
| Chain Lightning | Stub | `cap.special_effects` | Easy | In seed |
| Circle of Death | Done | — | — | In seed |
| Conjure Elemental / Fey / Celestial / etc. | Missing | `cap.summons` | Moderate | Verify 2024 conjure suite |
| Disintegrate | Stub | `cap.special_effects` | Easy | In seed |
| Eyebite | Partial | — | Easy | In seed |
| Flesh to Stone | Partial | `cap.conditions_full` | Easy | Petrified Missing; in seed |
| Freezing Sphere | Done | — | — | In seed |
| Harm | Stub | `cap.special_effects` | Easy | max-HP reduce; in seed |
| Heal | Done | — | — | In seed |
| Irresistible Dance | Stub | `cap.special_effects` | Easy | In seed |
| Summon Dragon | Missing | `cap.summons` | Moderate | SRD 5.2 name |
| Sunbeam | Stub | `cap.special_effects` | Easy | refire; in seed |
| Wall of Ice | Stub | `cap.zones_barriers` | Easy | `wall_barrier`; in seed |

## Level 7+

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Finger of Death | Missing | — | Moderate |  |
| Forcecage | Missing | `cap.zones_barriers` | Easy |  |
| Meteor Swarm | Missing | — | Moderate |  |
| Mirage Arcane | OOS | — | Impossible | Terrain illusion |
| Plane Shift | OOS | — | Impossible | Unless banish-like combat use |
| Power Word Kill | Missing | — | Moderate |  |
| Power Word Stun | Missing | — | Moderate |  |
| Prismatic Spray | Missing | — | Moderate |  |
| Programmed Illusion | OOS | — | Impossible | Player-defined illusion |
| Reverse Gravity | Missing | — | Moderate |  |
| Simulacrum | Exception | `cap.summons` | Impossible | Open-ended duplicate; too large for AI sim |
| Time Stop | Missing | `cap.economy_transformers` | Hard | Extra turns approximation possible; may Exception |
| True Polymorph | Missing | `cap.transforms`, `cap.spell_options` | Hard | Predefined form subset; combat-duration Exception vs permanent open-ended |
| Wish | Exception | `cap.spell_options` | Hard | Replicate ≤8th-level spell path implementable; open-ended Wish stays Exception |

## Verification note

Catalog goal: **every PHB 2024 spell name** eventually appears here (combat or not). When working Phase **5.13**, walk the physical PHB spell chapter, add missing **names**, set `OOS` / `Exception` / `Impossible` as needed, and keep descriptions out of the repo. Do not skip a name because it is social or hard.

## Related

- [[rules-coverage]]
- [[concepts/spell-system]]
- [[entities/spell-targeting]]

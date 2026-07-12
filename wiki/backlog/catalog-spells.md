---
type: backlog
title: Catalog — spells
description: Combat-relevant PHB 2024 spells vs seed/engine status
tags: [backlog, rules-coverage, spells]
updated: 2026-07-12
sources: [todo.md]
---

# Catalog — spells

Combat-relevant names from PHB 2024. Pure social/exploration spells → `OOS`.  
~75 seeded in `backend/seed.py` `SPELL_CATALOGUE`. Verify remaining PHB combat names against the physical book when seeding (do not paste rule text).

**Status key:** [[rules-coverage]] · **Capabilities:** [[engine-capabilities]]

## Seeded cantrips (0)

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Acid Splash | Done | — | |
| Chill Touch | Partial | `cap.stored_debuffs` | Anti-heal stored |
| Eldritch Blast | Stub | `cap.special_effects` | `multi_ray` |
| Fire Bolt | Done | — | |
| Mind Sliver | Done | — | |
| Poison Spray | Done | — | |
| Ray of Frost | Partial | `cap.stored_debuffs` | Speed reduction stored |
| Sacred Flame | Done | — | |
| Shocking Grasp | Partial | `cap.special_effects` | `prevent_reaction` |
| Thunderclap | Done | — | |
| Toll the Dead | Partial | `cap.special_effects` | `empowered_if_wounded` |
| Vicious Mockery | Done | — | |

## Seeded level 1

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Bane | Done | — | |
| Bless | Done | — | |
| Burning Hands | Done | — | |
| Chromatic Orb | Done | — | |
| Cure Wounds | Done | — | |
| Entangle | Partial | `cap.conditions_full` | Restrained; movement polish |
| Faerie Fire | Done | — | |
| Fog Cloud | Stub | `cap.conditions_full` | `heavily_obscured` |
| Guiding Bolt | Done | — | |
| Healing Word | Done | — | |
| Inflict Wounds | Done | — | |
| Magic Missile | Done | — | `auto_hit` |
| Ray of Sickness | Done | — | |
| Shield | Partial | `cap.reaction_spells` | Reaction path works; passive `ac_bonus` unused |
| Sleep | Stub | `cap.special_effects` | `sleep_hp_pool` |
| Thunderwave | Stub | `cap.special_effects` | `push` |
| Witch Bolt | Stub | `cap.special_effects` | `ongoing_damage` |

## Seeded level 2

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Acid Arrow | Done | — | |
| Blindness/Deafness | Partial | `cap.conditions_full` | Blinded Done; Deafened Missing |
| Cloud of Daggers | Done | — | Zone |
| Flaming Sphere | Done | — | |
| Hold Person | Partial | `cap.repeat_saves` | |
| Misty Step | Stub | `cap.special_effects` | `teleport` |
| Ray of Enfeeblement | Partial | `cap.stored_debuffs` | |
| Scorching Ray | Stub | `cap.special_effects` | `multi_ray` |
| Shatter | Done | — | |
| Spiritual Weapon | Done | — | |
| Web | Partial | `cap.repeat_saves` | |

## Seeded level 3

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Bestow Curse | Stub | `cap.stored_debuffs`, `cap.conditions_full` | |
| Fear | Partial | — | Frightened Done |
| Fireball | Done | — | |
| Hypnotic Pattern | Partial | — | Incapacitated path |
| Lightning Bolt | Done | — | |
| Slow | Partial | `cap.slow_action_cap` | |
| Spirit Guardians | Done | — | Zone |
| Stinking Cloud | Partial | — | |
| Vampiric Touch | Done | — | |

## Seeded level 4

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Banishment | Stub | `cap.conditions_full` | `banished` |
| Black Tentacles | Done | — | |
| Blight | Done | — | |
| Confusion | Stub | `cap.conditions_full` | `confused` |
| Greater Invisibility | Partial | `cap.stored_debuffs` | Stored Invisible |
| Ice Storm | Done | — | |
| Wall of Fire | Done | — | Zone |

## Seeded level 5

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Cloudkill | Done | — | |
| Cone of Cold | Done | — | |
| Dominate Person | Partial | `cap.dominate` | |
| Flame Strike | Done | — | |
| Hold Monster | Partial | `cap.repeat_saves` | |
| Mass Cure Wounds | Done | — | |
| Synaptic Static | Done | — | |

## Seeded level 6

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Blade Barrier | Partial | `cap.zones_barriers` | |
| Chain Lightning | Stub | `cap.special_effects` | |
| Circle of Death | Done | — | |
| Disintegrate | Stub | `cap.special_effects` | |
| Eyebite | Partial | — | |
| Flesh to Stone | Partial | `cap.conditions_full` | Petrified Missing |
| Freezing Sphere | Done | — | |
| Harm | Stub | `cap.special_effects` | max-HP reduce |
| Heal | Done | — | |
| Irresistible Dance | Stub | `cap.special_effects` | |
| Sunbeam | Stub | `cap.special_effects` | refire |
| Wall of Ice | Stub | `cap.zones_barriers` | `wall_barrier` |

## Not seeded — priority combat backlog

Grouped by typical level. Mark `OOS` only for non-combat when verifying against PHB.

### Cantrips

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Booming Blade | Missing | `cap.weapon_riders` | |
| Green-Flame Blade | Missing | `cap.weapon_riders` | |
| True Strike | Missing | `cap.weapon_riders` | 2024 revision |
| Sword Burst | Missing | — | |
| Word of Radiance | Missing | — | |
| Produce Flame | Missing | — | |
| Shillelagh | Missing | `cap.weapon_riders` | |
| Thorn Whip | Missing | `cap.special_effects` | pull |
| Starry Wisp | Missing | — | |
| Sorcerous Burst | Missing | — | |

### Level 1

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Absorb Elements | Missing | `cap.reaction_spells` | |
| Armor of Agathys | Missing | — | Temp HP + cold retaliate |
| Compelled Duel | Missing | — | |
| Detect Magic | OOS | — | |
| Divine Favor | Missing | `cap.weapon_riders` | |
| Divine Smite | Missing | `cap.weapon_riders` | 2024 spell form |
| Ensnaring Strike | Missing | `cap.weapon_riders` | |
| Expeditious Retreat | Missing | `cap.economy_transformers` | |
| Grease | Missing | — | Prone terrain |
| Hail of Thorns | Missing | `cap.weapon_riders` | |
| Hellish Rebuke | Missing | `cap.reaction_spells` | Seeded on Fiend Cultist as reaction intent |
| Hex | Missing | `cap.weapon_riders` | |
| Hunter’s Mark | Partial | `cap.weapon_riders` | Feature path Partial; spell polish |
| Ice Knife | Missing | — | |
| Jump | OOS | — | Unless movement-critical |
| Mage Armor | Missing | `cap.computed_ac` | Or Exception as flat AC |
| Searing Smite | Missing | `cap.weapon_riders` | |
| Shield of Faith | Missing | — | AC bonus |
| Thunderous Smite | Missing | `cap.weapon_riders` | |
| Wrathful Smite | Missing | `cap.weapon_riders` | |
| Dissonant Whispers | Missing | `cap.special_effects` | Forced move |
| Speak with Animals | OOS | — | |

### Level 2

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Aid | Missing | — | HP bump |
| Blur | Missing | `cap.economy_transformers` | Attack dis vs self |
| Branding Smite / Shining Smite | Missing | `cap.weapon_riders` | |
| Darkness | Missing | `cap.conditions_full` | Heavily obscured zone |
| Dragon’s Breath | Missing | — | |
| Enhance Ability | OOS | — | Mostly checks |
| Enlarge/Reduce | Missing | `cap.economy_transformers` | |
| Heat Metal | Missing | — | |
| Invisibility | Missing | — | |
| Lesser Restoration | Missing | `cap.conditions_full` | |
| Magic Weapon | Missing | `cap.weapon_riders`, `cap.magic_items` | |
| Mirror Image | Missing | `cap.economy_transformers` | |
| Moonbeam | Missing | — | |
| Pass without Trace | OOS | — | |
| Phantasmal Force | Missing | — | |
| Spike Growth | Missing | — | Difficult + damage terrain |

### Level 3

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Aura of Vitality | Missing | — | |
| Blink | Missing | `cap.economy_transformers` | |
| Call Lightning | Missing | — | |
| Counterspell | Missing | `cap.reaction_spells` | |
| Crusader’s Mantle | Missing | `cap.weapon_riders` | |
| Dispel Magic | Missing | — | End spells/zones |
| Elemental Weapon | Missing | `cap.weapon_riders` | |
| Fire Shield | Missing | `cap.reaction_spells` | |
| Fly | Missing | — | Speed/terrain |
| Haste | Missing | `cap.economy_transformers` | Extra action |
| Lightning Arrow | Missing | `cap.weapon_riders` | |
| Magic Circle | Missing | — | |
| Mass Healing Word | Missing | — | |
| Protection from Energy | Missing | `cap.damage_modifiers` | |
| Remove Curse | Missing | `cap.conditions_full` | |
| Revivify | Missing | — | Combat revive |
| Conjure Animals / Barrage (2024 form) | Missing | `cap.summons` | Verify 2024 name |

### Level 4+

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Dimension Door | Missing | `cap.special_effects` | Teleport |
| Fire Shield (if listed L4 in print) | Missing | `cap.reaction_spells` | Confirm level in PHB |
| Freedom of Movement | Missing | — | |
| Greater Restoration | Missing | `cap.conditions_full` | |
| Guardian of Faith | Missing | — | |
| Polymorph | Missing | `cap.transforms` | |
| Stoneskin | Missing | `cap.damage_modifiers` | |
| Animate Dead | Missing | `cap.summons` | |
| Contagion | Missing | `cap.conditions_full` | |
| Destructive Wave | Missing | — | |
| Far Step | Missing | `cap.economy_transformers`, `cap.special_effects` | |
| Hold Monster | Partial | `cap.repeat_saves` | Seeded |
| Insect Plague | Missing | — | |
| Steel Wind Strike | Missing | `cap.special_effects` | Multi-teleport attacks |
| Wall of Force | Missing | `cap.zones_barriers` | |
| Blade Barrier | Partial | `cap.zones_barriers` | Seeded |
| Circle of Death | Done | — | Seeded |
| Disintegrate | Stub | `cap.special_effects` | Seeded |
| Find Familiar (combat pet) | Missing | `cap.summons` | Combat-only use |
| Conjure Elemental / Fey / Celestial / etc. | Missing | `cap.summons` | Verify 2024 conjure suite |
| Summon Dragon | Missing | `cap.summons` | SRD 5.2 name |
| Finger of Death | Missing | — | |
| Forcecage | Missing | `cap.zones_barriers` | |
| Plane Shift | OOS | — | Unless banish-like combat use |
| Power Word Stun | Missing | — | |
| Reverse Gravity | Missing | — | |
| Prismatic Spray | Missing | — | |
| Power Word Kill | Missing | — | |
| Meteor Swarm | Missing | — | |
| Time Stop | Missing | `cap.economy_transformers` | Hard; may Exception |
| Wish | Exception | — | Too open-ended for AI sim |

## Verification note

PHB has more combat spells than listed under “not seeded.” When working Phase **5.13**, walk the PHB spell chapter (combat-only), add missing **names** here, and keep descriptions out of the repo.

## Related

- [[rules-coverage]]
- [[concepts/spell-system]]
- [[entities/spell-targeting]]

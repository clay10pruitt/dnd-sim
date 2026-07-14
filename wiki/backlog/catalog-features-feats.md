---
type: backlog
title: Catalog — features, masteries, styles, feats
description: Weapon masteries, fighting styles, combat feats, shared class features
tags: [backlog, rules-coverage, feats, weapon-mastery]
updated: 2026-07-14
sources: [todo.md]
---

# Catalog — features, masteries, styles, feats

Combat-relevant PHB 2024 names listed; non-combat feats marked `OOS`. Subclass-specific kits are tracked primarily on [[catalog-classes]].  
**Status** is the implementation signal; **Feasibility** ranks implementation difficulty — see [[rules-coverage]].  
Do **not** omit a PHB feat because it is social or hard — use `OOS` / `Exception` and **Feasibility** (`Impossible` when the combat sim cannot model it without a bounded redesign; prefer **Hard** / **Moderate** + Exception notes when a combat-honest approximation exists).  
**Partial feats:** implement only combat-applicable parts (e.g. Search/Study skill hooks, ritual spells on the creature list); skip lip-reading, downtime, etc. When a feat grants the same effect as both an Action and a Bonus Action, seed both on the creature and bias Tactical AI toward the BA option.

## Weapon Mastery properties

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Cleave | Missing | `cap.weapon_mastery` | Easy | Extra adjacent attack |
| Graze | Missing | `cap.weapon_mastery` | Easy | Damage on miss |
| Nick | Missing | `cap.weapon_mastery` | Easy | Light extra attack in Attack action |
| Push | Missing | `cap.weapon_mastery` | Easy | Forced movement on hit |
| Sap | Missing | `cap.weapon_mastery` | Easy | Disadvantage on next attack |
| Slow | Missing | `cap.weapon_mastery` | Easy | Speed −10 ft (mastery, not Slow spell) |
| Topple | Missing | `cap.weapon_mastery` | Easy | Save or Prone |
| Vex | Missing | `cap.weapon_mastery` | Easy | Advantage on next attack vs target |

## Fighting Style feats

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Archery | Missing | `cap.fighting_styles` | Easy |  |
| Blessed Warrior | Missing | `cap.fighting_styles` | Easy | Paladin-only cantrips |
| Blind Fighting | Missing | `cap.fighting_styles` | Easy |  |
| Defense | Missing | `cap.fighting_styles` | Easy |  |
| Druidic Warrior | Missing | `cap.fighting_styles` | Easy | Ranger-only cantrips |
| Dueling | Stub | `cap.fighting_styles` | Easy | In seed on Fighter descriptively |
| Great Weapon Fighting | Missing | `cap.fighting_styles` | Easy |  |
| Interception | Missing | `cap.fighting_styles`, `cap.monster_reactions` | Moderate | Reaction reduce damage |
| Protection | Missing | `cap.fighting_styles`, `cap.monster_reactions` | Moderate | Reaction impose dis |
| Thrown Weapon Fighting | Missing | `cap.fighting_styles` | Easy |  |
| Two-Weapon Fighting | Partial | `cap.fighting_styles` | Easy | Off-hand mod hook exists |
| Unarmed Fighting | Missing | `cap.fighting_styles` | Easy |  |

## Shared / chassis class features (high priority)

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Extra Attack | Done | — | — | Fighter/Barbarian/etc. scaling |
| Second Wind | Done | — | — |  |
| Action Surge | Done | — | — |  |
| Indomitable | Done | — | — |  |
| Rage | Done | — | — |  |
| Reckless Attack | Done | — | — |  |
| Unarmored Defense | Done | — | — | Monk (and similar) |
| Cunning Action | Done | — | — |  |
| Sneak Attack | Done | — | — |  |
| Evasion | Done | — | — |  |
| Uncanny Dodge | Done | — | — |  |
| Channel Divinity (generic) | Partial | `cap.subclass_kits` | Moderate | Turn Undead / Preserve Life / Sacred Weapon |
| Divine Smite | Partial | `cap.weapon_riders` | Easy |  |
| Lay on Hands | Done | — | — |  |
| Ki / Focus points suite | Partial | `cap.subclass_kits` | Moderate | Flurry, Patient Defense, Step of Wind, Stunning Strike Done |
| Bardic Inspiration | Partial | `cap.bardic_consume` | Easy | Pool Done; consume Missing |
| Innate Sorcery | Done | — | — |  |
| Metamagic + Sorcery Points | Missing | `cap.metamagic` | Moderate |  |
| Magical Cunning | Done | — | — |  |
| Pact Magic / Mystic Arcanum | Missing | `cap.subclass_kits` | Moderate |  |
| Wild Shape | Missing | `cap.transforms` | Moderate |  |
| Aura of Protection / Courage | Missing | `cap.subclass_kits` | Moderate |  |
| Hunter’s Mark (feature scaling) | Partial | `cap.weapon_riders` | Easy |  |
| Weapon Mastery (class feature) | Missing | `cap.weapon_mastery` | Easy | Grants mastery slots |
| Fighting Style (class feature) | Partial | `cap.fighting_styles` | Easy |  |

## Origin feats (combat-relevant)

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Alert | Missing | `cap.feats` | Moderate | Initiative / surprise |
| Crafter | OOS | — | Impossible | Non-combat crafting |
| Healer | Partial interest | `cap.feats` | Moderate | Combat heal tool use |
| Lucky | Missing | `cap.feats` | Moderate | Rerolls in combat |
| Magic Initiate | Missing | `cap.feats` | Moderate | Extra cantrip/spell |
| Musician | OOS | — | Impossible | Mostly non-combat; bounded combat inspiration buff = Moderate redesign |
| Savage Attacker | Missing | `cap.feats` | Moderate | Reroll weapon damage |
| Skilled | Missing | `cap.feats` | Moderate | Proficiency in 3 skills; combat via Search and occasional checks |
| Tavern Brawler | Missing | `cap.feats` | Moderate | Unarmed / improvised |
| Tough | Missing | `cap.feats` | Moderate | HP |

## General feats (combat-relevant)

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Ability Score Improvement | Exception | — | — | Handled as flat stats on creatures |
| Actor | OOS | — | Impossible | Social performance; bounded combat disguise → Hard + `cap.dynamic_hostility` |
| Athlete | Missing | `cap.feats` | Moderate | Stand from Prone 5 ft move; climb at walk speed; running long jump; STR/DEX +1 as flat stat |
| Charger | Missing | `cap.feats` | Moderate |  |
| Chef | OOS | — | Impossible | Non-combat / downtime |
| Crossbow Expert | Missing | `cap.feats` | Moderate |  |
| Crusher | Missing | `cap.feats` | Moderate |  |
| Defensive Duelist | Missing | `cap.feats`, reaction | Moderate |  |
| Dual Wielder | Missing | `cap.feats` | Moderate |  |
| Durable | Missing | `cap.feats` | Moderate |  |
| Elemental Adept | Missing | `cap.feats` | Moderate | Ignore resist of chosen type |
| Fey-Touched | Missing | `cap.feats` | Moderate | Misty Step + 1st-level |
| Grappler | Missing | `cap.feats` | Moderate |  |
| Great Weapon Master | Missing | `cap.feats` | Moderate |  |
| Heavily Armored | Missing | `cap.feats` | Moderate |  |
| Heavy Armor Master | Missing | `cap.feats` | Moderate | Damage reduction |
| Inspiring Leader | Missing | `cap.feats` | Moderate | Temp HP |
| Keen Mind | Missing | `cap.feats` | Moderate | Partial: INT +1 flat; advantage on INT recall for Study; skip direction/time/read speed |
| Lightly Armored | Missing | `cap.feats` | Moderate |  |
| Mage Slayer | Missing | `cap.feats` | Moderate |  |
| Martial Weapon Training | Missing | `cap.feats` | Moderate |  |
| Medium Armor Master | Missing | `cap.feats` | Moderate |  |
| Moderately Armored | Missing | `cap.feats` | Moderate |  |
| Mounted Combatant | Missing | `cap.feats` | Moderate | Mounts may be Exception |
| Observant | Missing | `cap.feats` | Moderate | Partial: +passive Perception/Investigation for combat; INT/WIS +1 flat; skip lip-reading |
| Piercer | Missing | `cap.feats` | Moderate |  |
| Poisoner | Missing | `cap.feats` | Moderate |  |
| Polearm Master | Missing | `cap.feats` | Moderate | BA + reaction |
| Resilient | Missing | `cap.feats` | Moderate |  |
| Ritual Caster | Missing | `cap.feats` | Moderate | Learn ritual spells on creature list (cast in combat if AI selects) |
| Sentinel | Missing | `cap.feats` | Moderate | Reaction stop |
| Shadow-Touched | Missing | `cap.feats` | Moderate |  |
| Sharpshooter | Missing | `cap.feats` | Moderate |  |
| Shield Master | Missing | `cap.feats` | Moderate |  |
| Skill Expert | Missing | `cap.feats` | Moderate | +1 ability; proficiency + expertise on combat-relevant skills (Search, Study) |
| Skulker | Missing | `cap.feats` | Moderate |  |
| Slasher | Missing | `cap.feats` | Moderate |  |
| Speedy | Missing | `cap.feats` | Moderate |  |
| Spell Sniper | Missing | `cap.feats` | Moderate |  |
| Telekinetic | Missing | `cap.feats` | Moderate | Shove / Mage Hand |
| Telepathic | OOS | — | Impossible | Open-ended telepathy; bounded combat alert ping = Hard redesign |
| War Caster | Missing | `cap.feats`, `cap.reaction_spells` | Moderate | Opportunity spell |
| Weapon Master | Missing | `cap.weapon_mastery`, `cap.feats` | Moderate |  |

## Epic boon feats (combat-relevant)

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Boon of Combat Prowess | Missing | `cap.feats` | Moderate | High-level |
| Boon of Dimensional Travel | Missing | `cap.feats` | Moderate |  |
| Boon of Energy Resistance | Missing | `cap.feats` | Moderate |  |
| Boon of Fate | Missing | `cap.feats` | Moderate |  |
| Boon of Fortitude | Missing | `cap.feats` | Moderate |  |
| Boon of Irresistible Offense | Missing | `cap.feats` | Moderate |  |
| Boon of Recovery | Missing | `cap.feats` | Moderate |  |
| Boon of Skill | Missing | `cap.feats` | Moderate | Expertise on combat-relevant skills (Search, Study, Hide, …) — bounded from PHB all-skills |
| Boon of Speed | Missing | `cap.feats` | Moderate |  |
| Boon of Spell Recall | Missing | `cap.feats` | Moderate |  |
| Boon of the Night Spirit | Missing | `cap.feats` | Moderate |  |
| Boon of Truesight | Missing | `cap.feats` | Moderate |  |

## Related

- [[rules-coverage]]
- [[catalog-classes]]
- [[concepts/action-economy]]
- [[entities/features-registry]]

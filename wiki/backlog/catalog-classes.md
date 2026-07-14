---
type: backlog
title: Catalog — classes & subclasses
description: PHB 2024 12 classes × 4 subclasses + chassis status
tags: [backlog, rules-coverage, classes]
updated: 2026-07-14
sources: [todo.md]
---

# Catalog — classes & subclasses

PHB 2024: **12 classes**, **4 subclasses each** (48). Names only; no rule text.  
**Status** is the implementation signal; optional “in seed” in Notes for smoke tests.  
Status / Needs / Feasibility → see [[rules-coverage]] and [[engine-capabilities]].

**Smoke tests today:** 11 PC classes with one subclass each (Druid missing as PC). Party tiers: Fighter Champion, Wizard Evoker, Rogue Thief, Cleric Life. Extended roster in `backend/seed_classes.py`.

## Classes (chassis)

| Class | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Barbarian | Partial | `cap.weapon_mastery`, `cap.subclass_kits` | Moderate | Rage / Reckless in seed; Berserker subclass Partial |
| Bard | Partial | `cap.bardic_consume`, `cap.subclass_kits` | Moderate | Bardic Inspiration pool; consumption Missing |
| Cleric | Partial | `cap.subclass_kits` | Moderate | Life Domain Channel Divinity Partial; other domains Missing |
| Druid | Missing | `cap.transforms`, `cap.subclass_kits`, `cap.summons` | Moderate | No PC in seed; Wild Shape is hard dependency |
| Fighter | Partial | `cap.weapon_mastery`, `cap.fighting_styles`, `cap.subclass_kits` | Moderate | Champion Extra Attack / Second Wind / Action Surge Done |
| Monk | Partial | `cap.subclass_kits` | Moderate | Open Hand ki suite largely Done |
| Paladin | Partial | `cap.weapon_riders`, `cap.fighting_styles`, `cap.subclass_kits` | Moderate | Divine Smite Partial; auras Missing |
| Ranger | Partial | `cap.weapon_riders`, `cap.weapon_mastery`, `cap.subclass_kits` | Moderate | Hunter’s Mark Partial |
| Rogue | Partial | `cap.weapon_mastery`, `cap.subclass_kits` | Moderate | Thief / Cunning Action / Sneak Attack Done |
| Sorcerer | Partial | `cap.metamagic`, `cap.subclass_kits` | Moderate | Innate Sorcery Done; Metamagic Missing |
| Warlock | Partial | `cap.subclass_kits`, `cap.reaction_spells` | Moderate | Magical Cunning Done; invocations / Mystic Arcanum Missing |
| Wizard | Partial | `cap.subclass_kits` | Moderate | Evoker in seed; other schools Missing |

## Subclasses

### Barbarian

| Subclass | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Path of the Berserker | Partial | `cap.subclass_kits` | Moderate | In seed; frenzy/kit incomplete |
| Path of the Wild Heart | Missing | `cap.subclass_kits` | Moderate |  |
| Path of the World Tree | Missing | `cap.subclass_kits` | Moderate |  |
| Path of the Zealot | Missing | `cap.subclass_kits` | Moderate |  |

### Bard

| Subclass | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| College of Dance | Missing | `cap.subclass_kits` | Moderate |  |
| College of Glamour | Missing | `cap.subclass_kits` | Moderate |  |
| College of Lore | Partial | `cap.subclass_kits` | Moderate | In seed |
| College of Valor | Missing | `cap.subclass_kits` | Moderate |  |

### Cleric

| Subclass | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Life Domain | Partial | `cap.subclass_kits` | Moderate | In seed; Preserve Life |
| Light Domain | Missing | `cap.subclass_kits` | Moderate |  |
| Trickery Domain | Missing | `cap.subclass_kits` | Moderate |  |
| War Domain | Missing | `cap.subclass_kits` | Moderate |  |

### Druid

| Subclass | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Circle of the Land | Missing | `cap.transforms`, `cap.subclass_kits` | Moderate |  |
| Circle of the Moon | Missing | `cap.transforms`, `cap.subclass_kits` | Moderate | Combat Wild Shape priority |
| Circle of the Sea | Missing | `cap.transforms`, `cap.subclass_kits` | Moderate |  |
| Circle of the Stars | Missing | `cap.subclass_kits` | Moderate |  |

### Fighter

| Subclass | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Battle Master | Missing | `cap.subclass_kits` | Moderate | Maneuver dice system |
| Champion | Partial | `cap.weapon_mastery` | Easy | In seed; crit improvements TBD |
| Eldritch Knight | Missing | `cap.subclass_kits` | Moderate | Spell + weapon hybrid |
| Psi Warrior | Missing | `cap.subclass_kits` | Moderate |  |

### Monk

| Subclass | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Warrior of Mercy | Missing | `cap.subclass_kits` | Moderate |  |
| Warrior of Shadow | Missing | `cap.subclass_kits` | Moderate |  |
| Warrior of the Elements | Missing | `cap.subclass_kits` | Moderate |  |
| Warrior of the Open Hand | Partial | — | Easy | In seed; core Open Hand features largely Done |

### Paladin

| Subclass | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Oath of Devotion | Partial | `cap.subclass_kits` | Moderate | In seed |
| Oath of Glory | Missing | `cap.subclass_kits` | Moderate |  |
| Oath of the Ancients | Missing | `cap.subclass_kits` | Moderate | Auras |
| Oath of Vengeance | Missing | `cap.subclass_kits` | Moderate |  |

### Ranger

| Subclass | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Beast Master | Missing | `cap.summons`, `cap.subclass_kits` | Moderate | Companion combatant |
| Fey Wanderer | Missing | `cap.subclass_kits` | Moderate |  |
| Gloom Stalker | Missing | `cap.subclass_kits` | Moderate |  |
| Hunter | Partial | `cap.subclass_kits` | Moderate | In seed |

### Rogue

| Subclass | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Arcane Trickster | Missing | `cap.subclass_kits` | Moderate |  |
| Assassin | Missing | `cap.subclass_kits` | Moderate |  |
| Soulknife | Missing | `cap.subclass_kits` | Moderate |  |
| Thief | Partial | — | Easy | In seed |

### Sorcerer

| Subclass | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Aberrant Sorcery | Missing | `cap.metamagic`, `cap.subclass_kits` | Moderate |  |
| Clockwork Sorcery | Missing | `cap.metamagic`, `cap.subclass_kits` | Moderate |  |
| Draconic Sorcery | Partial | `cap.metamagic` | Moderate | In seed (Draconic Bloodline) |
| Wild Magic Sorcery | Missing | `cap.metamagic`, `cap.subclass_kits` | Hard | Surge table |

### Warlock

| Subclass | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Archfey Patron | Missing | `cap.subclass_kits` | Moderate |  |
| Celestial Patron | Missing | `cap.subclass_kits` | Moderate |  |
| Fiend Patron | Partial | `cap.subclass_kits` | Moderate | In seed (The Fiend) |
| Great Old One Patron | Missing | `cap.subclass_kits` | Moderate |  |

### Wizard

| Subclass | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Abjurer | Missing | `cap.subclass_kits` | Moderate |  |
| Diviner | Missing | `cap.subclass_kits` | Hard | Portent |
| Evoker | Partial | — | Easy | In seed (School of Evocation) |
| Illusionist | Missing | `cap.subclass_kits`, `cap.spell_options`, `cap.summons` | Hard | Kit via bounded illusion decoy options (not open-ended text) |

## Related

- [[rules-coverage]]
- [[catalog-features-feats]]
- [[entities/features-registry]]
- [[entities/seed-data]]

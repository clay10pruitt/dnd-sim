---
type: backlog
title: Catalog — classes & subclasses
description: PHB 2024 12 classes × 4 subclasses + chassis status
tags: [backlog, rules-coverage, classes]
updated: 2026-07-12
sources: [todo.md]
---

# Catalog — classes & subclasses

PHB 2024: **12 classes**, **4 subclasses each** (48). Names only; no rule text.  
Status / Needs → see [[rules-coverage]] and [[engine-capabilities]].

**Seed today:** 11 PC classes with one subclass each (Druid missing as PC). Party tiers: Fighter Champion, Wizard Evoker, Rogue Thief, Cleric Life. Extended roster in `backend/seed_classes.py`.

## Classes (chassis)

| Class | Status | Needs | Notes |
|-------|--------|-------|-------|
| Barbarian | Partial | `cap.weapon_mastery`, `cap.subclass_kits` | Rage / Reckless seeded; Berserker subclass Partial |
| Bard | Partial | `cap.bardic_consume`, `cap.subclass_kits` | Bardic Inspiration pool; consumption Missing |
| Cleric | Partial | `cap.subclass_kits` | Life Domain Channel Divinity Partial; other domains Missing |
| Druid | Missing | `cap.transforms`, `cap.subclass_kits`, `cap.summons` | Not a seeded PC; Wild Shape is hard dependency |
| Fighter | Partial | `cap.weapon_mastery`, `cap.fighting_styles`, `cap.subclass_kits` | Champion Extra Attack / Second Wind / Action Surge Done |
| Monk | Partial | `cap.subclass_kits` | Open Hand ki suite largely Done |
| Paladin | Partial | `cap.weapon_riders`, `cap.fighting_styles`, `cap.subclass_kits` | Divine Smite Partial; auras Missing |
| Ranger | Partial | `cap.weapon_riders`, `cap.weapon_mastery`, `cap.subclass_kits` | Hunter’s Mark Partial |
| Rogue | Partial | `cap.weapon_mastery`, `cap.subclass_kits` | Thief / Cunning Action / Sneak Attack Done |
| Sorcerer | Partial | `cap.metamagic`, `cap.subclass_kits` | Innate Sorcery Done; Metamagic Missing |
| Warlock | Partial | `cap.subclass_kits`, `cap.reaction_spells` | Magical Cunning Done; invocations / Mystic Arcanum Missing |
| Wizard | Partial | `cap.subclass_kits` | Evoker seeded; other schools Missing |

## Subclasses

### Barbarian

| Subclass | Status | Needs | Notes |
|----------|--------|-------|-------|
| Path of the Berserker | Partial | `cap.subclass_kits` | Seeded name; frenzy/kit incomplete |
| Path of the Wild Heart | Missing | `cap.subclass_kits` | |
| Path of the World Tree | Missing | `cap.subclass_kits` | |
| Path of the Zealot | Missing | `cap.subclass_kits` | |

### Bard

| Subclass | Status | Needs | Notes |
|----------|--------|-------|-------|
| College of Dance | Missing | `cap.subclass_kits` | |
| College of Glamour | Missing | `cap.subclass_kits` | |
| College of Lore | Partial | `cap.subclass_kits` | Seeded |
| College of Valor | Missing | `cap.subclass_kits` | |

### Cleric

| Subclass | Status | Needs | Notes |
|----------|--------|-------|-------|
| Life Domain | Partial | `cap.subclass_kits` | Seeded; Preserve Life |
| Light Domain | Missing | `cap.subclass_kits` | |
| Trickery Domain | Missing | `cap.subclass_kits` | |
| War Domain | Missing | `cap.subclass_kits` | |

### Druid

| Subclass | Status | Needs | Notes |
|----------|--------|-------|-------|
| Circle of the Land | Missing | `cap.transforms`, `cap.subclass_kits` | |
| Circle of the Moon | Missing | `cap.transforms`, `cap.subclass_kits` | Combat Wild Shape priority |
| Circle of the Sea | Missing | `cap.transforms`, `cap.subclass_kits` | |
| Circle of the Stars | Missing | `cap.subclass_kits` | |

### Fighter

| Subclass | Status | Needs | Notes |
|----------|--------|-------|-------|
| Battle Master | Missing | `cap.subclass_kits` | Maneuver dice system |
| Champion | Partial | `cap.weapon_mastery` | Seeded; crit improvements TBD |
| Eldritch Knight | Missing | `cap.subclass_kits` | Spell + weapon hybrid |
| Psi Warrior | Missing | `cap.subclass_kits` | |

### Monk

| Subclass | Status | Needs | Notes |
|----------|--------|-------|-------|
| Warrior of Mercy | Missing | `cap.subclass_kits` | |
| Warrior of Shadow | Missing | `cap.subclass_kits` | |
| Warrior of the Elements | Missing | `cap.subclass_kits` | |
| Warrior of the Open Hand | Partial | — | Seeded; core Open Hand features largely Done |

### Paladin

| Subclass | Status | Needs | Notes |
|----------|--------|-------|-------|
| Oath of Devotion | Partial | `cap.subclass_kits` | Seeded |
| Oath of Glory | Missing | `cap.subclass_kits` | |
| Oath of the Ancients | Missing | `cap.subclass_kits` | Auras |
| Oath of Vengeance | Missing | `cap.subclass_kits` | |

### Ranger

| Subclass | Status | Needs | Notes |
|----------|--------|-------|-------|
| Beast Master | Missing | `cap.summons`, `cap.subclass_kits` | Companion combatant |
| Fey Wanderer | Missing | `cap.subclass_kits` | |
| Gloom Stalker | Missing | `cap.subclass_kits` | |
| Hunter | Partial | `cap.subclass_kits` | Seeded |

### Rogue

| Subclass | Status | Needs | Notes |
|----------|--------|-------|-------|
| Arcane Trickster | Missing | `cap.subclass_kits` | |
| Assassin | Missing | `cap.subclass_kits` | |
| Soulknife | Missing | `cap.subclass_kits` | |
| Thief | Partial | — | Seeded |

### Sorcerer

| Subclass | Status | Needs | Notes |
|----------|--------|-------|-------|
| Aberrant Sorcery | Missing | `cap.metamagic`, `cap.subclass_kits` | |
| Clockwork Sorcery | Missing | `cap.metamagic`, `cap.subclass_kits` | |
| Draconic Sorcery | Partial | `cap.metamagic` | Seeded as Draconic Bloodline |
| Wild Magic Sorcery | Missing | `cap.metamagic`, `cap.subclass_kits` | Surge table |

### Warlock

| Subclass | Status | Needs | Notes |
|----------|--------|-------|-------|
| Archfey Patron | Missing | `cap.subclass_kits` | |
| Celestial Patron | Missing | `cap.subclass_kits` | |
| Fiend Patron | Partial | `cap.subclass_kits` | Seeded as The Fiend |
| Great Old One Patron | Missing | `cap.subclass_kits` | |

### Wizard

| Subclass | Status | Needs | Notes |
|----------|--------|-------|-------|
| Abjurer | Missing | `cap.subclass_kits` | |
| Diviner | Missing | `cap.subclass_kits` | Portent |
| Evoker | Partial | — | Seeded (School of Evocation) |
| Illusionist | Missing | `cap.subclass_kits` | |

## Related

- [[rules-coverage]]
- [[catalog-features-feats]]
- [[entities/features-registry]]
- [[entities/seed-data]]

---
type: backlog
title: Catalog — monsters
description: MM 2025 combat checklist, pattern coverage, exemplars in seed
tags: [backlog, rules-coverage, monsters, mm2025]
updated: 2026-07-14
sources: [todo.md]
---

# Catalog — monsters

Monster Manual **2025** (~500+ stat blocks). Prototype bar = **pattern coverage + exemplars**, not seeding every row.  
**Status** is the implementation signal; optional “in seed” in Notes for smoke tests.  
Full alphabetical fill: verify against physical MM Appendix B (CR list) — add **names only**.

## Pattern coverage (prototype systems)

Prove each pattern on ≥1 in-seed exemplar before calling Phase 5 monster systems done.

| Pattern | Capability | Feasibility | Exemplar target | Status |
|---------|------------|-------------|-----------------|--------|
| Multiattack | — (exists) | — | Most combatants | Done |
| Pack tactics / ally advantage | `cap.traits`, `cap.flanking` | Moderate | Goblin | Missing |
| Bonus Disengage/Hide | — | — | Goblin Nimble Escape | Done |
| Monster save action | `cap.monster_save_actions` | — | Pirate Captain / Mummy Dreadful Glare | Done |
| Monster reaction | `cap.monster_reactions` | Easy | Goblin Boss Redirect; Mummy Whirlwind | Missing |
| Weapon / pact riders | `cap.traits` | Easy | Fiend Cultist Pact Axe | Missing |
| Spellcasting monster | — | Easy | Cultists, Mummy Lord | Partial |
| Magic Resistance | `cap.traits` | Easy | Mummy Lord | Missing |
| Legendary Resistance | `cap.traits` | Easy | Mummy Lord | Missing |
| Legendary actions | `cap.legendary` | Moderate | Mummy Lord | Missing (schema only) |
| Lair actions | `cap.lair` | Moderate | Dragon / Mummy Lord lair | Missing |
| Recharge ability | `cap.recharge` | Moderate | Pick dragon breath / similar | Missing |
| Reaction spell | `cap.reaction_spells` | Easy | Fiend Cultist Hellish Rebuke | Missing |
| Large/Huge footprint | pathfinding | Easy | Giant Crocodile | Partial |

## Exemplars (in seed)

Smoke-test stat blocks in `backend/seed.py`. Verified-by targets for pattern rows above.

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Goblin | Partial | `cap.traits`, `cap.flanking` | Moderate | Nimble Escape Done; Pack Tactics Missing |
| Goblin Boss | Partial | `cap.monster_reactions` | Easy | Redirect Attack Missing |
| Pirate | Partial | — | Easy | Basic martial |
| Pirate Captain | Partial | — | Easy | Panache / Charm saves Done |
| Giant Crocodile | Partial | — | Easy | Multiattack |
| Cultist | Partial | — | Easy | Spell list |
| Fiend Cultist | Partial | `cap.traits`, `cap.reaction_spells` | Moderate | Pact Axe + Hellish Rebuke Missing |
| Cultist Hierophant | Partial | — | Easy | Higher caster |
| Mummy Lord | Partial | `cap.legendary`, `cap.traits`, `cap.monster_reactions` | Moderate | Dreadful Glare save Done; legendary JSON unused |

## MM 2025 name backlog

Populate remaining book names from the physical CR appendix. Below: commonly cited **new or renamed** 2025 entries (names only).

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Aarakocra Aeromancer | Missing | — | Moderate |  |
| Aarakocra Skirmisher | Missing | — | Moderate |  |
| Aberrant Cultist | Missing | — | Moderate |  |
| Animal Lord | Missing | `cap.legendary` | Moderate | High CR |
| Animated Broom | Missing | — | Moderate |  |
| Animated Flying Sword | Missing | — | Moderate |  |
| Animated Rug of Smothering | Missing | — | Moderate |  |
| Arch Hag | Missing | `cap.legendary` | Moderate |  |
| Archpriest | Missing | — | Moderate |  |
| Azer Pyromancer | Missing | — | Moderate |  |
| Azer Sentinel | Missing | — | Moderate |  |
| Bandit Crime Lord | Missing | — | Moderate |  |
| Bandit Deceiver | Missing | — | Moderate |  |
| Berserker Commander | Missing | — | Moderate |  |
| Blob of Annihilation | Missing | `cap.legendary`, `cap.lair` | Moderate | Titan |
| Brazen Gorgon | Missing | — | Moderate |  |
| Bugbear Stalker | Missing | — | Moderate |  |
| Bugbear Warrior | Missing | — | Moderate |  |
| Bullywog Bog Sage | Missing | — | Moderate |  |
| Bullywog Warrior | Missing | — | Moderate |  |
| Centaur Trooper | Missing | — | Moderate |  |
| Centaur Warden | Missing | — | Moderate |  |
| Cockatrice Regent | Missing | — | Moderate |  |
| Colossus | Missing | `cap.legendary` | Moderate | Titan |
| Cultist Fanatic | Missing | — | Moderate | Distinct from seed Cultist |
| Cyclops Oracle | Missing | — | Moderate |  |
| Cyclops Sentry | Missing | — | Moderate |  |
| Death Cultist | Missing | — | Moderate |  |
| Death Knight Aspirant | Missing | — | Moderate |  |
| Dire Worg | Missing | — | Moderate |  |
| Dracolich | Missing | `cap.legendary`, `cap.lair` | Moderate |  |
| Elemental Cataclysm | Missing | `cap.legendary` | Moderate | Titan |
| Elemental Cultist | Missing | — | Moderate |  |
| Empyrean Iota | Missing | — | Moderate |  |
| Faerie Dragon Adult | Missing | — | Moderate |  |
| Faerie Dragon Youth | Missing | — | Moderate |  |
| Gas Spore Fungus | Missing | — | Moderate |  |
| Ghast Gravecaller | Missing | — | Moderate |  |
| Giant Axe Beak | Missing | — | Moderate |  |
| Giant Venomous Snake | Missing | — | Moderate |  |
| Githyanki Dracomancer | Missing | — | Moderate |  |
| Githyanki Knight | Missing | — | Moderate |  |
| Githyanki Warrior | Missing | — | Moderate |  |
| Githzerai Monk | Missing | — | Moderate |  |
| Githzerai Psion | Missing | — | Moderate |  |
| Githzerai Zerth | Missing | — | Moderate |  |
| Gladiator | Missing | — | Moderate |  |
| Gnoll Warrior | Missing | — | Moderate |  |
| Goblin Hexer | Missing | — | Moderate |  |
| Goblin Warrior | Missing | — | Moderate | MM 2025 name; seed exemplar: Goblin |
| Graveyard Revenant | Missing | — | Moderate |  |
| Grick Ancient | Missing | — | Moderate |  |
| Guard Captain | Missing | — | Moderate |  |
| Gulthias Blight | Missing | — | Moderate |  |
| Half-Dragon | Missing | — | Moderate |  |
| Haunting Revenant | Missing | — | Moderate |  |
| Hobgoblin Captain | Missing | — | Moderate |  |
| Jackalwere | Missing | — | Moderate |  |
| Juvenile Shadow Dragon | Missing | `cap.lair` | Moderate |  |
| Kobold Warrior | Missing | — | Moderate |  |
| Kuo-Toa Monitor | Missing | — | Moderate |  |
| Lacedon Ghoul | Missing | — | Moderate |  |
| Lizardfolk Geomancer | Missing | — | Moderate |  |
| Lizardfolk Sovereign | Missing | — | Moderate |  |
| Manes Vaporspawn | Missing | — | Moderate |  |
| Merfolk Skirmisher | Missing | — | Moderate |  |
| Merfolk Wavemaster | Missing | — | Moderate |  |
| Minotaur of Baphomet | Missing | — | Moderate |  |
| Modron Duodrone | Missing | — | Moderate |  |
| Modron Monodrone | Missing | — | Moderate |  |
| Modron Pentadrone | Missing | — | Moderate |  |
| Modron Quadrone | Missing | — | Moderate |  |
| Modron Tridrone | Missing | — | Moderate |  |
| Myconid Adult | Missing | — | Moderate |  |
| Myconid Sovereign | Missing | — | Moderate |  |
| Myconid Spore Servant | Missing | — | Moderate |  |
| Myconid Sprout | Missing | — | Moderate |  |
| Noble Prodigy | Missing | — | Moderate |  |
| Ogrillon Ogre | Missing | — | Moderate |  |
| Performer | Missing | — | Moderate |  |
| Performer Legend | Missing | — | Moderate |  |
| Performer Maestro | Missing | — | Moderate |  |
| Piercer | Missing | — | Moderate |  |
| Piranha | Missing | — | Moderate |  |
| Pirate Admiral | Missing | — | Moderate |  |
| Pirate Bosun | Missing | — | Moderate |  |
| Pixie Wonderbringer | Missing | — | Moderate |  |
| Priest Acolyte | Missing | — | Moderate |  |
| Primeval Owlbear | Missing | — | Moderate |  |
| Psychic Grey Ooze | Missing | — | Moderate |  |
| Quaggoth Thonot | Missing | — | Moderate |  |
| Questing Knight | Missing | — | Moderate |  |
| Sahuagin Baron | Missing | — | Moderate |  |
| Sahuagin Priest | Missing | — | Moderate |  |
| Sahuagin Warrior | Missing | — | Moderate |  |
| Salamander Fire Snake | Missing | — | Moderate |  |
| Salamander Inferno Master | Missing | — | Moderate |  |
| Satyr Revelmaster | Missing | — | Moderate |  |
| Scout Captain | Missing | — | Moderate |  |
| Shadow Dragon | Missing | `cap.legendary`, `cap.lair` | Moderate |  |
| Shrieker Fungus | Missing | — | Moderate |  |
| Slaad Tadpole | Missing | — | Moderate |  |
| Sphinx of Lore | Missing | `cap.legendary` | Moderate |  |
| Sphinx of Secrets | Missing | — | Moderate |  |
| Sphinx of Valor | Missing | `cap.legendary` | Moderate |  |
| Sphinx of Wonder | Missing | — | Moderate |  |
| Spy Master | Missing | — | Moderate |  |
| Swarm of Lemures | Missing | — | Moderate |  |
| Swarm of Piranhas | Missing | — | Moderate |  |
| Swarm of Venomous Snakes | Missing | — | Moderate |  |
| Thri-kreen Marauder | Missing | — | Moderate |  |
| Tough | Missing | — | Moderate |  |
| Tough Boss | Missing | — | Moderate |  |
| Troll Limb | Missing | — | Moderate |  |
| Ultroloth | Missing | — | Moderate |  |
| Vampire Familiar | Missing | — | Moderate |  |
| Vampire Nightbringer | Missing | — | Moderate |  |
| Vampire Umbral Lord | Missing | `cap.legendary` | Moderate |  |
| Venomous Snake | Missing | — | Moderate |  |
| Violet Fungus Necrohulk | Missing | — | Moderate |  |
| Warrior Commander | Missing | — | Moderate |  |
| Warrior Infantry | Missing | — | Moderate |  |
| Warrior Veteran | Missing | — | Moderate |  |
| Yuan-ti Infiltrator | Missing | — | Moderate |  |

## Priority iconic combatants

Add/adjust names from MM CR appendix. High-value pattern tests beyond current seed exemplars.

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Adult Red Dragon (or 2025 chromatic adult) | Missing | `cap.legendary`, `cap.lair`, `cap.recharge` | Moderate | Lair + breath recharge |
| Young Black Dragon | Missing | `cap.recharge` | Moderate |  |
| Beholder | Missing | `cap.legendary`, eye-ray kit | Hard | May need special multi-ray trait |
| Lich | Missing | `cap.legendary`, `cap.lair` | Moderate |  |
| Vampire | Missing | `cap.legendary` | Moderate |  |
| Troll | Missing | regeneration trait | Moderate | `cap.traits` |
| Owlbear | Missing | — | Moderate |  |
| Gelatinous Cube | Missing | engulf | Moderate | Special movement |
| Mind Flayer | Missing | — | Moderate |  |
| Balor / Pit Fiend | Missing | `cap.legendary` | Moderate |  |
| Ancient dragons (any) | Missing | `cap.legendary`, `cap.lair` | Moderate |  |

## Related

- [[rules-coverage]]
- [[engine-capabilities]]
- [[entities/seed-data]]
- Phase 3 in `todo.md`

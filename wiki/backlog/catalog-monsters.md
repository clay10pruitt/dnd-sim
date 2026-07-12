---
type: backlog
title: Catalog — monsters
description: MM 2025 combat checklist, pattern coverage, seeded exemplars
tags: [backlog, rules-coverage, monsters, mm2025]
updated: 2026-07-12
sources: [todo.md]
---

# Catalog — monsters

Monster Manual **2025** (~500+ stat blocks). Prototype bar = **pattern coverage + exemplars**, not seeding every row.  
Full alphabetical fill: verify against physical MM Appendix B (CR list) — add **names only**.

## Pattern coverage (prototype systems)

Prove each pattern on ≥1 seeded exemplar before calling Phase 5 monster systems done.

| Pattern | Capability | Exemplar target | Status |
|---------|------------|-----------------|--------|
| Multiattack | — (exists) | Most combatants | Done |
| Pack tactics / ally advantage | `cap.traits`, `cap.flanking` | Goblin | Missing |
| Bonus Disengage/Hide | — | Goblin Nimble Escape | Done |
| Monster save action | `cap.monster_save_actions` | Pirate Captain / Mummy Dreadful Glare | Missing |
| Monster reaction | `cap.monster_reactions` | Goblin Boss Redirect; Mummy Whirlwind | Missing |
| Weapon / pact riders | `cap.traits` | Fiend Cultist Pact Axe | Missing |
| Spellcasting monster | — | Cultists, Mummy Lord | Partial |
| Magic Resistance | `cap.traits` | Mummy Lord | Missing |
| Legendary Resistance | `cap.traits` | Mummy Lord | Missing |
| Legendary actions | `cap.legendary` | Mummy Lord | Missing (schema only) |
| Lair actions | `cap.lair` | Dragon / Mummy Lord lair | Missing |
| Recharge ability | `cap.recharge` | Pick dragon breath / similar | Missing |
| Reaction spell | `cap.reaction_spells` | Fiend Cultist Hellish Rebuke | Missing |
| Large/Huge footprint | pathfinding | Giant Crocodile | Partial |

## Currently seeded (`backend/seed.py`)

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Goblin | Partial | `cap.traits`, `cap.flanking` | Nimble Escape Done; Pack Tactics Missing |
| Goblin Boss | Partial | `cap.monster_reactions` | Redirect Attack Missing |
| Pirate | Partial | — | Basic martial |
| Pirate Captain | Partial | `cap.monster_save_actions` | Panache / Charm saves Missing |
| Giant Crocodile | Partial | — | Multiattack |
| Cultist | Partial | — | Spell list |
| Fiend Cultist | Partial | `cap.traits`, `cap.reaction_spells` | Pact Axe + Hellish Rebuke Missing |
| Cultist Hierophant | Partial | — | Higher caster |
| Mummy Lord | Partial | `cap.legendary`, `cap.traits`, `cap.monster_save_actions`, `cap.monster_reactions` | Legendary JSON unused |

## New / renamed highlights (public MM 2025 lists)

Populate remaining book names from the physical CR appendix. Below: commonly cited **new or renamed** 2025 entries (names only).

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Aarakocra Aeromancer | Missing | — | |
| Aarakocra Skirmisher | Missing | — | |
| Aberrant Cultist | Missing | — | |
| Animal Lord | Missing | `cap.legendary` | High CR |
| Animated Broom | Missing | — | |
| Animated Flying Sword | Missing | — | |
| Animated Rug of Smothering | Missing | — | |
| Arch Hag | Missing | `cap.legendary` | |
| Archpriest | Missing | — | |
| Azer Pyromancer | Missing | — | |
| Azer Sentinel | Missing | — | |
| Bandit Crime Lord | Missing | — | |
| Bandit Deceiver | Missing | — | |
| Berserker Commander | Missing | — | |
| Blob of Annihilation | Missing | `cap.legendary`, `cap.lair` | Titan |
| Brazen Gorgon | Missing | — | |
| Bugbear Stalker | Missing | — | |
| Bugbear Warrior | Missing | — | |
| Bullywog Bog Sage | Missing | — | |
| Bullywog Warrior | Missing | — | |
| Centaur Trooper | Missing | — | |
| Centaur Warden | Missing | — | |
| Cockatrice Regent | Missing | — | |
| Colossus | Missing | `cap.legendary` | Titan |
| Cultist Fanatic | Missing | — | Distinct from seed Cultist |
| Cyclops Oracle | Missing | — | |
| Cyclops Sentry | Missing | — | |
| Death Cultist | Missing | — | |
| Death Knight Aspirant | Missing | — | |
| Dire Worg | Missing | — | |
| Dracolich | Missing | `cap.legendary`, `cap.lair` | |
| Elemental Cataclysm | Missing | `cap.legendary` | Titan |
| Elemental Cultist | Missing | — | |
| Empyrean Iota | Missing | — | |
| Faerie Dragon Adult | Missing | — | |
| Faerie Dragon Youth | Missing | — | |
| Gas Spore Fungus | Missing | — | |
| Ghast Gravecaller | Missing | — | |
| Giant Axe Beak | Missing | — | |
| Giant Venomous Snake | Missing | — | |
| Githyanki Dracomancer | Missing | — | |
| Githyanki Knight | Missing | — | |
| Githyanki Warrior | Missing | — | |
| Githzerai Monk | Missing | — | |
| Githzerai Psion | Missing | — | |
| Githzerai Zerth | Missing | — | |
| Gladiator | Missing | — | |
| Gnoll Warrior | Missing | — | |
| Goblin Hexer | Missing | — | |
| Goblin Warrior | Missing | — | MM name vs seed “Goblin” |
| Graveyard Revenant | Missing | — | |
| Grick Ancient | Missing | — | |
| Guard Captain | Missing | — | |
| Gulthias Blight | Missing | — | |
| Half-Dragon | Missing | — | |
| Haunting Revenant | Missing | — | |
| Hobgoblin Captain | Missing | — | |
| Jackalwere | Missing | — | |
| Juvenile Shadow Dragon | Missing | `cap.lair` | |
| Kobold Warrior | Missing | — | |
| Kuo-Toa Monitor | Missing | — | |
| Lacedon Ghoul | Missing | — | |
| Lizardfolk Geomancer | Missing | — | |
| Lizardfolk Sovereign | Missing | — | |
| Manes Vaporspawn | Missing | — | |
| Merfolk Skirmisher | Missing | — | |
| Merfolk Wavemaster | Missing | — | |
| Minotaur of Baphomet | Missing | — | |
| Modron Duodrone | Missing | — | |
| Modron Monodrone | Missing | — | |
| Modron Pentadrone | Missing | — | |
| Modron Quadrone | Missing | — | |
| Modron Tridrone | Missing | — | |
| Myconid Adult | Missing | — | |
| Myconid Sovereign | Missing | — | |
| Myconid Spore Servant | Missing | — | |
| Myconid Sprout | Missing | — | |
| Noble Prodigy | Missing | — | |
| Ogrillon Ogre | Missing | — | |
| Performer | Missing | — | |
| Performer Legend | Missing | — | |
| Performer Maestro | Missing | — | |
| Piercer | Missing | — | |
| Piranha | Missing | — | |
| Pirate Admiral | Missing | — | |
| Pirate Bosun | Missing | — | |
| Pixie Wonderbringer | Missing | — | |
| Priest Acolyte | Missing | — | |
| Primeval Owlbear | Missing | — | |
| Psychic Grey Ooze | Missing | — | |
| Quaggoth Thonot | Missing | — | |
| Questing Knight | Missing | — | |
| Sahuagin Baron | Missing | — | |
| Sahuagin Priest | Missing | — | |
| Sahuagin Warrior | Missing | — | |
| Salamander Fire Snake | Missing | — | |
| Salamander Inferno Master | Missing | — | |
| Satyr Revelmaster | Missing | — | |
| Scout Captain | Missing | — | |
| Shadow Dragon | Missing | `cap.legendary`, `cap.lair` | |
| Shrieker Fungus | Missing | — | |
| Slaad Tadpole | Missing | — | |
| Sphinx of Lore | Missing | `cap.legendary` | |
| Sphinx of Secrets | Missing | — | |
| Sphinx of Valor | Missing | `cap.legendary` | |
| Sphinx of Wonder | Missing | — | |
| Spy Master | Missing | — | |
| Swarm of Lemures | Missing | — | |
| Swarm of Piranhas | Missing | — | |
| Swarm of Venomous Snakes | Missing | — | |
| Thri-kreen Marauder | Missing | — | |
| Tough | Missing | — | |
| Tough Boss | Missing | — | |
| Troll Limb | Missing | — | |
| Ultroloth | Missing | — | |
| Vampire Familiar | Missing | — | |
| Vampire Nightbringer | Missing | — | |
| Vampire Umbral Lord | Missing | `cap.legendary` | |
| Venomous Snake | Missing | — | |
| Violet Fungus Necrohulk | Missing | — | |
| Warrior Commander | Missing | — | |
| Warrior Infantry | Missing | — | |
| Warrior Veteran | Missing | — | |
| Yuan-ti Infiltrator | Missing | — | |

## Iconic returning combatants (seed as needed)

Add/adjust names from MM CR appendix. Priority exemplars for pattern tests:

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Adult Red Dragon (or 2025 chromatic adult) | Missing | `cap.legendary`, `cap.lair`, `cap.recharge` | Lair + breath recharge |
| Young Black Dragon | Missing | `cap.recharge` | |
| Beholder | Missing | `cap.legendary`, eye-ray kit | May need special multi-ray trait |
| Lich | Missing | `cap.legendary`, `cap.lair` | |
| Vampire | Missing | `cap.legendary` | |
| Troll | Missing | regeneration trait | `cap.traits` |
| Owlbear | Missing | — | |
| Gelatinous Cube | Missing | engulf | Special movement |
| Mind Flayer | Missing | — | |
| Balor / Pit Fiend | Missing | `cap.legendary` | |
| Ancient dragons (any) | Missing | `cap.legendary`, `cap.lair` | |

## Related

- [[rules-coverage]]
- [[engine-capabilities]]
- [[entities/seed-data]]
- Phase 3 in `todo.md`

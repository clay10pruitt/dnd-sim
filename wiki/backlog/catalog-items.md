---
type: backlog
title: Catalog — combat magic items
description: DMG 2024 combat-relevant magic items checklist
tags: [backlog, rules-coverage, items, dmg2024]
updated: 2026-07-12
sources: [todo.md]
---

# Catalog — combat magic items

DMG 2024 items that change a fight (weapons, armor, potions, combat wondrous). Exploration-only loot → `OOS`.  
Names only. Verify full DMG magic-item chapter against the physical book when seeding.

**Blocked on:** `cap.magic_items` (and often `cap.computed_ac`, `cap.weapon_riders`, `cap.traits`).

## Systems checklist

| Concern | Status | Notes |
|---------|--------|-------|
| Item table / seed rows | Missing | No Item ORM; equipment JSON cosmetic |
| +N attack/damage/AC | Missing | |
| Charges / daily uses | Missing | |
| Attunement flag | Missing | Sim can treat as boolean gate |
| On-hit / on-damaged riders | Missing | Share `cap.traits` / `cap.weapon_riders` |
| Consumables (potions, oils) | Missing | BA/action to drink |

## Weapons (representative)

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| +1 Weapon | Missing | `cap.magic_items` | Generic bonus |
| +2 Weapon | Missing | `cap.magic_items` | |
| +3 Weapon | Missing | `cap.magic_items` | |
| Flame Tongue | Missing | `cap.magic_items`, `cap.weapon_riders` | |
| Frost Brand | Missing | `cap.magic_items` | |
| Giant Slayer | Missing | `cap.magic_items` | |
| Holy Avenger | Missing | `cap.magic_items` | |
| Javelin of Lightning | Missing | `cap.magic_items` | |
| Dagger of Venom | Missing | `cap.magic_items` | |
| Sun Blade | Missing | `cap.magic_items` | |
| Vicious Weapon | Missing | `cap.magic_items` | |
| Weapon of Warning | Missing | `cap.magic_items` | Initiative |
| Nine Lives Stealer | Missing | `cap.magic_items` | |
| Defender | Missing | `cap.magic_items` | |
| Luck Blade | Missing | `cap.magic_items` | May Exception wishes |

## Armor & shields

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| +1 Armor | Missing | `cap.magic_items`, `cap.computed_ac` | |
| +2 Armor | Missing | `cap.magic_items`, `cap.computed_ac` | |
| +3 Armor | Missing | `cap.magic_items`, `cap.computed_ac` | |
| +1 Shield | Missing | `cap.magic_items` | |
| +2 Shield | Missing | `cap.magic_items` | |
| +3 Shield | Missing | `cap.magic_items` | |
| Armor of Resistance | Missing | `cap.magic_items`, `cap.damage_modifiers` | |
| Arrow-Catching Shield | Missing | `cap.magic_items`, reaction | |
| Shield of Missile Attraction | Missing | `cap.magic_items` | |
| Animated Shield | Missing | `cap.magic_items` | |
| Mithral Armor | Missing | `cap.magic_items` | Stealth/weight |
| Adamantine Armor | Missing | `cap.magic_items` | Crit immunity |

## Potions & consumables (combat)

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Potion of Healing | Missing | `cap.magic_items` | |
| Potion of Greater Healing | Missing | `cap.magic_items` | |
| Potion of Superior Healing | Missing | `cap.magic_items` | |
| Potion of Supreme Healing | Missing | `cap.magic_items` | |
| Potion of Fire Breath | Missing | `cap.magic_items` | |
| Potion of Giant Strength (any) | Missing | `cap.magic_items` | |
| Potion of Heroism | Missing | `cap.magic_items` | |
| Potion of Invisibility | Missing | `cap.magic_items` | |
| Potion of Speed | Missing | `cap.magic_items`, `cap.economy_transformers` | |
| Potion of Flying | Missing | `cap.magic_items` | |
| Oil of Sharpness | Missing | `cap.magic_items` | |
| Bead of Force | Missing | `cap.magic_items` | |

## Wondrous / rings / rods (combat)

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Cloak of Protection | Missing | `cap.magic_items` | |
| Cloak of Displacement | Missing | `cap.magic_items` | |
| Ring of Protection | Missing | `cap.magic_items` | |
| Ring of Resistance | Missing | `cap.magic_items` | |
| Ring of Free Action | Missing | `cap.magic_items` | |
| Amulet of Health | Missing | `cap.magic_items` | |
| Belt of Giant Strength | Missing | `cap.magic_items` | |
| Boots of Speed | Missing | `cap.magic_items` | |
| Bracers of Defense | Missing | `cap.magic_items` | |
| Brooch of Shielding | Missing | `cap.magic_items` | Magic Missile resist |
| Cape of the Mountebank | OOS | — | Exploration escape |
| Dimensional Shackles | Missing | `cap.magic_items` | |
| Dust of Disappearance | Missing | `cap.magic_items` | |
| Figurine of Wondrous Power (combat summon) | Missing | `cap.summons`, `cap.magic_items` | |
| Gauntlets of Ogre Power | Missing | `cap.magic_items` | |
| Gloves of Missile Snaring | Missing | `cap.magic_items` | |
| Hat of Disguise | OOS | — | |
| Headband of Intellect | Missing | `cap.magic_items` | |
| Helm of Telepathy | OOS | — | |
| Ioun Stone (combat variants) | Missing | `cap.magic_items` | |
| Necklace of Fireballs | Missing | `cap.magic_items` | |
| Pearl of Power | Missing | `cap.magic_items` | Spell slot restore |
| Periapt of Wound Closure | Missing | `cap.magic_items` | |
| Ring of Spell Storing | Missing | `cap.magic_items`, spells | |
| Ring of the Ram | Missing | `cap.magic_items` | |
| Robe of the Archmagi | Missing | `cap.magic_items` | |
| Rod of Absorption | Missing | `cap.magic_items`, `cap.reaction_spells` | |
| Staff of Fire / Frost / Power / the Magi | Missing | `cap.magic_items` | Charge casting |
| Wand of Fireballs | Missing | `cap.magic_items` | |
| Wand of Lightning Bolts | Missing | `cap.magic_items` | |
| Wand of Magic Missiles | Missing | `cap.magic_items` | |
| Wand of the War Mage | Missing | `cap.magic_items` | |
| Winged Boots | Missing | `cap.magic_items` | |
| Wings of Flying | Missing | `cap.magic_items` | |

## Prototype seeding bar

After `cap.magic_items` works, seed a **representative set** (not the whole DMG):

1. +1 Weapon, +1 Armor or Shield  
2. Potion of Healing (+1 greater)  
3. One rider weapon (Flame Tongue or similar)  
4. One defensive wondrous (Cloak/Ring of Protection)  
5. One charge wand  

Remaining rows stay `Missing` as explicit content backlog.

## Related

- [[rules-coverage]]
- [[engine-capabilities]]
- `todo.md` Phase 5.12–5.13

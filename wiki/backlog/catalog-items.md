---
type: backlog
title: Catalog — combat magic items
description: DMG 2024 combat-relevant magic items checklist
tags: [backlog, rules-coverage, items, dmg2024]
updated: 2026-07-14
sources: [todo.md]
---

# Catalog — combat magic items

DMG 2024 items that change a fight (weapons, armor, potions, combat wondrous). Exploration-only loot → `OOS`.  
Names only. Verify full DMG magic-item chapter against the physical book when adding rows.  
**Status** is the implementation signal; most rows are **Easy** once `cap.magic_items` ships — see **Feasibility** in [[rules-coverage]].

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

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| +1 Weapon | Missing | `cap.magic_items` | Easy | Generic bonus |
| +2 Weapon | Missing | `cap.magic_items` | Easy |  |
| +3 Weapon | Missing | `cap.magic_items` | Easy |  |
| Flame Tongue | Missing | `cap.magic_items`, `cap.weapon_riders` | Moderate |  |
| Frost Brand | Missing | `cap.magic_items` | Easy |  |
| Giant Slayer | Missing | `cap.magic_items` | Easy |  |
| Holy Avenger | Missing | `cap.magic_items` | Easy |  |
| Javelin of Lightning | Missing | `cap.magic_items` | Easy |  |
| Dagger of Venom | Missing | `cap.magic_items` | Easy |  |
| Sun Blade | Missing | `cap.magic_items` | Easy |  |
| Vicious Weapon | Missing | `cap.magic_items` | Easy |  |
| Weapon of Warning | Missing | `cap.magic_items` | Easy | Initiative |
| Nine Lives Stealer | Missing | `cap.magic_items` | Easy |  |
| Defender | Missing | `cap.magic_items` | Easy |  |
| Luck Blade | Missing | `cap.magic_items` | Impossible | Wish clause unimplementable; may Exception |

## Armor & shields

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| +1 Armor | Missing | `cap.magic_items`, `cap.computed_ac` | Moderate |  |
| +2 Armor | Missing | `cap.magic_items`, `cap.computed_ac` | Moderate |  |
| +3 Armor | Missing | `cap.magic_items`, `cap.computed_ac` | Moderate |  |
| +1 Shield | Missing | `cap.magic_items` | Easy |  |
| +2 Shield | Missing | `cap.magic_items` | Easy |  |
| +3 Shield | Missing | `cap.magic_items` | Easy |  |
| Armor of Resistance | Missing | `cap.magic_items`, `cap.damage_modifiers` | Moderate |  |
| Arrow-Catching Shield | Missing | `cap.magic_items`, reaction | Easy |  |
| Shield of Missile Attraction | Missing | `cap.magic_items` | Easy |  |
| Animated Shield | Missing | `cap.magic_items` | Easy |  |
| Mithral Armor | Missing | `cap.magic_items` | Easy | Stealth/weight |
| Adamantine Armor | Missing | `cap.magic_items` | Easy | Crit immunity |

## Potions & consumables (combat)

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Potion of Healing | Missing | `cap.magic_items` | Easy |  |
| Potion of Greater Healing | Missing | `cap.magic_items` | Easy |  |
| Potion of Superior Healing | Missing | `cap.magic_items` | Easy |  |
| Potion of Supreme Healing | Missing | `cap.magic_items` | Easy |  |
| Potion of Fire Breath | Missing | `cap.magic_items` | Easy |  |
| Potion of Giant Strength (any) | Missing | `cap.magic_items` | Easy |  |
| Potion of Heroism | Missing | `cap.magic_items` | Easy |  |
| Potion of Invisibility | Missing | `cap.magic_items` | Easy |  |
| Potion of Speed | Missing | `cap.magic_items`, `cap.economy_transformers` | Moderate |  |
| Potion of Flying | Missing | `cap.magic_items` | Easy |  |
| Oil of Sharpness | Missing | `cap.magic_items` | Easy |  |
| Bead of Force | Missing | `cap.magic_items` | Easy |  |

## Wondrous / rings / rods (combat)

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Cloak of Protection | Missing | `cap.magic_items` | Easy |  |
| Cloak of Displacement | Missing | `cap.magic_items` | Easy |  |
| Ring of Protection | Missing | `cap.magic_items` | Easy |  |
| Ring of Resistance | Missing | `cap.magic_items` | Easy |  |
| Ring of Free Action | Missing | `cap.magic_items` | Easy |  |
| Amulet of Health | Missing | `cap.magic_items` | Easy |  |
| Belt of Giant Strength | Missing | `cap.magic_items` | Easy |  |
| Boots of Speed | Missing | `cap.magic_items` | Easy |  |
| Bracers of Defense | Missing | `cap.magic_items` | Easy |  |
| Brooch of Shielding | Missing | `cap.magic_items` | Easy | Magic Missile resist |
| Cape of the Mountebank | OOS | — | — | Exploration escape |
| Dimensional Shackles | Missing | `cap.magic_items` | Easy |  |
| Dust of Disappearance | Missing | `cap.magic_items` | Easy |  |
| Figurine of Wondrous Power (combat summon) | Missing | `cap.summons`, `cap.magic_items` | Moderate |  |
| Gauntlets of Ogre Power | Missing | `cap.magic_items` | Easy |  |
| Gloves of Missile Snaring | Missing | `cap.magic_items` | Easy |  |
| Hat of Disguise | Missing | `cap.magic_items`, `cap.dynamic_hostility` | Hard | Same bounded path as Disguise Self |
| Headband of Intellect | Missing | `cap.magic_items` | Easy |  |
| Helm of Telepathy | OOS | — | — |  |
| Ioun Stone (combat variants) | Missing | `cap.magic_items` | Easy |  |
| Necklace of Fireballs | Missing | `cap.magic_items` | Easy |  |
| Pearl of Power | Missing | `cap.magic_items` | Easy | Spell slot restore |
| Periapt of Wound Closure | Missing | `cap.magic_items` | Easy |  |
| Ring of Spell Storing | Missing | `cap.magic_items`, spells | Easy |  |
| Ring of the Ram | Missing | `cap.magic_items` | Easy |  |
| Robe of the Archmagi | Missing | `cap.magic_items` | Easy |  |
| Rod of Absorption | Missing | `cap.magic_items`, `cap.reaction_spells` | Moderate |  |
| Staff of Fire / Frost / Power / the Magi | Missing | `cap.magic_items` | Easy | Charge casting |
| Wand of Fireballs | Missing | `cap.magic_items` | Easy |  |
| Wand of Lightning Bolts | Missing | `cap.magic_items` | Easy |  |
| Wand of Magic Missiles | Missing | `cap.magic_items` | Easy |  |
| Wand of the War Mage | Missing | `cap.magic_items` | Easy |  |
| Winged Boots | Missing | `cap.magic_items` | Easy |  |
| Wings of Flying | Missing | `cap.magic_items` | Easy |  |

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

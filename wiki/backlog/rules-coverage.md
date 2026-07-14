---
type: backlog
title: Rules coverage hub
description: PHB 2024 / DMG 2024 / MM 2025 combat inventory index
tags: [backlog, rules-coverage, phb2024, dmg2024, mm2025]
updated: 2026-07-14
sources: [todo.md]
---

# Rules coverage hub

Full **combat-relevant** inventory for finishing the 5e 2024 ruleset in this simulator. Primary roadmap stays lean in [`todo.md`](../../todo.md) (Phase 5). Open **this hub + one catalog** when doing Phase 5 / catalogue work — do not load every catalog by default.

## Scope

| In | Out |
|----|-----|
| PHB 2024 combat rules, classes/subclasses, combat spells, weapon masteries, fighting styles, combat feats | Social / exploration / downtime simulation |
| DMG 2024 combat magic items / consumables that change a fight | Pure exploration loot, shopping sim |
| MM 2025 stat blocks as combat opponents (traits, legendary, lair, etc.) | Non-combat lore-only content |
| Names + status + required engine capability IDs | Copied rule text from the books |

**Books:** Player’s Handbook 2024 · Dungeon Master’s Guide 2024 · Monster Manual 2025.  
**Not in scope for these catalogs (unless later expanded):** Artificer, non-PHB subclasses, older splatbooks.

## Pages

| Page | Role |
|------|------|
| [[engine-capabilities]] | Systems to build; cap-level feasibility summary |
| [[catalog-classes]] | 12 classes × 4 subclasses + chassis features |
| [[catalog-spells]] | Combat spells by level (flat; Status is the signal) |
| [[catalog-features-feats]] | Weapon masteries, fighting styles, combat feats, shared features |
| [[catalog-actions]] | PHB 2024 standard actions (Study, Search, Utilize, …) |
| [[catalog-conditions]] | Conditions + exhaustion |
| [[catalog-monsters]] | MM 2025 checklist + pattern coverage |
| [[catalog-items]] | DMG combat magic items |
| [[open-priorities]] | What’s next (compiled from `todo.md`) |

## Status vocabulary

Use the same tokens everywhere:

| Status | Meaning |
|--------|---------|
| `Done` | Engine-honest for combat (may be in seed for smoke tests) |
| `Partial` | Half-wired or missing a listed capability; still lies or incomplete |
| `Stub` | Metadata / special-effect type with no (or xfail) engine path |
| `Missing` | Not implemented; blocked on listed capability IDs |
| `Exception` | Explicit documented simplification / skip |
| `OOS` | Out of scope (non-combat) |

Catalogs are **flat by domain/level** — no “Seeded” vs “Not seeded” sections. Optional “in seed” in Notes for smoke-test coverage only.

## Feasibility vocabulary

Rank how hard a row is to implement **with the current architecture**, not how much PHB text exists. **List the name even when feasibility is Impossible** — never omit a PHB/DMG/MM entry because it is hard or social.

| Feasibility | Meaning |
|-------------|---------|
| **Easy** | Blocked only on one or more **planned** `cap.*` rows with a clear hook; mostly data + wiring once the cap ships. Finishing a `Partial` row with a known gap is usually Easy. |
| **Moderate** | Multiple caps, terrain/zone edge cases, nested timing, or bespoke rules that still fit the batch combat model. |
| **Hard** | Needs a design spike, but a bounded combat-honest approximation is plausible (e.g. Time Stop as extra turns). |
| **Impossible** | No faithful path **and** no agreed bounded combat redesign. Prefer documenting a redesign (Hard/Moderate + Exception notes) over leaving forever-Impossible when a sim-honest approximation exists. |

**Heuristic:** narrow planned `cap.*` → **Easy**. Broad kits (`cap.subclass_kits`, `cap.summons`, …) → **Moderate**. Designable-but-hairy → **Hard**. Open-ended “whatever the caster describes” with **no** option-list redesign → **Impossible**. Bounded redesigns (disguise via hostility, illusion decoys, Polymorph subsets, Wish replicate) → **Hard/Moderate**, not Impossible.

**Status vs Feasibility:** `OOS` means product scope (not a combat goal for the prototype). `Impossible` means architecture cannot implement it honestly **yet** — reclassify when a `cap.*` path lands. Lighting utilities (Light, Dancing Lights) stay `OOS` for the prototype but are **Hard** + `cap.map_environment` — post-prototype **P6**. Charm / disguise / illusions above are combat-in-scope once their caps ship.

Catalog tables use columns: **Name | Status | Needs | Feasibility | Notes** (monsters pattern table: **Pattern | Capability | Feasibility | Exemplar | Status**).

## How to update when implementing

1. Flip the **capability** row in [[engine-capabilities]] when the system ships.
2. Flip matching rows in the **one** catalog you touched (`Done` / `Partial` / `Exception`).
3. Check off the Phase 5 milestone in `todo.md` when the capability exit is met.
4. Refresh [[open-priorities]] if `todo.md` changed; append `wiki/log.md`.

## Prototype coverage bar

Phase 5 **systems** exit when every row in [[engine-capabilities]] is `Done` or `Exception`.

Content exit (still prototype) when:

- Every PHB **class** has ≥1 combat-capable build in seed (subclass depth may lag).
- Combat-relevant **PHB spells** are `Done`, `Exception`, or `OOS` — no silent stubs.
- **MM:** pattern coverage proven on exemplars (see [[catalog-monsters]]); remaining name rows may stay `Missing` as explicit content backlog.
- **DMG items:** item systems work; representative set in seed; rest stay checklist rows.

## Related

- `todo.md` Phase 5
- [[concepts/spell-system]]
- [[concepts/action-economy]]
- [[synthesis]]

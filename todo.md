# D&D Combat Simulator — Todo

Ordered product roadmap. Do work **top to bottom** — each phase makes seeded fights more honest before adding breadth.

**Agents:** `.cursor/rules/dnd-sim.mdc` (ops) · **`wiki/index.md`** (architecture) · this file (what to build next).

**Last revised:** Jul 2026 (codebase audit + roadmap rewrite). Detailed spell/action inventories live in the wiki, not here.

---

## Product goal

A browser D&D 5E combat simulator where seeded AI-vs-AI fights feel fair and readable: creatures use the abilities on their sheets, damage types matter, control spells stick (and can be shaken off), and the replay UI makes the fight easy to trust.

Prototype CRUD + batch combat + replay already work. Remaining work is **depth and honesty**, not greenfield features.

---

## Already solid (do not re-litigate)

| Area | Status |
|------|--------|
| Creatures / maps / encounters CRUD | Done |
| Seeded batch combat + round/turn replay | Done |
| Death saves (PCs), OA, Shield, Uncanny Dodge, Deflect | Done |
| Action hierarchy + Simple/Tactical AI | Done |
| 75-spell catalogue, AoE, zones, concentration | Done (stubs remain — see Phase 1–2) |
| Conditions registry (attack rolls, turn-skip, movement gates) | Done (Slow cap + repeat saves open) |
| Resource-pool class features + AI usage | Done (Metamagic / Wild Shape etc. out of scope) |
| P0 correctness bugs (slots, healing, Dodge clear, …) | Fixed |

Architecture detail → `wiki/synthesis.md`, `wiki/concepts/`.

---

## Roadmap

### Phase 1 — Correctness (seeded fights lie today)

Wire mechanics that **already exist in seed data or fields** but are ignored by the engine. Tier II–IV encounters are wrong without these.

- [ ] **1.1 Damage resist / immunity / vulnerability on all damage paths**  
  `apply_damage_modifiers` only runs on weapon attacks today. Apply it in spell `_deal_damage`, zone ticks, OA, and bonus damage. Unblocks Mummy Lord fire vuln / necrotic immunity.

- [ ] **1.2 Monster save actions**  
  Resolve stat-block actions with `save_dc` + `save_ability` (not attack rolls). Wire Pirate Panache / Captain's Charm (`charmed`) and Mummy Dreadful Glare (`paralyzed`). AI must select these (today it filters to `attack_bonus` / `damage_dice` only).

- [ ] **1.3 High-frequency spell stubs** (closes most of the 12 xfails)  
  - Magic Missile (`auto_hit`)  
  - Eldritch Blast / Scorching Ray (`multi_ray`)  
  - Thunderwave (`push`)  
  - Misty Step (`teleport`)  
  - Sleep (`sleep_hp_pool`) + Fog Cloud (`heavily_obscured` on utility AoE path)

- [ ] **1.4 Wire stored debuff effects that already cast**  
  `speed_reduction_ft`, `prevent_healing`, `disadvantage_on_next_attack`, `disadvantage_on_str_attacks`, `save_penalty_die`, `attack_penalty_die`, `bestow_curse` — read them in roll/heal/speed paths (Ray of Frost, Chill Touch, Vicious Mockery, Mind Sliver, …).

**Exit criteria:** Tier II–IV runs respect damage types and save-based monster actions; Magic Missile / EB / Thunderwave / Misty Step / Sleep behave; xfail count drops sharply.

---

### Phase 2 — Control depth

Make control spells and reactions play correctly across a fight, not just on cast.

- [ ] **2.1 End-of-turn repeat saves** for concentration control (Hold Person, Web, etc.) — not concentration-break-only removal.

- [ ] **2.2 Slow 1-action cap** — attack **or** spell per turn (registry has speed/save fields; action economy gap remains).

- [ ] **2.3 Registry gaps for banished / confused / cursed / heavily_obscured** — either full `ConditionDef` or stop applying orphan strings.

- [ ] **2.4 Hellish Rebuke** — seeded on Fiend Cultist; reaction loop exists (OA/Shield path). Wire before broader reaction catalogue.

- [ ] **2.5 Dominate Person** — keep target on caster's team for the duration (not per-turn team swap); target fights for caster.

**Exit criteria:** Control lasts until save/break; Slow and Dominate feel correct; Cultist Rebuke fires.

---

### Phase 3 — Encounter identity

Give each tiered encounter the signature abilities on its roster.

- [ ] **3.1 Pack Tactics + flanking attack advantage** — TacticalAI already moves for flanks; grant advantage on attack rolls when adjacent ally threatens the target. Goblin Pack Tactics uses the same adjacency idea.

- [ ] **3.2 Goblin Boss Redirect Attack** — reaction when boss is hit.

- [ ] **3.3 Fiend Cultist Pact Axe fire rider** — extra fire dice on hit (seeded as slashing-only today).

- [ ] **3.4 Legendary actions (Mummy Lord minimal loop)** — Dread Command / Glare / Necrotic Strike between turns. Legendary Resistance optional follow-up.

- [ ] **3.5 Magic Resistance** — advantage on saves vs spells (Mummy Lord trait).

- [ ] **3.6 Weapon max-range enforcement** — reject / disadvantage attacks beyond `range_normal` / `range_long` (AI already reads range for positioning).

**Exit criteria:** Watching Tier I–IV, the signature monster abilities actually change outcomes.

---

### Phase 4 — Trustworthy UX

Frontend work that makes the sim feel finished, not deeper 5E rules.

- [ ] **4.1 Shortbow preset bug** — `PCSheet.tsx` uses `properties: 'ranged'` string; engine expects `ranged: true`. Normalize on save.

- [ ] **4.2 Weapon floating labels** — show `NdS + mod = total` (spell labels already richer; attack events already carry the numbers).

- [ ] **4.3 Run history** — use existing `getRunsForEncounter`; pass `initialRunId` into CombatView; list prior seeds/difficulties from the encounter page.

- [ ] **4.4 Encounter placement validation** — no overlap, no blocked cells; optional drag-to-reposition.

- [ ] **4.5 Map editor basics** — single-click 1×1 objects; move/resize existing objects.

- [ ] **4.6 Bonus-action / feature canvas feedback** — at least a clear log highlight or short token flash (full animations optional).

**Exit criteria:** Users can resume a run, place creatures safely, and read weapon damage without opening the log.

---

### Phase 5 — Engine polish (after 1–4)

- [ ] **5.1 Combat event logging review** — emit order, replay contract, concentration/zone consistency (do this before large new spell work).

- [ ] **5.2 Remaining special-effect stubs** — Witch Bolt, Chain Lightning, Harm max-HP, Irresistible Dance, Disintegrate, Sunbeam refire, Wall of Ice `wall_barrier`.

- [ ] **5.3 Pathfinding** — clogged hallways (Castle Gate), ally squeeze/wait, A* guide edge cases, wire `strict_diagonals` from map model if needed.

- [ ] **5.4 Stalemate handling** — replace silent 100-round cap with draw / stalemate detection + clear UI.

- [ ] **5.5 Bardic Inspiration consumption** — dice are granted onto allies but never spent on rolls/saves.

- [ ] **5.6 AI tactical trade-offs** — accept self/ally AoE when net EV is positive; skip Disengage when action is worth more; tank for concentration. (Deferred until fights are honest.)

**Exit criteria:** Fewer artificial stalemates; remaining xfails closed or explicitly wontfix; pathfinding acceptable on seeded maps.

---

### Phase 6 — Hardening & post-prototype

- [ ] **6.1** `CombatRunner.execute()` integration test against a seeded encounter  
- [ ] **6.2** FastAPI `TestClient` for CRUD + run creation  
- [ ] **6.3** Raise pytest coverage threshold above 0  
- [ ] **6.4** README: limitations, `run_sim.py`, `seed.py --reset`, architecture pointer to wiki  
- [ ] **6.5** Docker + PostgreSQL; Alembic baseline; background worker for long runs  
- [ ] **6.6** Optional: Vitest component tests, Playwright E2E, deploy/CD  

---

## Explicitly out of scope

Do not start these unless the product goal changes.

| Item | Why |
|------|-----|
| Feats & Fighting Styles (except incidental TWF) | Not on roadmap |
| Full 2024 PHB spell catalogue (summons, Hex, smites, utility lists, …) | Architecture first; catalogue later |
| Haste / Polymorph / Wild Shape / Metamagic / Mystic Arcanum | Large subsystem or out of scope |
| Manual / human-in-the-loop AI | Removed |
| Separate Full5e AI mode / 4-tier difficulty | Collapsed to Simple/Tactical |
| Inspiration / exhaustion as full subsystems | Stored; unused — leave until needed |
| Counterspell / Absorb Elements / Fire Shield catalogue | After Hellish Rebuke proves reaction spells |
| Creature Strategies config UI | After Phase 5 AI trade-offs |

Excluded class-feature table (Danger Sense, Jack of All Trades, auras, …) → historical detail in git history / wiki if needed; not blocking the roadmap above.

---

## Suggested next PR

**Start at Phase 1.1** (damage modifiers on all paths) — small, testable, immediately fixes Tier IV honesty. Then 1.2 (monster saves) so Pirate/Mummy actions work as written.

---

## Completed (pointer)

Historical completed work (PRs #1–#44, P0/P1, conditions steps 1–2, spell architecture, action hierarchy, resource features, replay polish) lives in git history. Do not expand this file with archives — keep the roadmap above current.

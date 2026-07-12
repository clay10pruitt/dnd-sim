# D&D Combat Simulator — Todo

Ordered product roadmap. Do work **top to bottom**.

**Agents:** `.cursor/rules/dnd-sim.mdc` (ops) · **`wiki/index.md`** (architecture) · this file (what to build next).

**Last revised:** Jul 2026 (prototype = full combat locally; infra after).

---

## Product goal

Build a **D&D 5e (2024) combat simulator**: seeded AI-vs-AI fights that follow 2024 combat rules as faithfully as practical.

| In scope | Out of scope |
|----------|--------------|
| Combat rounds, initiative, attacks, saves, battle spells, conditions, reactions, legendary actions, combat class features / feats / styles | Social interaction, exploration, downtime, shopping, NPC dialogue |
| Summons, Wild Shape *as combat forms*, metamagic, smites, etc. | Pure non-combat utility unless it has a clear combat effect |
| Simplifications when they **streamline development** — document the exception, close later | House rules presented as official 5e without a label |

**Fidelity rule:** default to 2024 combat rules. Exceptions OK when full fidelity would block progress — note them in PRs / wiki.

### Prototype vs post-prototype

| Stage | Means |
|-------|--------|
| **Prototype** | Fully featured **combat** app running **locally** (SQLite + Vite + uvicorn). All combat rules work; UX is usable. |
| **Post-prototype** | Containerization, PostgreSQL, background workers, deploy/CD — **after** local combat is complete. |

Do **not** start Docker/Postgres/deploy while combat coverage is still thin.

---

## Already solid (do not re-litigate)

| Area | Status |
|------|--------|
| Creatures / maps / encounters CRUD | Done |
| Seeded batch combat + round/turn replay | Done |
| Death saves (PCs), OA, Shield, Uncanny Dodge, Deflect | Done |
| Action hierarchy + Simple/Tactical AI | Done |
| ~75 combat spells, AoE, zones, concentration | Done (stubs remain — Phases 1–2, 4) |
| Conditions registry (attack rolls, turn-skip, movement) | Done (Slow cap + repeat saves open) |
| Many resource-pool class features + AI usage | Done (more still ahead — Phase 5) |
| P0 correctness bugs | Fixed |

Architecture → `wiki/synthesis.md`, `wiki/concepts/`.

---

## Prototype roadmap (full combat, local)

### Phase 1 — Correctness (seeded fights lie today)

Wire mechanics that **already exist in seed data or fields** but are ignored by the engine.

- [x] **1.1 Damage resist / immunity / vulnerability on all damage paths**  
  Apply `apply_damage_modifiers` in spell `_deal_damage`, zone ticks, OA, and bonus damage (not only weapon attacks).

- [ ] **1.2 Monster save actions**  
  Resolve `save_dc` + `save_ability` (Pirate Panache / Captain's Charm, Mummy Dreadful Glare). AI must select these.

- [ ] **1.3 High-frequency spell stubs**  
  Magic Missile (`auto_hit`) **done**; remaining: Eldritch Blast / Scorching Ray (`multi_ray`), Thunderwave (`push`), Misty Step (`teleport`), Sleep (`sleep_hp_pool`) + Fog Cloud (`heavily_obscured`).

- [ ] **1.4 Wire stored debuff effects that already cast**  
  `speed_reduction_ft`, `prevent_healing`, `disadvantage_on_next_attack`, `disadvantage_on_str_attacks`, `save_penalty_die`, `attack_penalty_die`, `bestow_curse`.

**Exit:** Tier II–IV respect damage types and save-based monster actions; common stubs work; xfail count drops sharply.

---

### Phase 2 — Control depth

- [ ] **2.1 End-of-turn repeat saves** for concentration control (Hold Person, Web, …).
- [ ] **2.2 Slow 1-action cap** — attack **or** spell per turn.
- [ ] **2.3 Registry gaps** — `banished` / `confused` / `cursed` / `heavily_obscured`.
- [ ] **2.4 Hellish Rebuke** — seeded; reaction loop exists.
- [ ] **2.5 Dominate Person** — fight for caster for full duration.

**Exit:** Control lasts until save/break; Slow and Dominate feel correct; Cultist Rebuke fires.

---

### Phase 3 — Encounter identity

- [ ] **3.1 Pack Tactics + flanking attack advantage**
- [ ] **3.2 Goblin Boss Redirect Attack**
- [ ] **3.3 Fiend Cultist Pact Axe fire rider**
- [ ] **3.4 Legendary actions** (Mummy Lord loop) + Legendary Resistance
- [ ] **3.5 Magic Resistance** on spell saves
- [ ] **3.6 Weapon max-range enforcement**

**Exit:** Tier I–IV signature abilities change outcomes.

---

### Phase 4 — Engine polish (combat foundation)

Do this before large catalogue expansion.

- [ ] **4.1 Combat event logging review** — emit order, replay contract, concentration/zone consistency.
- [ ] **4.2 Remaining special-effect stubs** — Witch Bolt, Chain Lightning, Harm max-HP, Irresistible Dance, Disintegrate, Sunbeam refire, Wall of Ice `wall_barrier`.
- [ ] **4.3 Pathfinding** — clogged hallways, ally squeeze/wait, A* guide edges, `strict_diagonals` if needed.
- [ ] **4.4 Stalemate handling** — replace silent 100-round cap with draw detection + clear UI.
- [ ] **4.5 Bardic Inspiration consumption** on rolls/saves.
- [ ] **4.6 AI tactical trade-offs** — self/ally AoE when EV-positive; skip Disengage when worth it; tank for concentration.

**Exit:** No silent stub xfails without a documented exception; pathfinding OK on seeded maps; fewer artificial stalemates.

---

### Phase 5 — Full 2024 combat coverage (prototype core)

**This is still prototype work.** Goal: a typical combat encounter can be modeled without “descriptive only” sheet text. Document temporary exceptions; prefer closing them before calling the prototype done.

**Spells & reactions**

- [ ] **5.1** Reaction spells: Counterspell, Absorb Elements, Fire Shield (after 2.4)
- [ ] **5.2** Weapon-rider / mark spells: Hex, smites, Booming/Green-Flame Blade, True Strike, Divine Favor, Magic Weapon, Hunter’s Mark polish, …
- [ ] **5.3** Action-economy transformers: Haste, Blink, Far Step, Mirror Image, Enlarge/Reduce, …
- [ ] **5.4** Summons / combat transforms: Conjure *, Animate Dead, Find Familiar (combat pet), Polymorph / Wild Shape **combat forms**
- [ ] **5.5** Seed remaining **combat-relevant** 2024 PHB spells (skip pure social/exploration)

**Class features, feats, styles**

- [ ] **5.6** Remaining combat class features (Metamagic + sorcery points, Mystic Arcanum, Aura of Protection/Courage, …)
- [ ] **5.7** Fighting Styles beyond incidental TWF (Dueling, Archery, Protection, …)
- [ ] **5.8** Combat-relevant feats (attack / AC / saves / reactions in a fight)

**Monsters & AI**

- [ ] **5.9** Full legendary / lair patterns as needed for higher-CR fights
- [ ] **5.10** Creature Strategies / AI resource knobs (after 4.6)

**Exit:** Combat sheets match engine for seeded + typical 2024 encounters; remaining gaps are an explicit exception list, not silent stubs.

---

### Phase 6 — Local UX (fully featured on your machine)

- [ ] **6.1 Shortbow preset bug** — normalize `ranged: true` on save.
- [ ] **6.2 Weapon floating labels** — `NdS + mod = total`.
- [ ] **6.3 Run history** — `getRunsForEncounter` + `initialRunId`.
- [ ] **6.4 Encounter placement validation** — no overlap / blocked cells; drag reposition.
- [ ] **6.5 Map editor basics** — single-click 1×1; move/resize objects.
- [ ] **6.6 Bonus-action / feature canvas feedback**

**Exit:** You can author encounters and read fights locally without fighting the UI.

---

### Phase 7 — Local quality (still prototype)

Keep the local stack (SQLite, `seed.py --reset`, uvicorn, Vite). No Docker yet.

- [ ] **7.1** `CombatRunner.execute()` integration test against a seeded encounter
- [ ] **7.2** FastAPI `TestClient` for CRUD + run creation
- [ ] **7.3** Raise pytest coverage threshold above 0
- [ ] **7.4** README: how to run locally, limitations, documented rule exceptions, wiki pointer
- [ ] **7.5** Optional: Vitest component tests, Playwright smoke against local servers

**Prototype done when:** Phases 1–7 exit criteria met — full combat + usable local UX + basic test/docs confidence.

---

## Post-prototype (after local combat is complete)

Do **not** prioritize these until the prototype exit above is true.

- [ ] **P1** Docker + docker-compose  
- [ ] **P2** PostgreSQL (`DATABASE_URL` swap)  
- [ ] **P3** Alembic baseline suitable for production (less `create_all` / full-reset reliance)  
- [ ] **P4** Background task queue for long runs  
- [ ] **P5** Deploy / CD / hosting  

---

## Explicitly out of scope

| Item | Why |
|------|-----|
| Social / exploration / downtime simulation | Battle simulator only |
| Pure non-combat spells/features | Same |
| Manual / human-in-the-loop AI | Removed |
| Separate Full5e AI mode / 4-tier difficulty UI | Simple (1) / Tactical (2) only |
| Unlabeled house rules as “official 5e” | Violates fidelity rule |
| Containerization before combat is done | Post-prototype |

---

## Suggested next PR

**Phase 1.2** — monster save actions (`save_dc` / `save_ability`) + AI selection. Then **1.3** high-frequency spell stubs.

---

## Completed (pointer)

Historical work lives in git history. Keep this file as the current roadmap only.

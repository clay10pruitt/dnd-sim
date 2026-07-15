# D&D Combat Simulator — Todo

Ordered product roadmap. Do work **top to bottom**.

**Agents:** `.cursor/rules/dnd-sim.mdc` (ops) · **`wiki/index.md`** (architecture) · this file (what to build next).

**Full rules inventory (heavy):** [`wiki/backlog/rules-coverage.md`](wiki/backlog/rules-coverage.md) — PHB 2024 / DMG 2024 / MM 2025 combat catalogs. Open the hub + **one** domain catalog when doing Phase 5 work; do **not** load every catalog by default.

**Last revised:** Jul 2026 (prototype = full combat locally; infra after). Rules-coverage catalogs added.

---

## Product goal

Build a **D&D 5e (2024) combat simulator**: the **engine** implements 2024 combat rules as faithfully as practical. Seeded AI-vs-AI fights are the **local harness** to verify rules — not the product boundary.

| In scope | Out of scope |
|----------|--------------|
| Combat rounds, initiative, attacks, saves, battle spells, conditions, reactions, legendary actions, combat class features / feats / styles / weapon masteries | Social interaction, exploration, downtime, shopping, NPC dialogue |
| Summons, Wild Shape *as combat forms*, metamagic, smites, combat magic items | Pure non-combat utility unless it has a clear combat effect |
| Simplifications when they **streamline development** — document the exception, close later | House rules presented as official 5e without a label |
| Catalogs of **names + status + engine blockers** (no copied rule text) | Pasting PHB/DMG/MM prose into the repo |

**Fidelity rule:** default to 2024 combat rules (PHB / DMG / MM 2025). Exceptions OK when full fidelity would block progress — note them in PRs / wiki / catalogs as `Exception`.

### Prototype vs post-prototype

| Stage | Means |
|-------|--------|
| **Prototype** | Fully featured **combat** app running **locally** (SQLite + Vite + uvicorn). Engine capabilities for 2024 combat work; UX is usable; catalogs track remaining content. |
| **Post-prototype** | Containerization, PostgreSQL, background workers, deploy/CD, map environmental layers — **after** local combat is complete. |

Do **not** start Docker/Postgres/deploy while combat coverage is still thin.

### Agent loading rule

| Task | Read |
|------|------|
| Normal implementation | This file + `wiki/backlog/open-priorities.md` |
| Phase 5 / rules coverage | Also `wiki/backlog/rules-coverage.md` + **one** catalog for the domain |
| Never by default | All catalogs at once |

### Prototype coverage bar (Phase 5 exit)

- Every row in [`wiki/backlog/engine-capabilities.md`](wiki/backlog/engine-capabilities.md) is `Done` or `Exception`.
- Every PHB **class** has ≥1 seeded combat-capable build (subclass depth may lag).
- Combat-relevant **PHB spells** are `Done`, `Exception`, or `OOS` — no silent stubs.
- **MM:** pattern coverage proven on exemplars; remaining monster name rows may stay checklist backlog.
- **DMG combat items:** item systems work; representative set seeded; rest stay catalog rows.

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
| Rules-coverage wiki catalogs (tracking) | Done (Phase 5.0) |

Architecture → `wiki/synthesis.md`, `wiki/concepts/`. Full inventory → `wiki/backlog/rules-coverage.md`.

---

## Prototype roadmap (full combat, local)

### Phase 1 — Correctness (engine ignores known rule data)

Wire mechanics that **already exist in spell/action/creature data** but the engine does not yet honor.

- [x] **1.1 Damage resist / immunity / vulnerability on all damage paths**  
  Apply `apply_damage_modifiers` in spell `_deal_damage`, zone ticks, OA, and bonus damage (not only weapon attacks).

- [x] **1.2 Monster save actions** (#57)  
  Generic `save_dc` + `save_ability` monster actions + AI selection.  
  → `cap.monster_save_actions` · Verified by: Panache, Captain's Charm, Dreadful Glare

- [x] **1.3 Common spell special-effect kinds** (#58)  
  `multi_ray`, `push`, `teleport`, `sleep_hp_pool`, `heavily_obscured` (`auto_hit` done; dart split + `ray_targets`).  
  → `cap.special_effects`, `cap.conditions_full` · Exemplars: Eldritch Blast, Scorching Ray, Thunderwave, Misty Step, Sleep, Fog Cloud

- [ ] **1.4 Stored debuff effects on rolls/heals/attacks** (#59)  
  `speed_reduction_ft`, `prevent_healing`, disadvantage/penalty dice, `bestow_curse`.  
  → `cap.stored_debuffs`

- [x] **1.5 `condition_expired` subject channel for replay** (#126)  
  Canvas condition chips stay after expiry; `condition_expired` must emit `subject_conditions_removed`.  
  → `cap.events_contract`

- [x] **1.6 Multiattack save `consume_action`** (#127)  
  Attack sets `action_used`; Glare/save second action in multiattack is silently skipped.  
  → `cap.monster_save_actions`

- [x] **1.7 Monster save vs weapon AI routing** (#128)  
  Pure save short-circuit + planner score crowds out weapon attacks in melee.  
  → `cap.monster_save_actions`, `cap.ai_tradeoffs`

**Exit:** Damage modifiers and save-based monster actions honest; common special-effect kinds work; xfail count drops sharply. Smoke: Tier II–IV encounters.

---

### Phase 2 — Control depth

- [ ] **2.1 End-of-turn repeat saves** (#60) — concentration control spells. → `cap.repeat_saves` · Exemplars: Hold Person, Web
- [ ] **2.2 Slow 1-action cap** (#61) — attack **or** spell per turn. → `cap.slow_action_cap`
- [ ] **2.3 Condition registry gaps** (#62) — `banished` / `confused` / `cursed` / `heavily_obscured` (+ deafened / petrified / exhaustion as needed). → `cap.conditions_full`
- [ ] **2.4 Reaction damage spells on hit** (#63) — general reaction-spell path. → `cap.reaction_spells` · Exemplar: Hellish Rebuke
- [ ] **2.5 Dominate / fight-for-caster control** (#64) — full duration puppet. → `cap.dominate` · Exemplar: Dominate Person

**Exit:** Control lasts until save/break; Slow and Dominate behave per rules. Smoke: repeat-save and reaction-spell paths on seed exemplars.

---

### Phase 3 — Encounter identity

- [ ] **3.1 Pack Tactics + flanking attack advantage** (#65) → `cap.traits`, `cap.flanking`
- [ ] **3.2 Monster reaction — redirect / protect ally** (#66) → `cap.monster_reactions` · Exemplar: Redirect Attack
- [ ] **3.3 Trait / equipment damage riders** (#67) → `cap.traits` · Exemplar: Pact Axe fire rider
- [ ] **3.4 Legendary actions + Legendary Resistance** (#68) → `cap.legendary`, `cap.traits` · Exemplar: Mummy Lord loop
- [ ] **3.5 Magic Resistance on spell saves** (#69) → `cap.traits`
- [ ] **3.6 Weapon max-range enforcement** (#70) → `cap.weapon_range`

**Exit:** Generic trait/reaction/legendary hooks change outcomes for any stat block using them. Smoke: Tier I–IV signature patterns.

---

### Phase 4 — Engine polish (combat foundation)

Do this before large catalogue expansion.

- [ ] **4.1 Combat event logging review** (#71) — emit order, replay contract, concentration/zone consistency. → `cap.events_contract`
- [ ] **4.2 Remaining special-effect stubs** (#72) — Witch Bolt, Chain Lightning, Harm max-HP, Irresistible Dance, Disintegrate, Sunbeam refire, Wall of Ice `wall_barrier`. → `cap.special_effects`, `cap.zones_barriers`
- [ ] **4.3 Pathfinding** (#73) — clogged hallways, ally squeeze/wait, A* guide edges, `strict_diagonals` if needed. → `cap.pathfinding`
- [ ] **4.4 Stalemate handling** (#74) — replace silent 100-round cap with draw detection + clear UI. → `cap.stalemate`
- [ ] **4.5 Bardic Inspiration consumption** (#75) on rolls/saves. → `cap.bardic_consume`
- [ ] **4.6 AI tactical trade-offs** (#76) — self/ally AoE when EV-positive; skip Disengage when worth it; tank for concentration; per-ray / Magic Missile dart target choice by EV (finish kills, avoid high AC) beyond primary-first + round-robin. → `cap.ai_tradeoffs`
- [ ] **4.7 PHB 2024 action parity** (#133) — Study, Utilize, Help; expand Search skills. → `cap.combat_actions` · Catalog: [[catalog-actions]] (Ready OOS)
- [ ] **4.8 AI branching lookahead** (#135) — Tactical-only multi-ply action search: from the current turn, expand candidate actions into a branching tree (X→Y→Z… to a depth/beam limit), score futures, pick the root action. Differentiates difficulty 2 from Simple’s single-step greed. Extends/replaces shallow `ActionPlanner` intent pursuit. → `cap.ai_lookahead`

**Exit:** No silent stub xfails without a documented exception; pathfinding OK on seeded maps; fewer artificial stalemates; combat actions catalog gaps closed or documented Exception; Tactical multi-ply lookahead or documented Exception.

---

### Phase 5 — Full 2024 combat coverage (prototype core)

**This is still prototype work.** Engine systems first; content checklists live under [`wiki/backlog/rules-coverage.md`](wiki/backlog/rules-coverage.md). Document temporary exceptions as `Exception` in catalogs; prefer closing them before calling the prototype done.

Phases 1–4 capabilities are prerequisites where linked — do not re-implement; finish those exits (or note blocked-on).

| ID | Milestone | Capability IDs | Catalog |
|----|-----------|----------------|---------|
| **5.0** | Rules-coverage hub + matrix + catalogs | — | [hub](wiki/backlog/rules-coverage.md) |
| **5.1** | Stored-effect / special-effect completion | `cap.stored_debuffs`, `cap.special_effects` (ties 1.3–1.4, 4.2) | spells |
| **5.2** | Condition registry completeness + Slow / repeat saves | `cap.conditions_full`, `cap.slow_action_cap`, `cap.repeat_saves`, `cap.dominate` (ties Phase 2) | conditions |
| **5.3** | Generic **trait** hooks | `cap.traits`, `cap.flanking` (ties 3.1, 3.3, 3.5) | monsters |
| **5.4** | Monster **save actions** + reactions | `cap.monster_save_actions`, `cap.monster_reactions` (ties 1.2, 2.4, 3.2) | monsters |
| **5.5** | **Legendary + lair** action loop | `cap.legendary`, `cap.lair`, `cap.recharge` | monsters |
| **5.6** | **Reaction-spell / interrupt** framework | `cap.reaction_spells` | spells |
| **5.7** | Action-economy transformers | `cap.economy_transformers` | spells |
| **5.8** | **Summons / combat transforms** | `cap.summons`, `cap.transforms`, `cap.spell_options`, `cap.dynamic_hostility` | spells, classes (Druid) — Spiritual Weapon, Guardian, conjure family; illusion decoys; Polymorph option subsets; disguise / recognition |
| **5.9** | **Weapon Mastery** | `cap.weapon_mastery` | features-feats |
| **5.10** | Fighting Styles + combat **feats** | `cap.fighting_styles`, `cap.feats` | features-feats |
| **5.11** | Remaining class/subclass **feature systems** + PC Personality | `cap.metamagic`, `cap.subclass_kits`, `cap.bardic_consume`, `cap.ai_personality` | classes |
| **5.12** | Combat **magic items** | `cap.magic_items`, `cap.computed_ac` | items |
| **5.13** | Content seeding pass | — | all catalogs until coverage bar |

Checklist:

- [x] **5.0** Hub + engine matrix + catalogs landed
- [ ] **5.1** (#77) Stored / special effects honest across spell catalog
- [ ] **5.2** (#78) Conditions + Slow + repeat saves + Dominate
- [ ] **5.3** (#79) Generic traits (Pack Tactics, Magic/Legendary Resistance, riders)
- [ ] **5.4** (#80) Monster save actions + monster reactions
- [ ] **5.5** (#81) Legendary + lair (+ recharge) loops
- [ ] **5.6** (#82) General reaction-spell / interrupt framework (beyond Shield)
- [ ] **5.7** (#83) Haste / Blink / Mirror Image / Enlarge-Reduce class of effects
- [ ] **5.8** (#84) Summoned allied creatures on grid + combat transforms  
  Spawn allied `CreatureState` (caster team, initiative, AI, cleanup on dismiss/0 HP). Includes Spiritual Weapon, Guardian of Faith, Conjure/Summon/Animate Dead family, combat familiars. Illusion decoys (Minor/Silent/Major Image) may share summon-like tokens until revealed. Polymorph / Wild Shape / True Polymorph via `cap.transforms` + predefined `cap.spell_options` form subsets. `cap.dynamic_hostility`: recognition / treat-as-enemy separate from static `team` (Disguise Self, Alter Self appearance — unrecognized until Study or attacked).
- [ ] **5.9** (#85) Weapon Mastery (eight properties)
- [ ] **5.10** (#86) Fighting Styles + combat-relevant feats
- [ ] **5.11** (#87) Metamagic, auras, maneuvers, remaining subclass kits; seed Druid PC; **PC Personality**  
  On PC create/edit: select Personality (e.g. Defensive / Offensive / Reckless) that biases Tactical AI positioning and targeting (`cap.ai_personality`). Prototype: difficulty 2 only — no new AI tier.
- [ ] **5.12** (#88) Magic-item pipeline + representative DMG combat items
- [ ] **5.13** (#89) Work catalog checklists until [prototype coverage bar](#prototype-coverage-bar-phase-5-exit)

**Exit:** Coverage bar met; remaining gaps are explicit `Exception` / checklist backlog, not silent stubs.

---

### Phase 6 — Local UX (fully featured on your machine)

- [ ] **6.1 Shortbow preset bug** (#90) — normalize `ranged: true` on save.
- [ ] **6.2 Weapon floating labels** (#91) — `NdS + mod = total`.
- [ ] **6.3 Run history** (#92) — `getRunsForEncounter` + `initialRunId`.
- [ ] **6.4 Encounter placement validation** (#93) — no overlap / blocked cells; drag reposition.
- [ ] **6.5 Map editor basics** (#94) — single-click 1×1; move/resize objects.
- [ ] **6.6 Bonus-action / feature canvas feedback** (#95)
- [ ] **6.7 Initiative tracker tie order** (#124) — sidebar order must match actual turn order when initiative totals tie (DEX tie-breaker today).

**Exit:** You can author encounters and read fights locally without fighting the UI.

---

### Phase 7 — Local quality (still prototype)

Keep the local stack (SQLite, `seed.py --reset`, uvicorn, Vite). No Docker yet.

- [ ] **7.1** (#96) `CombatRunner.execute()` integration test against a seeded encounter
- [ ] **7.2** (#97) FastAPI `TestClient` for CRUD + run creation
- [ ] **7.3** (#98) Raise pytest coverage threshold above 0
- [ ] **7.4** (#99) README: how to run locally, limitations, documented rule exceptions, wiki pointer
- [ ] **7.5** (#100) Optional: Vitest component tests, Playwright smoke against local servers

**Prototype done when:** Phases 1–7 exit criteria met — full combat + usable local UX + basic test/docs confidence.

---

## Post-prototype (after local combat is complete)

Do **not** prioritize these until the prototype exit above is true.

- [ ] **P1** (#101) Docker + docker-compose  
- [ ] **P2** (#102) PostgreSQL (`DATABASE_URL` swap)  
- [ ] **P3** (#103) Alembic baseline suitable for production (less `create_all` / full-reset reliance)  
- [ ] **P4** (#104) Background task queue for long runs  
- [ ] **P5** (#105) Deploy / CD / hosting  
- [ ] **P6** (#131) Map environmental factors (light, obscurement layers)  
  Per-cell or region layers on maps (e.g. ambient light, heavily obscured); combat vision / attack rules and AI may use them. Lighting and obscurement spells become counterplay once this exists — do not mark those Done until layers work.  
  → `cap.map_environment`  

---

## Explicitly out of scope

| Item | Why |
|------|-----|
| Social / exploration / downtime simulation | Battle simulator only |
| Pure non-combat spells/features/items | Same |
| Manual / human-in-the-loop AI | Removed |
| Separate Full5e AI mode / 4-tier difficulty UI | Simple (1) / Tactical (2) only |
| Unlabeled house rules as “official 5e” | Violates fidelity rule |
| Copying PHB/DMG/MM rule text into the repo | Legal / context; catalogs are names + status |
| Artificer / non-PHB subclasses (unless books expanded later) | Current books: PHB + DMG + MM only |
| Seeding every MM monster before systems exit | Pattern coverage first; names stay in catalog |
| Containerization before combat is done | Post-prototype |

---

## Suggested next PR

**Phase 1.4** — stored debuff effects on rolls/heals/attacks (`speed_reduction_ft`, `prevent_healing`, disadvantage/penalty dice, `bestow_curse`).

---

## Completed (pointer)

Historical work lives in git history. Keep this file as the current roadmap only. Rules inventory: `wiki/backlog/rules-coverage.md`.

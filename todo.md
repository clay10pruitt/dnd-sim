# D&D Combat Simulator — Todo

Prioritized backlog synthesized from the initial product prompt, agent handoffs, completed PRs, and codebase audit (Jun 2026).

**Agents:** see also `.cursor/rules/dnd-sim.mdc` for architecture and conventions.

---

## Vision (from initial prompt)

| Goal | Status |
|------|--------|
| Create Player Characters (full sheet) and Monsters (stat block) | Done |
| Store creatures in a database | Done |
| 2D grid maps (5 ft cells), objects, difficult terrain | Done |
| Encounters: place creatures on maps | Done |
| Run encounters with D&D 5E-style rounds and initiative | Done |
| Creatures die at 0 HP | Done (simplified — no PC death saves yet) |
| Seeded RNG for reproducible runs | Done |
| Browser GUI: create/save creatures, maps, encounters | Done |
| Turn-by-turn combat log after run completes | Done |
| Containerization (Docker + PostgreSQL) | **Deferred** until post-prototype |

---

## P0 — Correctness bugs

Fix before adding new features.

- [x] **Spell slot tracking** — `_has_spell_slot` reads `actor.raw.spell_slots` but combat consumes `actor.spell_slots` (`backend/engine/ai/tactical.py` vs `backend/engine/combat.py`)
- [x] **Class feature / limited-use tracking** — `_action_available` reads template `current_uses`; `_apply_feature` increments `actor.class_feature_uses` (`backend/engine/ai/simple.py`)
- [x] **No-team combat end** — `len({c.team for c in initiative_order if c.team}) <= 1` ends combat when all teams are `None` (`backend/engine/combat.py` ~L288)
- [x] **Healing spells** — Tactical AI casts them; `_apply_spell` only applies `damage_dice` — no HP restored
- [x] **Dodge condition** — `dodging` appended on Dodge; never cleared at turn/round end

---

## P1 — Repo hygiene

Quick wins.

- [ ] Configure GitHub **branch protection** on `main` (require `backend-unit`, `backend-lint`, `backend-smoke`, `frontend`)
- [ ] Triage **10 open Dependabot PRs** (#14–#23)
- [ ] Remove dead **`waiting_for_input`** styling from `frontend/src/components/CombatView/CombatView.tsx`
- [ ] Add missing **`.env.example`** (README references it; see `backend/config.py` for vars)
- [ ] Add **`target_hp` unit test** for spell/bonus events in `backend/tests/test_combat.py`

---

## P2 — Core 5E mechanics

Recurring across every agent handoff; still not implemented.

- [ ] **Death saving throws for PCs** — PCs die at 0 HP like monsters; 5E gives 3 save/fail rolls before dying/stabilizing
- [ ] **Conditions system** — poisoned, frightened, paralyzed, etc. stored but no mechanical effect on rolls
- [ ] **Opportunity attacks** — leaving melee range should trigger a reaction attack
- [ ] **Reactions** (broader) — `reaction_used` field exists; never used in combat loop
- [ ] **Legendary actions** — stored in monster data; not in engine

---

## P3 — Combat engine depth

Incremental rules depth.

- [ ] Control spells: apply conditions (Hold Person, etc.)
- [ ] AoE spell resolution (Fireball-style; `is_aoe` logged only today)
- [ ] Saving throw resolution for monster actions (`save_dc` in model comments)
- [ ] Damage resist / immunity / vulnerability (fields exist; never applied)
- [ ] Concentration tracking and breaks (`is_concentrating` set; never checked)
- [ ] Ranged **max-range** enforcement (LOS checked; no distance cap)
- [ ] Flanking **attack advantage** (flanking affects movement only today)
- [ ] Inspiration / exhaustion (stored; unused)
- [ ] Monster traits (Pack Tactics, Magic Resistance, etc.) — descriptive only
- [ ] **100-round cap** — stalemates end artificially (`_MAX_ROUNDS = 100`)
- [ ] **Synchronous runs** — no background worker for long fights

---

## P4 — Pathfinding & movement

Partially addressed in PR #7/#9 (reverse Dijkstra, candidate-pool `_choose_move`). User-reported issues may remain.

- [ ] **Clogged hallways / multi-round approach** — reproduce on Castle Gate; creatures may still fail to route around walls/allies over multiple turns
- [ ] **Tier-2 guide path** — backward walk along A* guide may pick poor steps when all adj-to-target cells blocked
- [ ] **Ally squeeze-past / wait logic** — allies hard-block in `reachable_cells`; no squeeze or wait
- [ ] **Difficult terrain edge cases** — Castle Gate top/bottom rows; subtle routing effects
- [ ] **Strict diagonals** — `strict_diagonals` exists in grid but not wired from map model

Target switching expansion is **done** via threat scoring (PR #11).

---

## P5 — Frontend / UX

- [ ] **Damage roll floating text** — backend logs `damage_rolls`; verify/polish full `NdS + mod = total` on floating labels
- [ ] **Spell cast floating labels** — spells are log-only in canvas; no floating animation like attacks
- [ ] **Spell/feature/bonus-action canvas animations** — move + attack animated; other action types log-only
- [ ] **Run history UI** — `getRunsForEncounter` exists; `initialRunId` unused; no resume/replay from encounter list
- [ ] **PC spell editor** — add `healing` / `control` flags for Tactical AI spell matching
- [ ] **Shortbow preset bug** — `PCSheet.tsx` uses `properties: 'ranged'` string but engine checks `ranged: true` boolean
- [ ] **Encounter setup** — no overlap/blocked-cell validation; no drag-to-reposition placements
- [ ] **Map editor** — no move/resize existing objects; single-click doesn't place 1×1 object
- [ ] **Legacy difficulty display** — maps old 3/4 → "Tactical" in CombatView (cosmetic cleanup)

---

## P6 — Testing & CI

- [ ] `CombatRunner` integration test (full `execute()` path)
- [ ] FastAPI `TestClient` for CRUD + run creation
- [ ] Raise pytest coverage threshold (`--cov-fail-under=0` today)
- [ ] CI: `alembic upgrade head` path for legacy DBs (today only `stamp head` after seed)
- [ ] Frontend tests (Vitest) — optional
- [ ] E2E (Playwright) — optional

---

## P7 — Infrastructure & docs (post-prototype)

Per initial prompt: containerization planned but deferred during prototyping.

- [ ] **Dockerfile + docker-compose** with PostgreSQL (swap `DATABASE_URL`)
- [ ] Baseline **Alembic migration** matching current models; reduce reliance on `create_all` in production
- [ ] **Background task queue** for long runs
- [ ] **README** gaps: limitations/simplifications, `run_sim.py`, `seed.py --reset`, architecture overview, Vite `/api` proxy, Alembic vs `create_all` (partially covered by `todo.md` + Cursor rules now)
- [ ] **Deploy/CD** — no hosting target yet

---

## Completed (reference)

### Initial prompt goals

- Creatures (PC sheet + monster stat block) CRUD
- Maps (grid, objects, difficult terrain) CRUD + editor
- Encounters (place creatures on maps) CRUD + setup
- Seeded reproducible combat runs
- Browser GUI + turn-by-turn log with round scrubber

### Subsequent work (PRs #1–#25)

- Placement-based combat IDs; suffixed duplicate names ("Goblin A/B")
- A* pathfinding, LOS, difficult terrain, smooth paths
- Melee adjacency + ranged LOS enforcement
- Combat animations (move, pause, attack, initiative labels, crit/fumble, deferred death)
- HP/AC on canvas tokens and initiative tracker (`replayCreatureStats.ts`)
- `target_hp` logged on spell/bonus damage events (initiative HP replay accuracy)
- Four seeded maps: Castle Gate, Dungeon Corridors, Chaotic Cavern, Open Field
- Headless CLI (`run_sim.py`)
- Movement overhaul (candidate pool, persistent targets, flee cover)
- Threat-based targeting + Full5e merged into TacticalAI
- Two-AI model (Simple / Tactical); Manual + separate Full5e removed
- Alembic migration drops `ai_mode` / `pending_action`
- 51 unit tests + GitHub Actions CI (4 jobs) + Dependabot
- DB pinned to `backend/dnd_sim.db`
- **Project backlog doc** (`todo.md`) + **Cursor agent rules** (`.cursor/rules/dnd-sim.mdc`) — PR #25

### UI polish (formerly in handoff backlog)

- HP bars on grid tokens and initiative tracker
- Animated movement (600ms Catmull-Rom spline, move → pause → attack)
- Initiative roll floating labels

---

## Obsolete / won't do

- **Manual AI / human-in-the-loop** — removed; no `waiting_for_input` events
- **Separate Full5eAI mode** — merged into TacticalAI at difficulty 2
- **Mid-run AI mode switching** (`PATCH /runs`, dropdown in header)
- **4-tier difficulty scale** — collapsed to Simple (1) / Tactical (2)
- **Better manual action JSON UI** — moot without Manual AI
- **Wire Full5eAI in `_get_ai`** — file deleted

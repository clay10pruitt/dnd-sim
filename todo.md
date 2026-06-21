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

### Tiered default encounters — seeded but not enforced

PC class features and monster abilities from the Tier I–IV seed data that appear in stat blocks but have no engine effect yet.

#### PC class features
- [ ] **Sneak Attack** (Rogue) — seeded in `class_features`; no bonus damage on qualifying attacks
- [ ] **Extra Attack** (Fighter L5+) — seeded as passive; engine does not grant a second weapon attack per action
- [ ] **Channel Divinity** (Cleric L5+) — Turn Undead / Preserve Life logged only
- [ ] **Uncanny Dodge** (Rogue L5+) — reaction seeded; not in combat loop (see P2 Reactions)
- [ ] **Protection** (Fighter) — reaction seeded; not in combat loop

#### Tier I — Goblins (Open Field)
- [ ] **Goblin — Pack Tactics** — trait descriptive only (see Monster traits above)
- [ ] **Goblin Boss — Redirect Attack** — reaction; not in combat loop
- [ ] **Goblin — Nimble Escape** — bonus action logged only

#### Tier II — Pirates (Dungeon Corridors)
- [ ] **Pirate — Enthralling Panache** — WIS save charm; action seeded, `charmed` not applied
- [ ] **Pirate Captain — Captain's Charm** — same as above

#### Tier III — Cultists (Castle Gate)
- [ ] **Fiend Cultist — Hellish Rebuke** — reaction spell; blocked by missing reaction system
- [ ] **Fiend Cultist — Pact Axe fire rider** — slashing only; extra 3d8 fire not modeled
- [ ] **Cultist Hierophant — spell stand-ins** — `Flame Strike` / `Dominate Person` used in place of Jallarzi's Storm / Mass Suggestion (not in catalogue)

#### Tier IV — Mummy Lord (Chaotic Cavern)
- [ ] **Mummy Lord — Dreadful Glare** — save-based monster action; `save_dc` on actions not resolved
- [ ] **Mummy Lord — legendary actions** — Dread Command, Glare, Necrotic Strike (see P2 Legendary actions)
- [ ] **Mummy Lord — Whirlwind of Sand** — reaction teleport + blind; not implemented
- [ ] **Mummy Lord — Undead Restoration / Legendary Resistance** — traits descriptive only
- [ ] **Mummy Lord — spell stand-ins** — `Harm` / `Circle of Death` used in place of at-will Dispel Magic / Insect Plague
- [ ] **Damage resistances/immunities/vulnerabilities** — Mummy Lord fire vulnerability and necrotic/poison immunity not applied (see P3)

---

## Spell system backlog — 2024 PHB exclusions (reference)

Spells from the 2024 Player's Handbook that are **not yet seeded or implemented** in the combat engine. Grouped by reason. Revisit after the spell architecture overhaul (PRs A–C) lands.

### Reaction-based spells (blocked by missing reaction system — see P2 Reactions)
- [ ] **Absorb Elements** (L1 — abjuration, wizard/druid/ranger): halves incoming elemental damage and stores it for next melee attack
- [ ] **Counterspell** (L3 — abjuration, wizard/sorcerer/warlock): reaction to negate a spell being cast
- [ ] **Fire Shield** (L4 — evocation, wizard): triggered cold/fire damage when struck in melee
- [ ] **Soul Cage** (L6 — necromancy, wizard/warlock): reaction triggered on creature death

### Weapon-attack modifier spells (need `_apply_attack` rider layer)
These buff a weapon attack in flight rather than acting as standalone spells.
- [ ] **Booming Blade** (C — evocation, wizard/sorcerer/warlock): bonus thunder damage if target moves
- [ ] **Green-Flame Blade** (C — evocation, wizard/sorcerer/warlock): splash to adjacent target
- [ ] **True Strike** (C — divination, wizard/sorcerer/bard): weapon attack using spellcasting mod
- [ ] **Divine Favor** (L1 — evocation, paladin): concentration, +1d4 radiant on weapon attacks
- [ ] **Hex** (L1 — enchantment, warlock): concentration bonus action, +1d6 necrotic + disadvantage on chosen ability
- [ ] **Hunter's Mark** (L1 — divination, ranger): concentration bonus action, +1d6 to weapon attacks, track quarry
- [ ] **Searing Smite** (L1 — evocation, paladin): concentration, fire rider on weapon hit
- [ ] **Thunderous Smite** (L1 — evocation, paladin): concentration, thunder rider + 10ft push
- [ ] **Wrathful Smite** (L1 — evocation, paladin): concentration, psychic rider + frightened condition
- [ ] **Magic Weapon** (L2 — transmutation, wizard/paladin): weapon counts as magical, +1 to hit/damage
- [ ] **Elemental Weapon** (L3 — transmutation, wizard/paladin/druid): elemental rider + resistance bypass

### Summon / Transform mechanics (out of scope — no multi-creature summon or stat-block swap)
- [ ] **Find Familiar** (L1 — conjuration, wizard): summon a familiar creature
- [ ] **Find Steed** (L2 — conjuration, paladin): summon a mount
- [ ] **Animate Dead** (L3 — necromancy, wizard/cleric/warlock): create skeleton/zombie servants
- [ ] **Conjure Animals** (L3 — conjuration, druid/ranger): summon beast swarms
- [ ] **Conjure Minor Elementals** (L4 — conjuration, wizard/druid): summon small elementals
- [ ] **Giant Insect** (L4 — transmutation, druid): transform insects into combat creatures
- [ ] **Animate Objects** (L5 — transmutation, wizard/sorcerer/bard): animate up to 10 objects
- [ ] **Conjure Elemental** (L5 — conjuration, wizard/druid): summon an elemental
- [ ] **Steel Wind Strike** (L5 — conjuration, wizard/ranger): teleport and melee-attack 5 targets
- [ ] **Conjure Fey** (L6 — conjuration, druid/warlock): summon a fey creature
- [ ] **Create Undead** (L6 — necromancy, wizard/cleric/warlock): create powerful undead minions
- [ ] **Planar Ally** (L6 — conjuration, cleric): summon a celestial/fiend/elemental

### Complex action-economy / engine-overhaul required
- [ ] **Mirror Image** (L2 — illusion, wizard/sorcerer/warlock): three illusions, per-hit probability redirect
- [ ] **Enlarge/Reduce** (L2 — transmutation, wizard/sorcerer/druid): resize creature, scale attack dice
- [ ] **Haste** (L3 — transmutation, wizard/sorcerer/druid): double speed + extra action per turn; concentration
- [ ] **Blink** (L3 — transmutation, wizard/sorcerer): 50% chance per turn to shift to Ethereal Plane
- [ ] **Polymorph** (L4 — transmutation, wizard/sorcerer/bard/druid): full stat-block replacement; concentration
- [ ] **Far Step** (L5 — conjuration, wizard/sorcerer/warlock): teleport + re-use as bonus action each turn
- [ ] **Contingency** (L6 — evocation, wizard): pre-set a spell that fires when a condition triggers
- [ ] **Globe of Invulnerability** (L6 — abjuration, wizard/sorcerer): immunity to ≤5th-level spells; requires spell-intercept system
- [ ] **Tenser's Transformation** (L6 — transmutation, wizard): full combat stat overhaul; concentration
- [ ] **Tasha's Otherworldly Guise** (L6 — transmutation, warlock): resistance/immunity + multi-stat transform

### Partially implemented — logged but no mechanical effect
These are seeded as `Spell` rows (so they appear in logs) but the engine does not enforce their special rules.
- [ ] **Dominate Person** (L5): WIS save, charmed — controlled-ally AI not implemented; target just skips turns
- [ ] **Mass Suggestion** (L6): WIS save, control many targets — logged only; no NPC-overrides-AI mechanic

### Utility spells (no combat simulation effect)
Too numerous to list individually; full list is in `.cursor/plans/spell_architecture_overhaul_3d658104.plan.md`. Representative examples by level:
- **Cantrip:** Guidance, Light, Mending, Message, Minor Illusion, Prestidigitation, Spare the Dying, Thaumaturgy
- **L1:** Alarm, Animal Friendship, Charm Person, Command, Comprehend Languages, Detect Magic, Disguise Self, Expeditious Retreat, Find Familiar, Goodberry, Identify, Jump, Longstrider, Speak with Animals, Tenser's Floating Disk, Unseen Servant
- **L2:** Aid, Animal Messenger, Arcane Lock, Augury, Darkvision, Detect Thoughts, Enhance Ability, Enthrall, Find Traps, Gentle Repose, Invisibility, Knock, Lesser Restoration, Locate Object, Magic Mouth, Pass Without Trace, Prayer of Healing, Protection from Poison, Rope Trick, See Invisibility, Silence, Spider Climb, Suggestion
- **L3:** Beacon of Hope, Catnap, Clairvoyance, Create Food and Water, Daylight, Dispel Magic, Fly, Gaseous Form, Glyph of Warding, Leomund's Tiny Hut, Meld into Stone, Nondetection, Phantom Steed, Plant Growth, Remove Curse, Revivify, Sending, Speak with Dead, Tongues, Water Breathing, Water Walk
- **L4:** Arcane Eye, Aura of Life, Aura of Purity, Charm Monster, Compulsion, Control Water, Death Ward, Dimension Door, Divination, Fabricate, Freedom of Movement, Guardian of Faith, Hallucinatory Terrain, Locate Creature, Stone Shape, Stoneskin, Zone of Truth
- **L5:** Antilife Shell, Commune, Contact Other Plane, Control Winds, Creation, Dispel Evil and Good, Dream, Geas, Greater Restoration, Hallow, Legend Lore, Mislead, Modify Memory, Passwall, Planar Binding, Raise Dead, Reincarnate, Scrying, Seeming, Skill Empowerment, Swift Quiver, Telekinesis, Teleportation Circle, Transmute Rock, Tree Stride, Wall of Stone, Wall of Force, Wrath of Nature
- **L6:** Arcane Gate, Find the Path, Forbiddance, Guards and Wards, Heroes' Feast, Instant Summons, Magic Jar, Move Earth, Programmed Illusion, Scatter, Transport via Plants, True Seeing, Wind Walk, Word of Recall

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
- Four seeded maps: Open Field, Dungeon Corridors, Castle Gate, Chaotic Cavern
- Four tiered encounters: Tier I (L1 vs goblins), Tier II (L5 vs pirates), Tier III (L9 vs cultists), Tier IV (L13 vs mummy lord)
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

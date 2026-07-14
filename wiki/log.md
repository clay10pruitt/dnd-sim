# Wiki log

Append-only timeline of ingests, queries, and lint passes.

```bash
grep "^## \[" log.md | tail -5   # last 5 entries
```

## [2026-07-14] ingest | Phase 1.3 common spell special-effects

- **Sources:** `todo.md` 1.3 / issue #58
- **Engine:** `spell_effects.py` — `multi_ray`, `auto_hit` dart split, `push`, `teleport`, `sleep_hp_pool`, Fog Cloud `aoe_condition_while_inside`; `CastSpellAction.ray_targets`; AI `build_cast_spell_action`
- **Tests:** `test_spell_special_effects.py`; cleared xfails for Misty Step, Thunderwave, Sleep
- **Updated:** `todo.md` (1.3 done, 4.6 per-ray EV note), `open-priorities.md`, `catalog-spells.md`, `catalog-conditions.md`, `engine-capabilities.md`, `spell-system.md`, `seed.py` Fog Cloud effect

## [2026-07-14] ingest | Post-merge sync 4.8 → #135

- **Merged:** PR #134 — Phase 4.8 AI branching lookahead roadmap
- **Sync:** `todo.md` 4.8 (`#TBD` → [#135](https://github.com/clay10pruitt/dnd-sim/issues/135)); sub-issue of Phase 4 epic #52

## [2026-07-14] ingest | Phase 4.8 AI branching lookahead

- **Sources:** user — Tactical multi-ply branching action search (X→Y→Z to limit)
- **Updated:** `todo.md` **4.8** (`cap.ai_lookahead`, `#TBD`); `engine-capabilities.md`; `ai-and-targeting.md`; `open-priorities.md`
- **Notes:** Differentiates difficulty 2 from Simple. GH leaf after commit lands on `main` (post-merge sync).

## [2026-07-14] ingest | Merge PR #132 + todo 4.7 issue #133

- **Merged:** PR #132 — `catalog-actions.md`, feats feasibility, `cap.combat_actions`, todo 4.7
- **Sync:** `todo.md` 4.7 (#133); `catalog-actions.md` roadmap link

## [2026-07-14] ingest | Ready action OOS

- **Sources:** user — Ready deferred (rare in real play / AI sim)
- **Updated:** `catalog-actions.md`, `engine-capabilities.md`, `action-economy.md`, `todo.md` 4.7

## [2026-07-14] ingest | catalog-actions (PHB 2024 actions)

- **Sources:** user — track Study/Search/Utilize/Help vs engine gaps
- **Created:** `wiki/backlog/catalog-actions.md`
- **Updated:** `rules-coverage.md`, `engine-capabilities.md` (`cap.combat_actions`), `index.md`, `action-economy.md`, `action-hierarchy.md`, `open-priorities.md`, `todo.md` 4.7 (#TBD)
- **Notes:** Search Partial (Perception-only). Influence OOS/Impossible. Ready OOS. Study blocks disguise/illusions + feats.

## [2026-07-14] ingest | Skill-related feats combat-in-scope

- **Sources:** user — Search/Study/Utilize coming; partial feat implementation OK
- **Updated:** `catalog-features-feats.md` (Skilled, Skill Expert, Keen Mind, Observant, Ritual Caster, Boon of Skill → Missing; intro BA-bias note), `test_add_catalog_feasibility.py`
- **Notes:** Bounded combat parts only; ritual spells on creature list; Boon of Skill Hard (expertise all skills).

## [2026-07-14] ingest | Features catalog Impossible feasibility

- **Sources:** user feedback on `catalog-features-feats.md` — list Impossible for OOS non-combat feats; bounded redesigns in Notes
- **Updated:** `catalog-features-feats.md` (11 OOS→Impossible; intro), `add_catalog_feasibility.py` (OOS non-combat/skills/ritual/telepathy), `test_add_catalog_feasibility.py`, `catalog-spells.md` (Druidcraft→Impossible, align Mending)
- **Notes:** Athlete reclassified **Missing** / `cap.feats` / Moderate (combat movement). Actor/Telepathic/Musician note Hard/Moderate redesign paths.

## [2026-07-14] ingest | Feasibility script hardening (review round 2)

- **Sources:** second Bugbot + architecture pass on PR #130 fixes
- **Updated:** `add_catalog_feasibility.py` (word-boundary Impossible notes, `cap.dynamic_hostility`→Hard, OOS social/vision, bounded redesign guards), `test_add_catalog_feasibility.py`, `catalog-conditions.md` (Charmed→`cap.conditions_full`), `catalog-spells.md` (Druidcraft OOS→`—`), `open-priorities.md` (P6 vs Phase 6 note), `ci.yml` (script tests)
- **Notes:** `--force` safe for flagged rows; script tests in CI.

## [2026-07-14] ingest | Feasibility script follow-up fixes

- **Sources:** repeated Bugbot passes on PR #130 review fixes
- **Updated:** `add_catalog_feasibility.py` (pattern `--force`, negated keywords, OOS exploration split, Exception N/A dash, `dynamic_hostility` paired caps), `test_add_catalog_feasibility.py` (17 cases), `ci.yml`
- **Notes:** Bugbot clean on branch HEAD; original six review findings resolved.

## [2026-07-14] ingest | PR #130 pre-merge review fixes

- **Sources:** Bugbot + architecture review on `cursor/rules-first-roadmap-framing`
- **Updated:** `scripts/add_catalog_feasibility.py` (OOS → `—`, Exception before Impossible notes; Wish/Simulacrum cases), `test_add_catalog_feasibility.py`, `todo.md` 5.8 + `cap.dynamic_hostility`, `engine-capabilities.md`, `catalog-spells.md` (Charm Person → `cap.conditions_full`), `concepts/testing.md` (Phase 7 link), `open-priorities.md` (Staging P6), issue #84
- **Notes:** Docs only. Re-run Bugbot + arch review before merge.

## [2026-07-14] ingest | Spell feas redesign + sync-on-merge issues

- **Sources:** user design notes (Charm, disguise, illusions, Alter Self, Phantasmal Force, Polymorph, Wish); sync-on-merge process feedback
- **Updated:** `todo-github-sync.mdc`, `post-merge-sync.mdc`, `dnd-sim.mdc`, `catalog-spells.md`, `engine-capabilities.md` (`cap.spell_options`, `cap.dynamic_hostility`, `cap.ai_personality`), `rules-coverage.md`, `todo.md` 5.8/5.11, issues #84/#87, `open-priorities.md`
- **Notes:** New GH roadmap leaves only after PR merge. Docs only — no engine. Personality folded into 5.11 (Tactical AI).

## [2026-07-14] ingest | Post-prototype P6 map environmental factors

- **Sources:** `todo.md` P6 (#131), user request for general map environment (not “add Light”)
- **Updated:** `todo.md`, `engine-capabilities.md` (`cap.map_environment`), `catalog-spells.md` (Light / Dancing Lights → Hard + Needs), `rules-coverage.md`, `open-priorities.md`, `todo-summary.md`, `todo-github-sync.mdc`, epic #56
- **Notes:** Post-proto only. Verified by Light, Dancing Lights, Darkness. Enables future AI counterplay on user maps.

## [2026-07-14] ingest | Impossible feasibility + Disguise Self / utility spells

- **Sources:** user feedback — catalogs must list PHB names even when unimplementable
- **Updated:** `rules-coverage.md` (Impossible), `catalog-spells.md` (Disguise Self + utility/social rows), `catalog-items.md`, `catalog-classes.md` (Illusionist), `todo-github-sync.mdc`, feasibility script
- **Notes:** Status `OOS` ≠ omit. Feasibility `Impossible` for player-defined disguise/illusion/Wish. Full PHB walk still Phase 5.13.

## [2026-07-14] ingest | Catalog Feasibility column + nomenclature sweep

- **Sources:** user feedback on rules-first catalogs
- **Updated:** all `catalog-*.md` (Feasibility column), `rules-coverage.md` (vocabulary), `todo-github-sync.mdc`, `scripts/add_catalog_feasibility.py`
- **Notes:** Flat Status-driven tables; “in seed” in Notes only. Easy = blocked on planned `cap.*`; Hard = open-ended rules (e.g. Phantasmal Force, Disguise Self).

## [2026-07-14] ingest | Rules-first roadmap framing

- **Sources:** `todo.md`, `.cursor/rules/todo-github-sync.mdc`
- **Updated:** `catalog-spells.md` (flat by level; Spiritual Weapon → Partial + `cap.summons`), `rules-coverage.md`, `engine-capabilities.md`, `open-priorities.md`, `todo-summary.md`, `synthesis.md`, GitHub leaves #58 #63–#68 #84
- **Notes:** Drop Seeded/Not-seeded catalog sections; summon-like spells not Done until allied `CreatureState` on grid. Docs/issues only — no `cap.summons` engine work.


## [2026-07-13] ingest | Phase 1.5–1.7 post-#125 fixes landed

- **Sources:** `combat.py` (`condition_expired` subject channel), `monster_actions.py` (`consume_action`, melee-vs-save), tests
- **Updated:** `todo.md` (1.5–1.7 done), `concepts/event-schema.md`, `concepts/ai-and-targeting.md`, `backlog/open-priorities.md`, `log.md`
- **Notes:** Closes [#126](https://github.com/clay10pruitt/dnd-sim/issues/126)–[#128](https://github.com/clay10pruitt/dnd-sim/issues/128). Pre-merge rule now blocks merge on findings + requires todo/issue filing.

## [2026-07-13] ingest | Phase 1.5–1.7 post-#125 review findings filed

- **Sources:** pre-merge Bugbot + architecture review on PR #125
- **Updated:** `todo.md` (1.5–1.7), `backlog/open-priorities.md`, `.cursor/rules/pre-merge-review.mdc`, `.cursor/rules/todo-github-sync.mdc`, `log.md`
- **Notes:** GitHub [#126](https://github.com/clay10pruitt/dnd-sim/issues/126)–[#128](https://github.com/clay10pruitt/dnd-sim/issues/128). Pre-merge rule: findings block merge + must be filed in todo/issues; PRs use `Closes #N`.

## [2026-07-13] ingest | Condition effect chips on combat canvas

- **Sources:** `conditionChips.ts`, `CombatView.tsx` (token draw pass + chip layer)
- **Updated:** `concepts/frontend-replay.md`, `log.md`
- **Notes:** Replayed `conditions` render as compact gray/amber pills stacked above tokens; hidden/unconscious skipped; draw order tokens → chips → floating roll labels. Vitest: `conditionChips.test.ts`.

## [2026-07-13] ingest | Monster save canvas replay animation

- **Sources:** `turnReplaySequence.ts` (`needsMonsterSaveAnimation`, `buildMonsterSaveVisualContext`), `CombatView.tsx` (attack-phase wiring, save labels)
- **Updated:** `concepts/frontend-replay.md`, `log.md`
- **Notes:** `use_feature` with `grants: monster_save` plays attack-phase animation (caster pulse, feature label, bundled `saving_throw` labels) instead of log-only brief pause. Turn attribution unchanged (caster `actor_id` on feature event).

## [2026-07-13] ingest | Initiative tracker tie-order backlog

- **Sources:** user report; `CombatView.tsx` (sort by `total` only); `combat.py` (`-initiative`, `-dex_mod` tie-break)
- **Updated:** `todo.md` (6.7), `backlog/open-priorities.md`, `concepts/frontend-replay.md`, `log.md`
- **Notes:** New leaf [#124](https://github.com/clay10pruitt/dnd-sim/issues/124). Tracker must mirror combat turn order on initiative ties.

## [2026-07-13] ingest | Monster save honesty + source-turn expiry

- **Sources:** `conditions.py` (`SOURCE_TURN_START`, `expire_source_turn_start_effects`), `combat.py` (`_log_saving_throw` condition channel), `monster_save.py` (`use_feature` announce), `attack.py` (roll display), `CombatView.tsx` (`caster_id` turn-owner fallback), `seed.py` (`expires` on Panache/Charm/Glare + spell riders), `tests/test_source_turn_expiry.py`
- **Updated:** `entities/conditions-registry.md`, `entities/action-hierarchy.md`, `log.md`
- **Notes:** “Until start of your next turn” uses `expires: "source_turn_start"` (clears at source actor’s turn start). Subject-clock `duration_rounds` unchanged for multi-round effects. Replay: monster-save turns attribute to caster via `use_feature` + `caster_id` fallback.

## [2026-07-13] ingest | Phase 1.2 monster save actions

- **Sources:** `backend/engine/actions/monster_save.py`, `backend/engine/ai/monster_actions.py`, `backend/seed.py` (Pirate/Mummy save fields), `backend/tests/test_monster_save_actions.py`
- **Updated:** `todo.md` (1.2 done), `backlog/engine-capabilities.md`, `backlog/open-priorities.md`, `backlog/catalog-monsters.md`, `entities/action-hierarchy.md`, `synthesis.md`, `log.md`
- **Notes:** `MonsterSaveAction` + `resolve_monster_save`; AI wired in Simple/Tactical/planner; Multiattack + Dreadful Glare. Legendary “Glare” still Phase 3.4/5.5 — should call same resolver. Closed [#57](https://github.com/clay10pruitt/dnd-sim/issues/57). Next: Phase **1.3**.

## [2026-07-12] ingest | GitHub roadmap issue hierarchy

- **Sources:** `todo.md` (open checkboxes), GitHub issues #48–#122 (L0/L1/L2 + Phase 5 areas/classes + post-prototype)
- **Updated:** `todo.md` (`(#N)` links), `backlog/open-priorities.md`, `.cursor/rules/todo-github-sync.mdc`, `dnd-sim.mdc` pointer
- **Notes:** Hierarchy 1B live. Next implementation work remains Phase **1.2** ([#57](https://github.com/clay10pruitt/dnd-sim/issues/57)). Agents must sync checkbox ↔ issue state per todo-github-sync rule.

## [2026-07-12] ingest | Rules-coverage TODO + catalogs

- **Sources:** `todo.md` Phase 5 rewrite; new `wiki/backlog/rules-coverage.md`, `engine-capabilities.md`, `catalog-*.md`
- **Updated:** `todo.md`, `backlog/open-priorities.md`, `sources/todo-summary.md`, `index.md`, `synthesis.md`, `concepts/action-economy.md`, `concepts/spell-system.md`, `.cursor/rules/llm-wiki.mdc`, `.cursor/rules/dnd-sim.mdc`, `log.md`
- **Notes:** 1C+2A — lean primary todo; heavy PHB 2024 / DMG 2024 / MM 2025 combat catalogs under wiki/backlog. Names + status + `cap.*` blockers only (no rule text). Phase 5.0 checked off. Next PR still 1.2.

## [2026-07-12] ingest | Damage Modifiers Lab seed encounter

- **Sources:** `backend/seed.py` (Lab Floor map, Lab Caster + Ember/Ashen dummies, encounter wiring); `backend/engine/ai/planner.py` (cantrip score floor 1.5)
- **Updated:** `entities/seed-data.md`, `concepts/seed-test-encounters.md` (new), `concepts/dev-workflow.md`, `index.md`, `log.md`
- **Notes:** Phase 1.1 CombatView verification encounter. Smoke with `-e "Damage Modifiers Lab" -s 40 -d 2`. Magic Missile auto_hit still unimplemented — lab uses Spiritual Weapon for force immune.

## [2026-07-12] ingest | Post-merge sync rule + Magic Missile auto_hit kind

- **Sources:** `.cursor/rules/post-merge-sync.mdc`; `_spell_kind` → `auto_hit`; CombatView floating damage for auto_hit
- **Updated:** `dnd-sim.mdc`, `concepts/dev-workflow.md`, `concepts/event-schema.md`, `log.md`
- **Notes:** After merge, agents checkout main and pull. Magic Missile emits `spell_kind: auto_hit` so canvas shows damage labels without a fake d20.

## [2026-07-12] ingest | Magic Missile auto_hit + lab swap

- **Sources:** `combat.py` auto_hit branch; `seed.py` Damage Modifiers Lab; `todo.md` 1.3 partial
- **Updated:** `concepts/spell-system.md`, `concepts/seed-test-encounters.md`, `entities/seed-data.md`, `backlog/open-priorities.md`, `log.md`
- **Notes:** Magic Missile darts auto-deal force damage (modifiers applied). Lab uses Magic Missile instead of Spiritual Weapon. Phase 1.3 Magic Missile checked off inline; other 1.3 stubs remain. Next PR still 1.2.

## [2026-07-11] ingest | Zone immunity still logs aoe_damage

- **Sources:** Bugbot finding on PR #46 — no-save zone ticks skipped events when immunity zeroed damage
- **Updated:** `combat.py` `_apply_zone_damage` / `_log_saving_throw` / spell save descriptions; tests
- **Notes:** Post-mod 0 damage still emits log with `immune` note so combat log matches the scrubbed tick.

## [2026-07-11] ingest | Pre-merge Bugbot + architecture review rule

- **Sources:** `.cursor/rules/pre-merge-review.mdc` (new); `dnd-sim.mdc` pointer
- **Updated:** `concepts/dev-workflow.md`, `log.md`
- **Notes:** Before merging a PR, agents must run Bugbot and a separate architecture review against coupling invariants. Not required at PR open.

## [2026-07-11] ingest | Phase 1.1 damage modifiers all paths

- **Sources:** codebase (`combat_helpers.apply_damage_modifiers`, `_deal_damage`, OA, bonus, spells/zones); `todo.md` 1.1 checked
- **Updated:** `backlog/open-priorities.md`, `synthesis.md`, `concepts/coupling-and-invariants.md`, `concepts/event-schema.md`, `concepts/frontend-replay.md`, `concepts/spell-system.md`
- **Notes:** Resist/vuln/immune now on spell, zone, OA, and bonus damage (not weapons-only). Log/details use post-mod amounts + notes. Documented combat log ↔ canvas honesty invariant. Next: Phase 1.2 monster saves.

## [2026-07-11] ingest | Prototype = full combat first

- **Sources:** `raw/todo.md` (reprioritize: full combat + local UX in prototype; Docker/Postgres post-prototype)
- **Updated:** `backlog/open-priorities.md`, `sources/todo-summary.md`, `synthesis.md`, `dnd-sim.mdc`
- **Notes:** Old Phase 7 combat catalogue is now prototype Phase 5. Containerization deferred until local combat is complete.

## [2026-07-11] ingest | 5e 2024 combat scope

- **Sources:** `raw/todo.md` (product goal + Phase 7; out-of-scope narrowed to non-combat)
- **Updated:** `backlog/open-priorities.md`, `sources/todo-summary.md`, `synthesis.md`, `concepts/spell-system.md`
- **Notes:** Target is full 2024 **combat** fidelity with documented streamlining exceptions. Social/exploration remain out of scope. Feats/styles/Metamagic/Haste/etc. moved from “won’t do” to Phase 7.

## [2026-07-11] ingest | Todo roadmap rewrite

- **Sources:** `raw/todo.md` (full rewrite), codebase audit (damage paths, save_dc, xfails, unused run history)
- **Updated:** `backlog/open-priorities.md`, `sources/todo-summary.md`, `synthesis.md`
- **Notes:** Replaced sprawling P0–P7 / spell-table backlog with ordered Phase 1–6 product roadmap. Next work: Phase 1.1 damage modifiers on all paths.

## [2026-07-08] ingest | Deep architecture review

- **Sources:** Full codebase read (backend engine, API, models, frontend CombatView/replay modules)
- **Created:** `concepts/system-architecture`, `data-model`, `event-schema`, `frontend-architecture`, `combat-replay-pipeline`, `coupling-and-invariants`, `testing`; `entities/fastapi-layer`, `grid-map`, `features-registry`, `seed-data`
- **Expanded:** `combat-runner`, `action-hierarchy`, `overview`, `synthesis`, `index`, `raw/MANIFEST.md`
- **Notes:** Wiki now suitable as primary onboarding for agents; verify test counts with `pytest` when stale

## [2026-07-08] ingest | Initial bootstrap

- **Sources:** `raw/todo.md`, `raw/dnd-sim.mdc`, `raw/README.md`, `raw/MANIFEST.md`
- **Created:** `index.md`, `overview.md`, `synthesis.md`, all `concepts/*`, `entities/*`, `backlog/open-priorities.md`, `sources/todo-summary.md`, `SCHEMA.md`
- **Notes:** First compile of Karpathy LLM Wiki pattern for dnd-sim. Backlog mirrors `todo.md` as of Jul 2026; re-ingest when root `todo.md` changes materially.

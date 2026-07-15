---
type: backlog
title: Open priorities
description: Prototype = full combat locally; infra after
tags: [backlog, priorities]
updated: 2026-07-14
sources: [todo.md]
---

# Open priorities

**Source of truth:** `raw/todo.md`. Work **top to bottom**.

**Full rules inventory:** [[rules-coverage]] (hub) — open only when doing Phase 5 / catalogue work, plus **one** domain catalog.

## Staging

| Stage | Focus |
|-------|--------|
| **Prototype** | Full **5e 2024 combat** + usable local UX (SQLite). Phases 1–7. |
| **Post-prototype** | Docker, Postgres, workers, deploy, **map environmental factors (P6 / `cap.map_environment`)** — **only after** prototype exit. (P6 is post-prototype; prototype **Phase 6** is Local UX.) |

## Prototype phases

1. **Correctness** — resist/vuln all paths (done); monster saves (done); **1.3–1.7** done; stored debuffs  
2. **Control** — repeat saves; Slow; conditions; reaction damage spells; Dominate  
3. **Encounter identity** — Pack Tactics/flank; monster redirect reactions; trait damage riders; legendary; Magic Resistance; weapon range  
4. **Engine polish** — event logging; remaining stubs; pathfinding; stalemates; Bardic Inspiration; AI trade-offs (incl. per-ray EV dart targeting); **PHB 2024 actions** (Study, Utilize, Help); **AI branching lookahead** (`cap.ai_lookahead`) 
5. **Full 2024 combat** — engine capabilities then content (see below)  
6. **Local UX** — shortbow, labels, run history, placement, map editor, BA feedback, initiative tie order  
7. **Local quality** — integration tests, TestClient, coverage, README (no Docker)

### Phase 5 (systems spine)

See `todo.md` Phase 5 and [[engine-capabilities]]. Order: special effects → conditions → traits → monster actions/reactions → legendary/lair → reaction spells → economy transformers → summons/transforms/options/**dynamic hostility** → weapon mastery → styles/feats → subclass kits + **PC Personality** → magic items → catalog seeding (**5.13**).

Coverage bar: capability matrix `Done`/`Exception`; every PHB class seeded; no silent spell stubs; MM pattern exemplars; representative DMG items.

## Post-prototype

Docker · PostgreSQL · Alembic baseline · background queue · deploy/CD · **map environmental factors** (P6 / `cap.map_environment`)

## Next PR

**Phase 1.4** — stored debuff effects on rolls/heals/attacks (`speed_reduction_ft`, `prevent_healing`, disadvantage/penalty dice, `bestow_curse`).

**Done:** Phase **1.3** common spell special-effects ([#58](https://github.com/clay10pruitt/dnd-sim/issues/58)) — `multi_ray`, `push`, `teleport`, `sleep_hp_pool`, `heavily_obscured`; Magic Missile dart split + `ray_targets`.

**Done:** Phase **1.5–1.7** post-#125 fixes ([#126](https://github.com/clay10pruitt/dnd-sim/issues/126)–[#128](https://github.com/clay10pruitt/dnd-sim/issues/128)).

**Done:** Phase **1.2** monster save actions ([#57](https://github.com/clay10pruitt/dnd-sim/issues/57)); Phase **5.0** rules-coverage catalogs (tracking only).


## GitHub roadmap mirror

Human-readable issue tree (hierarchy 1B). Leaf open checkboxes in `todo.md` link to issues as `(#N)`.

| Level | Issues |
|-------|--------|
| L0 epic | [#48](https://github.com/clay10pruitt/dnd-sim/issues/48) Prototype: full 2024 combat locally |
| L1 phases | [#49](https://github.com/clay10pruitt/dnd-sim/issues/49)–[#55](https://github.com/clay10pruitt/dnd-sim/issues/55) (Phases 1–7) |
| Phase 5 | [#53](https://github.com/clay10pruitt/dnd-sim/issues/53) + area epics [#106](https://github.com/clay10pruitt/dnd-sim/issues/106)–[#110](https://github.com/clay10pruitt/dnd-sim/issues/110); 12 class children [#111](https://github.com/clay10pruitt/dnd-sim/issues/111)–[#122](https://github.com/clay10pruitt/dnd-sim/issues/122) |
| Post-prototype | [#56](https://github.com/clay10pruitt/dnd-sim/issues/56) + P1–P6 [#101](https://github.com/clay10pruitt/dnd-sim/issues/101)–[#105](https://github.com/clay10pruitt/dnd-sim/issues/105), [#131](https://github.com/clay10pruitt/dnd-sim/issues/131) |

**Sync:** `.cursor/rules/todo-github-sync.mdc` — keep `todo.md` checkboxes and GitHub leaves aligned. Do not invent parallel backlogs.

## Related

- [[rules-coverage]]
- [[sources/todo-summary]]
- [[synthesis]]
- [[concepts/seed-test-encounters]]

---
type: source
title: todo.md summary
description: Prototype full combat locally; rules-coverage hub for catalogs
tags: [source, backlog, todo]
updated: 2026-07-14
sources: [todo.md]
---

# Source: todo.md

**Raw path:** `raw/todo.md` → `../todo.md`

## Role

Ordered roadmap. **Prototype** = complete 5e 2024 **combat** + local UX (rules-first — seed is verification harness). **Post-prototype** = containerization, hosting, and map environmental factors (`cap.map_environment`).

**Heavy inventory** (classes, spells, MM, items, engine capabilities) lives under [[backlog/rules-coverage]] — not duplicated wholesale into `todo.md`.

## Structure

| Section | Contents |
|---------|----------|
| Product goal | 2024 combat; fidelity rule; prototype vs post-prototype; agent loading rule; coverage bar |
| Phases 1–4 | Correctness → control → encounter identity → engine polish |
| Phase 5 | Capability milestones 5.0–5.13 linking `cap.*` IDs + catalogs |
| Phases 6–7 | Local UX + local test/docs quality |
| Post-prototype | Docker, Postgres, workers, deploy, map environmental factors (P6) |
| Out of scope | Non-combat pillars; rule-text copies; every-MM-before-systems; infra-before-combat |

## Agent rule

- Normal work: `todo.md` + [[backlog/open-priorities]] only.
- Phase 5 / catalogue: also [[backlog/rules-coverage]] + one catalog.
- Do not start Docker/Postgres/deploy while Phases 1–5 combat work is unfinished, unless the user explicitly asks.

## Related

- [[backlog/open-priorities]]
- [[backlog/rules-coverage]]
- [[synthesis]]

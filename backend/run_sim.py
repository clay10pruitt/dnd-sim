#!/usr/bin/env python3
"""
Headless combat runner — no HTTP or frontend required.

Usage:
    python run_sim.py                                  # list all encounters
    python run_sim.py --encounter "Tier III"           # run by name
    python run_sim.py --encounter 1                    # run by ID
    python run_sim.py -e "Tier III" -s 42 -d 2
    python run_sim.py -e "Tier III" --rounds-only   # quiet: round headers + summary only
"""
from __future__ import annotations

import argparse
import random
import sys
from collections import defaultdict

from database import SessionLocal
from engine.combat import CombatRunner
from models.encounter import CombatRun, Encounter

_EVENT_PREFIX: dict[str, str] = {
    "round_start":          "---",
    "initiative":           "  >>",
    "move":                 "  ->",
    "attack":               "  **",
    "opportunity_attack":   "  !!",
    "death":                "  XX",
    "spell_cast":           "  ~~",
    "saving_throw":         "  SV",
    "zone_created":         "  Z+",
    "zone_removed":         "  Z-",
    "bonus_action":         "  +",
    "off_hand_attack":      "  +*",
    "reaction":             "  [R]",
    "use_feature":          "  [F]",
    "disengage":            "  [D]",
    "dodge":                "  [O]",
    "dash":                 "  >>",
    "grapple":              "  [G]",
    "shove":                "  [S]",
    "hide":                 "  [H]",
    "search":               "  [?]",
    "skip":                 "  .",
    "death_save":           "  DS",
    "combat_end":           "===",
}


def _fmt(ev) -> str:
    prefix = _EVENT_PREFIX.get(ev.event_type, "  ?")
    return f"{prefix}  {ev.description}"


def list_encounters(db) -> None:
    encounters = db.query(Encounter).order_by(Encounter.id).all()
    if not encounters:
        print("No encounters found. Run:  cd backend && python seed.py --reset")
        return
    print("\nAvailable encounters:")
    for enc in encounters:
        print(f"  [{enc.id:2d}]  {enc.name}")
    print()


def run_encounter(
    name_or_id: str | int,
    seed: int | None,
    difficulty: int,
    rounds_only: bool,
) -> None:
    db = SessionLocal()
    try:
        # Resolve encounter by name or numeric ID
        raw = str(name_or_id)
        if raw.isdigit():
            enc = db.get(Encounter, int(raw))
        else:
            enc = db.query(Encounter).filter(Encounter.name == raw).first()

        if enc is None:
            print(f"\nEncounter not found: {name_or_id!r}\n")
            list_encounters(db)
            sys.exit(1)

        _seed = seed if seed is not None else random.randint(0, 2**32 - 1)
        print(f"\n{'='*64}")
        print(f"  Encounter  : {enc.name}")
        print(f"  Seed       : {_seed}")
        print(f"  Difficulty : {['', 'Simple', 'Tactical'][difficulty]}")
        print(f"{'='*64}\n")

        run = CombatRun(
            encounter_id=enc.id,
            seed=_seed,
            difficulty=difficulty,
            status="pending",
        )
        db.add(run)
        db.commit()
        db.refresh(run)

        runner = CombatRunner(db, run)
        runner.execute()
        db.refresh(run)

        # Print log
        kills: dict[str, list[str]] = defaultdict(list)
        rounds_seen: set[int] = set()

        for ev in run.events:
            if ev.event_type == "round_start" and ev.round_number > 0:
                rounds_seen.add(ev.round_number)
                print(f"\n[ Round {ev.round_number} ]")
                if rounds_only:
                    continue

            if ev.event_type == "death" and ev.details:
                victim = ev.details.get("subject_name", "?")
                killer = ev.actor_name or "?"
                kills[killer].append(victim)

            if not rounds_only:
                print(_fmt(ev))

        total_rounds = max(rounds_seen) if rounds_seen else 0
        print(f"\n{'='*64}")
        print(f"  Status  : {run.status}")
        print(f"  Rounds  : {total_rounds}")
        if kills:
            print("  Kills   :")
            for killer, victims in sorted(kills.items()):
                print(f"    {killer}: {', '.join(victims)}")
        print(f"{'='*64}\n")

    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run a D&D 5E combat encounter headlessly (no UI or HTTP required).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--encounter", "-e", default=None,
        help="Encounter name or ID. Omit to list all encounters.",
    )
    parser.add_argument(
        "--seed", "-s", type=int, default=None,
        help="Random seed for reproducible runs (default: random).",
    )
    parser.add_argument(
        "--difficulty", "-d", type=int, default=1, choices=[1, 2],
        help="AI difficulty: 1=Simple, 2=Tactical (default: 1).",
    )
    parser.add_argument(
        "--rounds-only", action="store_true",
        help="Print only round headers and final summary (quiet mode).",
    )
    args = parser.parse_args()

    if args.encounter is None:
        db = SessionLocal()
        try:
            list_encounters(db)
        finally:
            db.close()
        return

    run_encounter(
        name_or_id=args.encounter,
        seed=args.seed,
        difficulty=args.difficulty,
        rounds_only=args.rounds_only,
    )


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Add Feasibility column to catalog markdown tables. Run from repo root.

``--force`` strips and regenerates Feasibility from Status/Needs/Notes.
OOS rows default to ``—`` (product scope, not architecture Impossible).
Exception rows honor Hard notes and cap heuristics before blanket Impossible keywords.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# Broad / multi-hook capabilities — rows blocked primarily on these stay Moderate or Hard.
BROAD_CAPS = {
    "cap.summons",
    "cap.transforms",
    "cap.economy_transformers",
    "cap.metamagic",
    "cap.subclass_kits",
    "cap.feats",
    "cap.legendary",
    "cap.lair",
    "cap.recharge",
}

HARD_NAMES = {
    "Time Stop",
    "Wild Magic Sorcery",
    "Diviner",
    "Beholder",
    "Wish",
}

IMPOSSIBLE_NAMES = {
    "Friends",
    "Prestidigitation",
    "Suggestion",
    "Detect Thoughts",
    "Simulacrum",
    "Luck Blade",
}

HARD_CAPS = {
    "cap.dynamic_hostility",
}

HARD_NOTES = ("design spike", "may exception", "approximation")
BOUNDED_REDESIGN_NOTES = (
    "subset",
    "predefined",
    "bounded exception",
    "stays exception",
    "implementable",
)
IMPOSSIBLE_NOTES = (
    "open-ended",
    "wish-like",
    "subjective",
    "player-defined",
    "illusion narrative",
    "no social",
    "exploration",
    "ability checks",
)
OOS_IMPOSSIBLE_WORDS = (
    "open-ended",
    "wish-like",
    "subjective",
    "player-defined",
    "illusion narrative",
    "no social",
    "social",
    "ability checks",
    "exploration",
    "skills",
    "ritual",
    "telepathy",
)


def parse_caps(needs: str) -> set[str]:
    if not needs or needs.strip() in ("—", "-"):
        return set()
    return set(re.findall(r"cap\.\w+", needs))


def _note_has_word(notes_l: str, keyword: str) -> bool:
    for match in re.finditer(rf"\b{re.escape(keyword)}\b", notes_l):
        start = match.start()
        prefix = notes_l[max(0, start - 6) : start]
        if re.search(r"\bnot\s+$", prefix):
            continue
        return True
    return False


def _oos_impossible_match(notes_l: str) -> bool:
    if any(k in notes_l for k in BOUNDED_REDESIGN_NOTES):
        return False
    if "non-combat" in notes_l or "downtime" in notes_l or "no combat model" in notes_l:
        return True
    if _note_has_word(notes_l, "exploration") and any(
        k in notes_l for k in ("leaning", "escape")
    ):
        return False
    return any(_note_has_word(notes_l, k) for k in OOS_IMPOSSIBLE_WORDS)


def _impossible_notes_match(notes_l: str) -> bool:
    if any(k in notes_l for k in BOUNDED_REDESIGN_NOTES):
        return False
    return any(_note_has_word(notes_l, k) for k in IMPOSSIBLE_NOTES)


def _cap_feasibility(status: str, caps: set[str], notes: str) -> str:
    notes_l = notes.lower()
    if caps == HARD_CAPS:
        return "Hard"
    if "bounded exception" in notes_l:
        return "Moderate"
    if "cap.dynamic_hostility" in caps:
        if "cap.spell_options" in caps:
            return "Moderate"
        return "Hard"
    if (
        len(caps) >= 2
        and "cap.transforms" in caps
        and "cap.spell_options" in caps
        and any(k in notes_l for k in ("subset", "predefined", "combat-duration"))
    ):
        return "Hard"
    if caps & BROAD_CAPS:
        return "Moderate"
    if len(caps) >= 2:
        return "Moderate"
    if not caps:
        if status == "Partial":
            return "Easy"
        simple_keywords = (
            "hp bump",
            "ac bonus",
            "temp hp",
            "zone",
            "difficult",
            "terrain",
            "revive",
            "prone terrain",
            "forced move",
            "end spells",
        )
        if any(k in notes_l for k in simple_keywords):
            return "Moderate"
        if status == "Missing":
            if any(k in notes_l for k in ("social", "charm/frighten", "zone", "terrain")):
                return "Moderate"
            return "Easy"
        if status == "Stub":
            return "Moderate"
        return "Easy"
    return "Easy"


def feasibility(name: str, status: str, needs: str, notes: str) -> str:
    status = status.strip()
    notes_l = notes.lower()
    caps = parse_caps(needs)

    if status == "Done":
        return "—"

    if status == "Exception":
        if not caps and needs.strip() in ("—", "-", ""):
            return "—"
        if name in IMPOSSIBLE_NAMES:
            return "Impossible"
        if name in HARD_NAMES or any(k in notes_l for k in HARD_NOTES):
            return "Hard"
        if any(k in notes_l for k in ("too large", "unimplementable")):
            return "Impossible"
        return _cap_feasibility(status, caps, notes)

    if status == "OOS":
        if name in IMPOSSIBLE_NAMES:
            return "Impossible"
        if "cap.map_environment" in needs or "map layer" in notes_l:
            return "Hard"
        if _note_has_word(notes_l, "movement") or _note_has_word(notes_l, "vision"):
            return "Easy"
        if _oos_impossible_match(notes_l):
            return "Impossible"
        return "—"

    if name in IMPOSSIBLE_NAMES or _impossible_notes_match(notes_l):
        return "Impossible"

    if name in HARD_NAMES or any(k in notes_l for k in HARD_NOTES):
        return "Hard"

    return _cap_feasibility(status, caps, notes)


def transform_table_block(lines: list[str]) -> list[str]:
    if not lines:
        return lines
    header = lines[0]
    cols = [c.strip() for c in header.strip("|").split("|")]
    name_col = cols[0] if cols else "Name"

    if name_col.lower() == "pattern":
        if "Feasibility" in header:
            return lines
        new_header = "| Pattern | Capability | Feasibility | Exemplar target | Status |"
        new_sep = "|---------|------------|-------------|-----------------|--------|"
        out = [new_header, new_sep]
        for line in lines[2:]:
            if not line.startswith("|"):
                out.append(line)
                continue
            parts = [p.strip() for p in line.strip("|").split("|")]
            if len(parts) < 4:
                out.append(line)
                continue
            pattern, cap, exemplar, status = parts[0], parts[1], parts[2], parts[3]
            caps = parse_caps(cap)
            if status.strip() == "Done":
                feas = "—"
            elif caps & BROAD_CAPS or len(caps) >= 2:
                feas = "Moderate"
            else:
                feas = "Easy"
            out.append(f"| {pattern} | {cap} | {feas} | {exemplar} | {status} |")
        return out

    if "Feasibility" in header:
        return lines

    if "Status" not in header or "Needs" not in header:
        return lines

    if name_col.lower() == "concern":
        return lines

    new_header = f"| {name_col} | Status | Needs | Feasibility | Notes |"
    new_sep = "|" + "|".join(["---"] * 5) + "|"
    out = [new_header, new_sep]

    for line in lines[2:]:
        if not line.startswith("|"):
            out.append(line)
            continue
        parts = [p.strip() for p in line.strip("|").split("|")]
        if len(parts) < 3:
            out.append(line)
            continue
        if len(parts) == 3:
            name, status, needs = parts[0], parts[1], parts[2]
            notes = ""
        else:
            name, status, needs, notes = parts[0], parts[1], parts[2], " | ".join(parts[3:])
        feas = feasibility(name, status, needs, notes)
        out.append(f"| {name} | {status} | {needs} | {feas} | {notes} |")

    return out


def strip_feasibility_column(text: str) -> str:
    """Remove Feasibility column so tables can be regenerated."""
    lines = text.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("|") and "Feasibility" in line and i + 1 < len(lines):
            cols = [c.strip() for c in line.strip("|").split("|")]
            try:
                fi = cols.index("Feasibility")
            except ValueError:
                out.append(line)
                i += 1
                continue
            keep = [i for i in range(len(cols)) if i != fi]
            out.append("|" + "|".join(cols[j] for j in keep) + "|")
            i += 1
            while i < len(lines) and lines[i].startswith("|"):
                parts = [p.strip() for p in lines[i].strip("|").split("|")]
                if len(parts) == len(cols):
                    out.append("|" + "|".join(parts[j] for j in keep) + "|")
                else:
                    out.append(lines[i])
                i += 1
            continue
        out.append(line)
        i += 1
    return "\n".join(out) + "\n"


def process_file(path: Path, *, force: bool = False) -> None:
    text = path.read_text()
    if force:
        text = strip_feasibility_column(text)
    lines = text.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("|") and i + 1 < len(lines) and lines[i + 1].startswith("|"):
            block = [line, lines[i + 1]]
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                block.append(lines[i])
                i += 1
            out.extend(transform_table_block(block))
            continue
        out.append(line)
        i += 1
    path.write_text("\n".join(out) + "\n")


def main() -> int:
    force = "--force" in sys.argv
    root = Path(__file__).resolve().parents[1]
    catalogs = [
        root / "wiki/backlog/catalog-spells.md",
        root / "wiki/backlog/catalog-classes.md",
        root / "wiki/backlog/catalog-features-feats.md",
        root / "wiki/backlog/catalog-conditions.md",
        root / "wiki/backlog/catalog-monsters.md",
        root / "wiki/backlog/catalog-items.md",
    ]
    for p in catalogs:
        process_file(p, force=force)
        print(f"updated {p.relative_to(root)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

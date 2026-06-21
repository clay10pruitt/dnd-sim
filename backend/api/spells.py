from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import get_db
from models.spell import Spell
from schemas.spell import SpellCreate, SpellResponse, SpellUpdate

router = APIRouter(prefix="/spells", tags=["spells"])

DbDep = Annotated[Session, Depends(get_db)]


@router.get("/", response_model=list[SpellResponse])
def list_spells(
    db: DbDep,
    level: int | None = Query(None, ge=0, le=9),
    pc_class: str | None = Query(None),
    tag: str | None = Query(None),
    source: str | None = Query(None),
):
    q = db.query(Spell)
    if level is not None:
        q = q.filter(Spell.level == level)
    spells = q.order_by(Spell.level, Spell.name).all()

    if pc_class:
        pc_class_lower = pc_class.lower()
        spells = [s for s in spells if s.classes and pc_class_lower in s.classes]
    if tag:
        spells = [s for s in spells if s.tags and tag in s.tags]
    if source:
        spells = [s for s in spells if s.source == source]
    return spells


@router.get("/{spell_id}", response_model=SpellResponse)
def get_spell(spell_id: int, db: DbDep):
    spell = db.get(Spell, spell_id)
    if not spell:
        raise HTTPException(status_code=404, detail="Spell not found")
    return spell


@router.post("/", response_model=SpellResponse, status_code=201)
def create_spell(body: SpellCreate, db: DbDep):
    existing = db.query(Spell).filter_by(name=body.name).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"Spell '{body.name}' already exists")
    spell = Spell(**body.model_dump())
    db.add(spell)
    db.commit()
    db.refresh(spell)
    return spell


@router.put("/{spell_id}", response_model=SpellResponse)
def update_spell(spell_id: int, body: SpellUpdate, db: DbDep):
    spell = db.get(Spell, spell_id)
    if not spell:
        raise HTTPException(status_code=404, detail="Spell not found")
    if spell.source == "2024_PHB":
        raise HTTPException(status_code=403, detail="2024 PHB spells are read-only. Create a custom spell instead.")
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(spell, field, value)
    db.commit()
    db.refresh(spell)
    return spell


@router.delete("/{spell_id}", status_code=204)
def delete_spell(spell_id: int, db: DbDep):
    spell = db.get(Spell, spell_id)
    if not spell:
        raise HTTPException(status_code=404, detail="Spell not found")
    if spell.source == "2024_PHB":
        raise HTTPException(status_code=403, detail="2024 PHB spells cannot be deleted.")
    db.delete(spell)
    db.commit()

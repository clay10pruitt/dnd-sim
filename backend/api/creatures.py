from typing import Annotated, Union

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models.creature import Creature
from schemas.creature import CreatureResponse, MonsterCreate, MonsterUpdate, PCCreate, PCUpdate

router = APIRouter(prefix="/creatures", tags=["creatures"])

DbDep = Annotated[Session, Depends(get_db)]


@router.get("/", response_model=list[CreatureResponse])
def list_creatures(db: DbDep, creature_type: str | None = None):
    q = db.query(Creature)
    if creature_type:
        q = q.filter(Creature.creature_type == creature_type)
    return q.all()


@router.get("/{creature_id}", response_model=CreatureResponse)
def get_creature(creature_id: int, db: DbDep):
    creature = db.get(Creature, creature_id)
    if not creature:
        raise HTTPException(status_code=404, detail="Creature not found")
    return creature


@router.post("/pc", response_model=CreatureResponse, status_code=201)
def create_pc(body: PCCreate, db: DbDep):
    creature = Creature(**body.model_dump())
    db.add(creature)
    db.commit()
    db.refresh(creature)
    return creature


@router.put("/pc/{creature_id}", response_model=CreatureResponse)
def update_pc(creature_id: int, body: PCUpdate, db: DbDep):
    creature = db.get(Creature, creature_id)
    if not creature or creature.creature_type != "pc":
        raise HTTPException(status_code=404, detail="PC not found")
    for k, v in body.model_dump().items():
        setattr(creature, k, v)
    db.commit()
    db.refresh(creature)
    return creature


@router.post("/monster", response_model=CreatureResponse, status_code=201)
def create_monster(body: MonsterCreate, db: DbDep):
    creature = Creature(**body.model_dump())
    db.add(creature)
    db.commit()
    db.refresh(creature)
    return creature


@router.put("/monster/{creature_id}", response_model=CreatureResponse)
def update_monster(creature_id: int, body: MonsterUpdate, db: DbDep):
    creature = db.get(Creature, creature_id)
    if not creature or creature.creature_type != "monster":
        raise HTTPException(status_code=404, detail="Monster not found")
    for k, v in body.model_dump().items():
        setattr(creature, k, v)
    db.commit()
    db.refresh(creature)
    return creature


@router.delete("/{creature_id}", status_code=204)
def delete_creature(creature_id: int, db: DbDep):
    creature = db.get(Creature, creature_id)
    if not creature:
        raise HTTPException(status_code=404, detail="Creature not found")
    db.delete(creature)
    db.commit()

import logging
import random
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from engine.combat import CombatRunner
from models.encounter import CombatRun, Encounter, EncounterCreature
from schemas.encounter import (
    CombatRunCreate,
    CombatRunPatch,
    CombatRunResponse,
    EncounterCreate,
    EncounterResponse,
    EncounterUpdate,
)

router = APIRouter(tags=["encounters"])
logger = logging.getLogger(__name__)

DbDep = Annotated[Session, Depends(get_db)]


# ---------------------------------------------------------------------------
# Encounters
# ---------------------------------------------------------------------------

@router.get("/encounters", response_model=list[EncounterResponse])
def list_encounters(db: DbDep):
    return db.query(Encounter).all()


@router.get("/encounters/{encounter_id}", response_model=EncounterResponse)
def get_encounter(encounter_id: int, db: DbDep):
    enc = db.get(Encounter, encounter_id)
    if not enc:
        raise HTTPException(status_code=404, detail="Encounter not found")
    return enc


@router.post("/encounters", response_model=EncounterResponse, status_code=201)
def create_encounter(body: EncounterCreate, db: DbDep):
    enc = Encounter(name=body.name, map_id=body.map_id)
    db.add(enc)
    db.flush()
    for cp in body.creature_placements:
        db.add(EncounterCreature(encounter_id=enc.id, **cp.model_dump()))
    db.commit()
    db.refresh(enc)
    return enc


@router.put("/encounters/{encounter_id}", response_model=EncounterResponse)
def update_encounter(encounter_id: int, body: EncounterUpdate, db: DbDep):
    enc = db.get(Encounter, encounter_id)
    if not enc:
        raise HTTPException(status_code=404, detail="Encounter not found")
    if body.name is not None:
        enc.name = body.name
    if body.map_id is not None:
        enc.map_id = body.map_id
    if body.creature_placements is not None:
        for cp in enc.creature_placements:
            db.delete(cp)
        db.flush()
        for cp in body.creature_placements:
            db.add(EncounterCreature(encounter_id=enc.id, **cp.model_dump()))
    db.commit()
    db.refresh(enc)
    return enc


@router.delete("/encounters/{encounter_id}", status_code=204)
def delete_encounter(encounter_id: int, db: DbDep):
    enc = db.get(Encounter, encounter_id)
    if not enc:
        raise HTTPException(status_code=404, detail="Encounter not found")
    db.delete(enc)
    db.commit()


# ---------------------------------------------------------------------------
# Combat Runs
# ---------------------------------------------------------------------------

@router.post("/runs", response_model=CombatRunResponse, status_code=201)
def create_run(body: CombatRunCreate, background_tasks: BackgroundTasks, db: DbDep):
    seed = body.seed if body.seed is not None else random.randint(0, 2**32 - 1)
    run = CombatRun(
        encounter_id=body.encounter_id,
        seed=seed,
        ai_mode=body.ai_mode,
        difficulty=body.difficulty,
        status="pending",
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    # Execute synchronously for simplicity in prototyping.
    # For production, move to a background task or worker.
    try:
        runner = CombatRunner(db, run)
        runner.execute()
    except Exception as e:
        logger.exception("Combat run %d failed: %s", run.id, e)
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    db.refresh(run)
    return run


@router.get("/runs/{run_id}", response_model=CombatRunResponse)
def get_run(run_id: int, db: DbDep):
    run = db.get(CombatRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.get("/encounters/{encounter_id}/runs", response_model=list[CombatRunResponse])
def list_runs_for_encounter(encounter_id: int, db: DbDep):
    return db.query(CombatRun).filter(CombatRun.encounter_id == encounter_id).all()


@router.patch("/runs/{run_id}", response_model=CombatRunResponse)
def patch_run(run_id: int, body: CombatRunPatch, db: DbDep):
    """
    Update ai_mode mid-run and/or supply a pending_action for manual mode.
    If a pending_action is submitted and the run is paused, resume combat.
    """
    run = db.get(CombatRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    if run.status == "complete":
        raise HTTPException(status_code=400, detail="Run is already complete")

    if body.ai_mode is not None:
        run.ai_mode = body.ai_mode
    if body.pending_action is not None:
        run.pending_action = body.pending_action

    db.commit()

    # If the run was paused and we have a pending action, resume it
    if run.status == "paused" and run.pending_action:
        try:
            runner = CombatRunner(db, run)
            runner.execute()
        except Exception as e:
            logger.exception("Combat run %d resume failed: %s", run.id, e)
            db.rollback()
            raise HTTPException(status_code=500, detail=str(e))

    db.refresh(run)
    return run

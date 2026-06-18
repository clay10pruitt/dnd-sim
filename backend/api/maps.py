from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models.map import Map, MapObject, TerrainCell
from schemas.map import MapCreate, MapResponse, MapUpdate

router = APIRouter(prefix="/maps", tags=["maps"])

DbDep = Annotated[Session, Depends(get_db)]


@router.get("/", response_model=list[MapResponse])
def list_maps(db: DbDep):
    return db.query(Map).all()


@router.get("/{map_id}", response_model=MapResponse)
def get_map(map_id: int, db: DbDep):
    m = db.get(Map, map_id)
    if not m:
        raise HTTPException(status_code=404, detail="Map not found")
    return m


@router.post("/", response_model=MapResponse, status_code=201)
def create_map(body: MapCreate, db: DbDep):
    m = Map(name=body.name, width=body.width, height=body.height)
    db.add(m)
    db.flush()

    for obj in body.objects:
        db.add(MapObject(map_id=m.id, **obj.model_dump()))
    for tc in body.terrain_cells:
        db.add(TerrainCell(map_id=m.id, **tc.model_dump()))

    db.commit()
    db.refresh(m)
    return m


@router.put("/{map_id}", response_model=MapResponse)
def update_map(map_id: int, body: MapUpdate, db: DbDep):
    m = db.get(Map, map_id)
    if not m:
        raise HTTPException(status_code=404, detail="Map not found")

    if body.name is not None:
        m.name = body.name
    if body.width is not None:
        m.width = body.width
    if body.height is not None:
        m.height = body.height

    if body.objects is not None:
        for obj in m.objects:
            db.delete(obj)
        db.flush()
        for obj in body.objects:
            db.add(MapObject(map_id=m.id, **obj.model_dump()))

    if body.terrain_cells is not None:
        for tc in m.terrain_cells:
            db.delete(tc)
        db.flush()
        for tc in body.terrain_cells:
            db.add(TerrainCell(map_id=m.id, **tc.model_dump()))

    db.commit()
    db.refresh(m)
    return m


@router.delete("/{map_id}", status_code=204)
def delete_map(map_id: int, db: DbDep):
    m = db.get(Map, map_id)
    if not m:
        raise HTTPException(status_code=404, detail="Map not found")
    db.delete(m)
    db.commit()

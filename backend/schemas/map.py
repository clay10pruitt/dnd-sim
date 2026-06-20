from __future__ import annotations

from pydantic import BaseModel, Field


class MapObjectBase(BaseModel):
    label: str | None = None
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    cell_width: int = Field(ge=1, default=1)
    cell_height: int = Field(ge=1, default=1)
    blocks_movement: bool = True
    is_difficult_terrain: bool = False


class MapObjectCreate(MapObjectBase):
    pass


class MapObjectResponse(MapObjectBase):
    id: int
    map_id: int

    model_config = {"from_attributes": True}


class TerrainCellBase(BaseModel):
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    is_difficult_terrain: bool = True


class TerrainCellCreate(TerrainCellBase):
    pass


class TerrainCellResponse(TerrainCellBase):
    id: int
    map_id: int

    model_config = {"from_attributes": True}


class MapCreate(BaseModel):
    name: str
    width: int = Field(ge=1)
    height: int = Field(ge=1)
    objects: list[MapObjectCreate] = Field(default_factory=list)
    terrain_cells: list[TerrainCellCreate] = Field(default_factory=list)


class MapUpdate(BaseModel):
    name: str | None = None
    width: int | None = Field(default=None, ge=1)
    height: int | None = Field(default=None, ge=1)
    objects: list[MapObjectCreate] | None = None
    terrain_cells: list[TerrainCellCreate] | None = None


class MapResponse(BaseModel):
    id: int
    name: str
    width: int
    height: int
    objects: list[MapObjectResponse] = Field(default_factory=list)
    terrain_cells: list[TerrainCellResponse] = Field(default_factory=list)

    model_config = {"from_attributes": True}

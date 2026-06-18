from __future__ import annotations

from typing import Optional
from sqlalchemy import Boolean, Column, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class Map(Base):
    __tablename__ = "maps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)   # number of cells (columns)
    height: Mapped[int] = mapped_column(Integer, nullable=False)  # number of cells (rows)

    objects: Mapped[list[MapObject]] = relationship(
        "MapObject", back_populates="map", cascade="all, delete-orphan"
    )
    terrain_cells: Mapped[list[TerrainCell]] = relationship(
        "TerrainCell", back_populates="map", cascade="all, delete-orphan"
    )


class MapObject(Base):
    """
    An object placed on the map grid.
    Origin (x, y) is the top-left corner; width/height are in grid cells.
    """

    __tablename__ = "map_objects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    map_id: Mapped[int] = mapped_column(Integer, ForeignKey("maps.id"), nullable=False, index=True)
    label: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Position and size in grid cells
    x: Mapped[int] = mapped_column(Integer, nullable=False)
    y: Mapped[int] = mapped_column(Integer, nullable=False)
    cell_width: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    cell_height: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    blocks_movement: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_difficult_terrain: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    map: Mapped[Map] = relationship("Map", back_populates="objects")


class TerrainCell(Base):
    """
    Individual grid cells marked as difficult terrain (independent of objects).
    Only cells explicitly marked are stored; unmarked cells are normal terrain.
    """

    __tablename__ = "terrain_cells"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    map_id: Mapped[int] = mapped_column(Integer, ForeignKey("maps.id"), nullable=False, index=True)
    x: Mapped[int] = mapped_column(Integer, nullable=False)
    y: Mapped[int] = mapped_column(Integer, nullable=False)
    is_difficult_terrain: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    map: Mapped[Map] = relationship("Map", back_populates="terrain_cells")

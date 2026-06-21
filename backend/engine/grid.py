"""
2D grid pathfinding for combat movement.

Rules:
- Each cell is 5ft × 5ft.
- Difficult terrain costs 2 cells of movement to enter (instead of 1).
- Cells occupied by blocking objects are impassable.
- Diagonal movement is allowed (5-10-5 rule: first diagonal = 5ft, second = 10ft, etc.).
  For simplicity in this engine, we use the common optional rule where
  diagonals always cost 1 cell (i.e. Chebyshev distance). The DM can switch
  to strict PHB diagonal costing via the `strict_diagonals` flag.
"""
from __future__ import annotations

import heapq
from dataclasses import dataclass, field


@dataclass(order=True)
class _Node:
    f: float
    g: float = field(compare=False)
    x: int = field(compare=False)
    y: int = field(compare=False)
    parent: _Node | None = field(compare=False, default=None)


class GridMap:
    """
    Lightweight grid built from map data for pathfinding.
    Coordinates: (0,0) = top-left, x increases rightward, y increases downward.
    """

    def __init__(
        self,
        width: int,
        height: int,
        blocked: set[tuple[int, int]],
        difficult: set[tuple[int, int]],
        strict_diagonals: bool = False,
    ):
        self.width = width
        self.height = height
        self.blocked = blocked
        self.difficult = difficult
        self.strict_diagonals = strict_diagonals

    @classmethod
    def from_map_model(cls, map_model, strict_diagonals: bool = False) -> GridMap:
        """Build a GridMap from a SQLAlchemy Map ORM instance."""
        blocked: set[tuple[int, int]] = set()
        difficult: set[tuple[int, int]] = set()

        for obj in map_model.objects:
            for dy in range(obj.cell_height):
                for dx in range(obj.cell_width):
                    cell = (obj.x + dx, obj.y + dy)
                    if obj.blocks_movement:
                        blocked.add(cell)
                    if obj.is_difficult_terrain:
                        difficult.add(cell)

        for tc in map_model.terrain_cells:
            if tc.is_difficult_terrain:
                difficult.add((tc.x, tc.y))

        return cls(map_model.width, map_model.height, blocked, difficult, strict_diagonals)

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def is_passable(self, x: int, y: int) -> bool:
        return self.in_bounds(x, y) and (x, y) not in self.blocked

    def movement_cost(self, x: int, y: int, is_diagonal: bool, diagonal_count: int) -> float:
        """
        Cost in movement cells to enter (x, y).
        - Difficult terrain: ×2
        - Strict diagonal PHB rule: alternating 1/2 cell cost
        """
        base = 1.0
        if is_diagonal:
            if self.strict_diagonals:
                base = 1.0 if diagonal_count % 2 == 1 else 2.0
            else:
                base = 1.0
        if (x, y) in self.difficult:
            base *= 2
        return base

    def neighbors(self, x: int, y: int) -> list[tuple[int, int, bool]]:
        """Return (nx, ny, is_diagonal) for all passable neighbors."""
        results = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = x + dx, y + dy
                if self.is_passable(nx, ny):
                    results.append((nx, ny, dx != 0 and dy != 0))
        return results

    def find_path(
        self,
        start: tuple[int, int],
        goal: tuple[int, int],
        occupied: set[tuple[int, int]] | None = None,
        max_movement: float | None = None,
    ) -> list[tuple[int, int]]:
        """
        A* from start to goal.
        occupied: cells blocked by other creatures (treated as impassable).
        max_movement: if set, only return paths reachable within this movement budget.
        Returns the path as a list of (x, y) cells including start and goal,
        or an empty list if no path exists.
        """
        if occupied is None:
            occupied = set()

        sx, sy = start
        gx, gy = goal

        if not self.is_passable(gx, gy):
            return []

        open_heap: list[_Node] = []
        start_node = _Node(f=0.0, g=0.0, x=sx, y=sy)
        heapq.heappush(open_heap, start_node)

        best_g: dict[tuple[int, int], float] = {(sx, sy): 0.0}
        diagonal_count: dict[tuple[int, int], int] = {(sx, sy): 0}

        while open_heap:
            current = heapq.heappop(open_heap)
            cx, cy = current.x, current.y

            if (cx, cy) == (gx, gy):
                return self._reconstruct(current)

            for nx, ny, is_diag in self.neighbors(cx, cy):
                if (nx, ny) in occupied and (nx, ny) != (gx, gy):
                    continue

                dc = diagonal_count.get((cx, cy), 0) + (1 if is_diag else 0)
                step_cost = self.movement_cost(nx, ny, is_diag, dc)
                tentative_g = current.g + step_cost

                if max_movement is not None and tentative_g > max_movement:
                    continue

                if tentative_g < best_g.get((nx, ny), float("inf")):
                    best_g[(nx, ny)] = tentative_g
                    diagonal_count[(nx, ny)] = dc
                    h = self._heuristic(nx, ny, gx, gy)
                    neighbor_node = _Node(
                        f=tentative_g + h,
                        g=tentative_g,
                        x=nx,
                        y=ny,
                        parent=current,
                    )
                    heapq.heappush(open_heap, neighbor_node)

        return []

    def reachable_cells(
        self,
        start: tuple[int, int],
        max_movement: float,
        occupied: set[tuple[int, int]] | None = None,
    ) -> dict[tuple[int, int], float]:
        """
        Dijkstra flood-fill: return all cells reachable from start within
        max_movement cells of movement, mapped to their minimum movement cost.
        """
        if occupied is None:
            occupied = set()

        dist: dict[tuple[int, int], float] = {start: 0.0}
        heap: list[tuple[float, int, int]] = [(0.0, start[0], start[1])]
        diag_count: dict[tuple[int, int], int] = {start: 0}

        while heap:
            g, cx, cy = heapq.heappop(heap)
            if g > dist.get((cx, cy), float("inf")):
                continue
            for nx, ny, is_diag in self.neighbors(cx, cy):
                if (nx, ny) in occupied:
                    continue
                dc = diag_count.get((cx, cy), 0) + (1 if is_diag else 0)
                cost = g + self.movement_cost(nx, ny, is_diag, dc)
                if cost <= max_movement and cost < dist.get((nx, ny), float("inf")):
                    dist[(nx, ny)] = cost
                    diag_count[(nx, ny)] = dc
                    heapq.heappush(heap, (cost, nx, ny))

        return dist

    @staticmethod
    def _heuristic(x: int, y: int, gx: int, gy: int) -> float:
        # Chebyshev distance (consistent with diagonal movement at cost 1)
        return float(max(abs(x - gx), abs(y - gy)))

    @staticmethod
    def _reconstruct(node: _Node) -> list[tuple[int, int]]:
        path = []
        current: _Node | None = node
        while current is not None:
            path.append((current.x, current.y))
            current = current.parent
        path.reverse()
        return path

    def distance(self, a: tuple[int, int], b: tuple[int, int]) -> float:
        """Chebyshev grid distance (ignores terrain)."""
        return float(max(abs(a[0] - b[0]), abs(a[1] - b[1])))

    def adjacent(self, a: tuple[int, int], b: tuple[int, int]) -> bool:
        """True if a and b are in melee range (adjacent or same cell)."""
        return self.distance(a, b) <= 1

    def smooth_path(self, path: list[tuple[int, int]]) -> list[tuple[int, int]]:
        """
        String-pull the path: greedily skip intermediate waypoints that are
        in line of sight of the current anchor, producing the fewest bends
        needed to traverse the route without crossing blocked cells.
        """
        if len(path) <= 2:
            return list(path)

        result: list[tuple[int, int]] = [path[0]]
        anchor = 0
        while anchor < len(path) - 1:
            # Scan from the far end; take the furthest waypoint in LOS
            reach = anchor + 1  # fallback: one step
            for j in range(len(path) - 1, anchor + 1, -1):
                if self.has_line_of_sight(path[anchor], path[j]):
                    reach = j
                    break
            result.append(path[reach])
            anchor = reach
        return result

    # ------------------------------------------------------------------
    # AoE geometry helpers
    # ------------------------------------------------------------------

    def cells_in_sphere(
        self, origin: tuple[int, int], radius_cells: int
    ) -> set[tuple[int, int]]:
        """All cells within Chebyshev distance radius_cells of origin (inclusive)."""
        ox, oy = origin
        return {
            (x, y)
            for x in range(ox - radius_cells, ox + radius_cells + 1)
            for y in range(oy - radius_cells, oy + radius_cells + 1)
            if self.in_bounds(x, y) and max(abs(x - ox), abs(y - oy)) <= radius_cells
        }

    def cells_in_cube(
        self, origin: tuple[int, int], half_size: int
    ) -> set[tuple[int, int]]:
        """All cells within a square of half_size cells from origin."""
        return self.cells_in_sphere(origin, half_size)

    def cells_in_line(
        self,
        origin: tuple[int, int],
        direction: tuple[int, int],
        length_cells: int,
    ) -> set[tuple[int, int]]:
        """
        All cells within 1 cell of a ray from origin in direction up to length_cells.
        direction is a unit vector (dx, dy), e.g. (1, 0) for rightward.
        """
        dx, dy = direction
        result: set[tuple[int, int]] = {origin}
        for step in range(1, length_cells + 1):
            cx = origin[0] + dx * step
            cy = origin[1] + dy * step
            for nx in range(cx - 1, cx + 2):
                for ny in range(cy - 1, cy + 2):
                    if self.in_bounds(nx, ny):
                        result.add((nx, ny))
        return result

    def cells_in_cone(
        self,
        origin: tuple[int, int],
        direction: tuple[int, int],
        length_cells: int,
    ) -> set[tuple[int, int]]:
        """
        All cells within a 90° cone of length_cells in the given direction.
        Approximated as cells within length_cells of origin that are
        roughly in the half-plane of the direction.
        """
        dx, dy = direction
        ox, oy = origin
        result: set[tuple[int, int]] = set()
        for cx in range(ox - length_cells, ox + length_cells + 1):
            for cy in range(oy - length_cells, oy + length_cells + 1):
                if not self.in_bounds(cx, cy):
                    continue
                dist = max(abs(cx - ox), abs(cy - oy))
                if dist > length_cells:
                    continue
                # Dot product check: cell must be "in front" of the direction
                vx, vy = cx - ox, cy - oy
                dot = vx * dx + vy * dy
                if dot > 0 or (vx == 0 and vy == 0):
                    result.add((cx, cy))
        return result

    def has_line_of_sight(self, a: tuple[int, int], b: tuple[int, int]) -> bool:
        """
        Return True if there is an unobstructed line of sight between cells a and b.

        Uses Bresenham's line algorithm to visit every cell the ray between the
        two cell-centres passes through.  A blocking cell anywhere along the ray
        (excluding the source cell a itself) breaks LOS.  The destination cell b
        is not checked — the target creature occupies it, not a wall.
        """
        if a == b:
            return True

        x0, y0 = a
        x1, y1 = b
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x1 > x0 else -1
        sy = 1 if y1 > y0 else -1
        x, y = x0, y0
        err = dx - dy

        while (x, y) != (x1, y1):
            e2 = 2 * err
            moved_x = moved_y = False
            if e2 > -dy:
                err -= dy
                x += sx
                moved_x = True
            if e2 < dx:
                err += dx
                y += sy
                moved_y = True

            if (x, y) == (x1, y1):
                break

            # On a pure diagonal step both axes advanced simultaneously.
            # Check the two "corner" cells to catch walls that clip a diagonal ray.
            if moved_x and moved_y:
                if (x - sx, y) in self.blocked or (x, y - sy) in self.blocked:
                    return False

            if (x, y) in self.blocked:
                return False

        return True

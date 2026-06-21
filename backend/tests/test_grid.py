from engine.grid import GridMap
from engine.spell_targeting import visible_aoe_cells


class TestGridMap:
    def test_distance_is_chebyshev(self):
        grid = GridMap(5, 5, set(), set())
        assert grid.distance((0, 0), (3, 4)) == 4.0
        assert grid.distance((1, 1), (2, 2)) == 1.0

    def test_adjacent_includes_diagonals(self):
        grid = GridMap(5, 5, set(), set())
        assert grid.adjacent((0, 0), (1, 1))
        assert not grid.adjacent((0, 0), (2, 0))

    def test_find_path_straight_line(self):
        grid = GridMap(5, 5, set(), set())
        path = grid.find_path((0, 0), (4, 0))
        assert path[0] == (0, 0)
        assert path[-1] == (4, 0)
        assert len(path) == 5

    def test_find_path_avoids_blocked_cells(self):
        blocked = {(2, 0), (2, 1), (2, 2)}
        grid = GridMap(5, 5, blocked, set())
        path = grid.find_path((0, 0), (4, 0))
        assert all(cell not in blocked for cell in path)
        assert path[-1] == (4, 0)

    def test_difficult_terrain_costs_double(self):
        grid = GridMap(3, 1, set(), {(1, 0)})
        reachable = grid.reachable_cells((0, 0), max_movement=3.0)
        assert reachable[(2, 0)] == 3.0  # 1 + 2 for difficult middle cell

    def test_line_of_sight_clear(self):
        grid = GridMap(5, 5, set(), set())
        assert grid.has_line_of_sight((0, 0), (4, 4))

    def test_line_of_sight_blocked_by_wall(self):
        grid = GridMap(5, 5, {(2, 2)}, set())
        assert not grid.has_line_of_sight((0, 0), (4, 4))

    def test_reachable_cells_respects_movement_budget(self):
        grid = GridMap(5, 5, set(), set())
        reachable = grid.reachable_cells((0, 0), max_movement=2.0)
        assert (2, 0) in reachable
        assert (3, 0) not in reachable

    def test_occupied_cells_block_path_except_goal(self):
        grid = GridMap(5, 5, set(), set())
        path = grid.find_path((0, 0), (2, 0), occupied={(1, 0)})
        assert path == [] or (1, 0) not in path[:-1]

    def test_aoe_occlusion_filters_cells_behind_wall(self):
        grid = GridMap(10, 10, {(4, 0)}, set())
        origin = (2, 0)
        template = grid.cells_in_sphere(origin, 4)
        visible = visible_aoe_cells(grid, origin, template)
        assert (2, 0) in visible
        assert (6, 0) not in visible

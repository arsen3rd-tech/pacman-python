"""Run with:  .venv/bin/python -m unittest"""

import random
import unittest

from pacman import maze
from pacman.world import DIRECTIONS, LEFT, RIGHT, UP, World
from tests.helpers import keep_only, playing


class MazeTests(unittest.TestCase):
    def test_size_and_dot_counts_match_the_arcade(self):
        self.assertEqual({len(r) for r in maze.LAYOUT}, {28})
        self.assertEqual(len(maze.LAYOUT), 31)
        self.assertEqual((len(maze.find(".")), len(maze.find("o"))), (240, 4))

    def test_maze_is_symmetrical(self):
        for row in maze.LAYOUT:
            self.assertEqual(row, row[::-1])

    def test_every_dot_is_reachable(self):
        seen, todo = {(13, 23)}, [(13, 23)]
        while todo:
            c, r = todo.pop()
            for dc, dr in DIRECTIONS:
                n = (c + dc, r + dr)
                if n not in seen and 0 <= n[0] < 28 and maze.is_open(*n):
                    seen.add(n)
                    todo.append(n)
        self.assertLessEqual(maze.find(".") | maze.find("o"), seen)


class PacTests(unittest.TestCase):
    def test_wall_stops_pac(self):
        w = playing()
        keep_only(w)
        for _ in range(300):
            w.step()
        self.assertEqual((w.pac.x, w.pac.y), (6, 23))
        self.assertFalse(w.pac.moving)

    def test_turn_is_remembered_until_possible(self):
        w = playing()
        keep_only(w)
        w.steer(UP)
        for _ in range(60):
            w.step()
        self.assertEqual(w.pac.dir, UP)
        self.assertLess(w.pac.y, 23)

    def test_tunnel_wraps_both_ways(self):
        for start, direction, far_side in ((2, LEFT, 20), (25, RIGHT, 7)):
            w = playing()
            keep_only(w)
            w.pac.x, w.pac.y, w.pac.dir = start, 14, direction
            w.steer(direction)
            for _ in range(70):
                w.step()
            self.assertEqual(w.pac.y, 14)
            self.assertLess(abs(w.pac.x - far_side), 6)

    def test_dot_scores_ten(self):
        w = playing()
        keep_only(w)
        while not w.dots_eaten:
            w.step()
        self.assertEqual(w.score, 10)

    def test_extra_life_once(self):
        w = playing()
        w.add_score(9990)
        w.add_score(10)
        w.add_score(5000)
        self.assertEqual(w.lives, 4)


class GhostTests(unittest.TestCase):
    def meet(self, w, g):
        g.state, g.x, g.y = "out", w.pac.x, w.pac.y

    def test_power_pellet_then_ghost_chain(self):
        w = playing()
        w.frighten()
        for i, g in enumerate(w.ghosts):
            before = w.score
            self.meet(w, g)
            w.set_phase("play")
            w.check_ghosts()
            self.assertEqual(w.score - before, (200, 400, 800, 1600)[i])
            self.assertEqual(g.state, "eyes")

    def test_eaten_ghost_goes_home_and_returns(self):
        w = playing()
        g = w.ghosts[0]
        g.x, g.y, g.state = 1, 29, "eyes"
        states = []
        for _ in range(60 * 15):
            w.move_ghost(g, 1 / 60)
            if not states or states[-1] != g.state:
                states.append(g.state)
            if g.state == "out":
                break
        self.assertEqual(states, ["eyes", "entering", "leaving", "out"])

    def test_three_deaths_end_the_game(self):
        w = playing()
        for lives_left in (2, 1, 0):
            w.set_phase("play")
            self.meet(w, w.ghosts[0])
            w.check_ghosts()
            self.assertEqual(w.phase, "caught")
            while w.phase in ("caught", "dying"):
                w.step()
            self.assertEqual(w.lives, lives_left)
        self.assertEqual(w.phase, "over")


class LongRunTests(unittest.TestCase):
    def test_clearing_the_maze_starts_next_level(self):
        w = playing()
        keep_only(w)
        w.dots, w.powers = {(12, 23)}, set()
        for _ in range(60 * 4):
            w.step()
        self.assertEqual(w.level, 2)
        self.assertEqual(len(w.dots), 240)

    def test_random_games_never_leave_the_corridors(self):
        for seed in range(12):
            rng = random.Random(seed)
            w = World(rng=rng)
            w.level = seed * 2 + 1
            w.start_level()
            for _ in range(60 * 90):
                if rng.random() < .1:
                    w.steer(rng.choice(DIRECTIONS))
                w.step()
                self.assertTrue(maze.is_open(*w.pac.tile))
                for g in w.ghosts:
                    if g.state in ("out", "eyes"):
                        self.assertTrue(maze.is_open(*g.tile), (seed, g.name, g.x, g.y))
                if w.phase == "over":
                    break


if __name__ == "__main__":
    unittest.main()

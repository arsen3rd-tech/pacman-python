"""Game rules, checked one at a time."""

import unittest

from pacman import maze
from pacman.rules import DIFFICULTIES, FRUITS, level_rules
from pacman.world import DOWN, LEFT, RIGHT, SCATTER_TARGETS, UP
from tests.helpers import keep_only, place, playing, run


class PelletAndFruitTests(unittest.TestCase):
    def test_power_pellet_scores_fifty_and_turns_ghosts_blue(self):
        w = playing()
        place(w.pac, 1, 3, UP)
        w.eat()
        self.assertEqual(w.score, 50)
        self.assertTrue(all(g.frightened for g in w.ghosts))
        self.assertEqual(w.fright_left, 6)

    def test_blue_ghosts_recover(self):
        w = playing()
        w.pac.x = w.pac.y = -50
        w.move_pac = lambda dt: None
        w.frighten()
        run(w, 5.9)
        self.assertTrue(w.ghosts[0].frightened)
        run(w, .2)
        self.assertFalse(any(g.frightened for g in w.ghosts))

    def test_new_power_pellet_restarts_the_ghost_chain(self):
        w = playing()
        w.frighten()
        w.ghosts_in_row = 3
        w.frighten()
        self.assertEqual(w.ghosts_in_row, 0)

    def test_fruit_appears_after_70_and_170_dots(self):
        w = playing()
        shown = []
        for n in range(1, 200):
            w.fruit = None
            w.dot_eaten()
            if w.fruit is not None:
                shown.append(n)
        self.assertEqual(shown, [70, 170])

    def test_fruit_scores_once(self):
        w = playing()
        w.fruit = 5
        place(w.pac, 13.5, 17, LEFT)
        w.eat()
        w.eat()
        self.assertEqual(w.score, 100)

    def test_fruit_goes_away(self):
        w = playing()
        keep_only(w)
        w.fruit = 9.5
        run(w, 9.6)
        self.assertIsNone(w.fruit)

    def test_eating_dots_slows_pac(self):
        distances = []
        for dots in (maze.find("."), {(1, 1)}):
            w = playing()
            keep_only(w)
            w.dots = set(dots)
            run(w, .5)
            distances.append(13.5 - w.pac.x)
        self.assertLess(distances[0], distances[1])


class MovementTests(unittest.TestCase):
    def test_pac_reverses_between_tiles(self):
        w = playing()
        keep_only(w)
        place(w.pac, 10.4, 23, LEFT)
        w.steer(RIGHT)
        w.step()
        self.assertGreater(w.pac.x, 10.4)

    def test_pac_cannot_enter_the_ghost_house(self):
        w = playing()
        w.steer(DOWN)
        for column in (13, 14):
            place(w.pac, column, 11, LEFT)
            self.assertEqual(w.pac.choose(), LEFT)

    def test_nobody_passes_through_a_ghost_in_the_tunnel(self):
        for k in range(60):
            w = playing()
            keep_only(w, "blinky")
            place(w.pac, 1, 14, LEFT)
            w.steer(LEFT)
            place(w.ghosts[0], 26 + k * .05, 14, RIGHT)
            for _ in range(90):
                w.step()
                if w.phase != "play":
                    break
            self.assertEqual(w.phase, "caught", f"ghost started at {26 + k * .05:.2f}")


class RocketTests(unittest.TestCase):
    def travelled(self, boost):
        w = playing()
        keep_only(w)
        w.dots = {(1, 1)}
        if boost:
            w.boost()
        run(w, .4)
        return 13.5 - w.pac.x

    def test_doubles_pac_speed(self):
        self.assertAlmostEqual(self.travelled(True), 2 * self.travelled(False))

    def test_lasts_ten_seconds_and_cannot_be_stacked(self):
        w = playing()
        keep_only(w)
        w.boost()
        run(w, 6)
        w.boost()
        run(w, 3.9)
        self.assertGreater(w.boost_left, 0)
        run(w, .2)
        self.assertEqual(w.boost_left, 0)
        w.boost()
        self.assertEqual(w.boost_left, 10)

    def test_ends_when_a_life_is_lost(self):
        w = playing()
        w.boost()
        w.lose_life()
        self.assertEqual(w.boost_left, 0)


class GhostTargetTests(unittest.TestCase):
    def setUp(self):
        self.w = playing()
        self.w.mode_index = 1  # chase
        place(self.w.pac, 6, 14, LEFT)
        self.blinky, self.pinky, self.inky, self.clyde = self.w.ghosts

    def test_blinky_aims_at_pac(self):
        self.assertEqual(self.w.ghost_target(self.blinky), (6, 14))

    def test_pinky_aims_four_ahead(self):
        self.assertEqual(self.w.ghost_target(self.pinky), (2, 14))

    def test_pinky_has_the_arcade_up_bug(self):
        self.w.pac.dir = UP
        self.assertEqual(self.w.ghost_target(self.pinky), (2, 10))

    def test_inky_mirrors_blinky(self):
        place(self.blinky, 6, 11, LEFT)
        self.assertEqual(self.w.ghost_target(self.inky), (2, 17))

    def test_clyde_runs_away_when_close(self):
        place(self.clyde, 21, 14, LEFT)
        self.assertEqual(self.w.ghost_target(self.clyde), (6, 14))
        place(self.clyde, 9, 14, LEFT)
        self.assertEqual(self.w.ghost_target(self.clyde), SCATTER_TARGETS["clyde"])

    def test_scatter_sends_each_ghost_to_its_corner(self):
        self.w.mode_index = 0
        for g in self.w.ghosts:
            self.assertEqual(self.w.ghost_target(g), SCATTER_TARGETS[g.name])


class GhostBehaviorTests(unittest.TestCase):
    def test_ghosts_reverse_when_the_mode_changes(self):
        w = playing()
        keep_only(w, "blinky")
        w.pac.x = w.pac.y = -50
        w.move_pac = lambda dt: None
        place(w.ghosts[0], 10.5, 5, LEFT)
        w.mode_left = .001
        w.step()
        self.assertFalse(w.scattering)
        self.assertEqual(w.ghosts[0].dir, RIGHT)

    def test_mode_clock_stops_while_ghosts_are_blue(self):
        w = playing()
        w.frighten()
        before = w.mode_left
        w.update_timers(1)
        self.assertEqual(w.mode_left, before)

    def test_ghosts_leave_the_house_by_dot_count(self):
        w = playing()
        states = lambda: [g.state for g in w.ghosts[1:]]
        w.release_ghosts(0)
        self.assertEqual(states(), ["leaving", "house", "house"])
        for _ in range(30):
            w.dot_eaten()
        w.release_ghosts(0)
        self.assertEqual(states(), ["leaving", "leaving", "house"])
        for _ in range(60):
            w.dot_eaten()
        w.release_ghosts(0)
        self.assertEqual(states(), ["leaving"] * 3)

    def test_a_ghost_leaves_if_pac_stops_eating(self):
        w = playing()
        w.release_ghosts(0)
        w.release_ghosts(3.9)
        self.assertEqual(w.ghosts[2].state, "house")
        w.release_ghosts(.2)
        self.assertEqual(w.ghosts[2].state, "leaving")

    def test_blinky_speeds_up_when_few_dots_are_left(self):
        w = playing()
        w.powers = set()
        speeds = []
        for left in (21, 20, 10):
            w.dots = set(sorted(maze.find("."))[:left])
            speeds.append(round(w.ghost_speed(w.ghosts[0]), 2))
        self.assertEqual(speeds, [.75, .80, .85])

    def test_no_blue_time_on_late_levels(self):
        w = playing()
        w.level = 19
        w.start_level()
        w.frighten()
        self.assertFalse(any(g.frightened for g in w.ghosts))


class RoundTests(unittest.TestCase):
    def test_losing_a_life_keeps_dots_and_score(self):
        w = playing()
        w.dots.remove((1, 1))
        w.score = 10
        w.lose_life()
        self.assertEqual((w.lives, w.score, len(w.dots)), (2, 10, 239))
        self.assertEqual((w.pac.x, w.pac.y, w.phase), (13.5, 23, "ready"))

    def test_game_over_stays_over(self):
        w = playing()
        w.lives = 1
        w.lose_life()
        run(w, 5)
        self.assertEqual(w.phase, "over")

    def test_high_score_follows_the_score(self):
        w = playing(high_score=100)
        w.add_score(50)
        self.assertEqual(w.high_score, 100)
        w.add_score(100)
        self.assertEqual(w.high_score, 150)

    def test_fruit_by_level(self):
        self.assertEqual(level_rules(1).fruit, ("cherry", 100))
        self.assertEqual(level_rules(500).fruit, FRUITS[-1])


class DifficultyTests(unittest.TestCase):
    def test_table_matches_the_spec(self):
        self.assertEqual({k: tuple(v) for k, v in DIFFICULTIES.items()},
                         {"easy": (5, .88, 1.5), "normal": (3, 1, 1), "hard": (2, 1.05, .6)})

    def test_normal_is_the_default_game(self):
        for level in range(1, 30):
            self.assertEqual(level_rules(level), level_rules(level, "normal"))
        r = level_rules(1)
        self.assertEqual((r.pac, r.ghost, r.fright_seconds), (.80, .75, 6))

    def test_only_lives_ghost_speed_and_blue_time_change(self):
        for name, d in DIFFICULTIES.items():
            self.assertEqual(playing(difficulty=name).lives, d.lives)
            for level in (1, 3, 10, 25):
                normal = level_rules(level)
                self.assertEqual(level_rules(level, name), normal._replace(
                    ghost=normal.ghost * d.ghost_speed,
                    fright_seconds=normal.fright_seconds * d.fright_time))

    def test_difficulty_lasts_to_the_next_level(self):
        w = playing(difficulty="easy")
        w.level = 2
        w.start_level()
        self.assertEqual(w.rules, level_rules(2, "easy"))


if __name__ == "__main__":
    unittest.main()

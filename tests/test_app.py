"""Saving, menus and keys. Uses SDL's dummy drivers: no window, no sound."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame  # noqa: E402

from pacman import art, storage  # noqa: E402
from pacman.app import App, ghost_mode  # noqa: E402
from pacman.world import DOWN, LEFT, RIGHT, UP  # noqa: E402

DEFAULT = storage.Save({"easy": 0, "normal": 0, "hard": 0})


class TempSave(unittest.TestCase):
    """Points the game at a temporary save, never the player's own."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "save.json"
        patch = mock.patch.object(storage, "SAVE_FILE", self.file)
        patch.start()
        self.addCleanup(patch.stop)


class StorageTests(TempSave):
    def test_round_trip(self):
        state = storage.Save({"easy": 1, "normal": 2, "hard": 3}, False, "hard")
        storage.save(state)
        self.assertEqual(storage.load(), state)

    def test_missing_or_damaged_files_give_defaults(self):
        self.assertEqual(storage.load(), DEFAULT)
        for text in ("", "{", "[]", "null", '{"high_score": Infinity}', '{"high_score": -5}',
                     '{"high_scores": 3, "sound": "no", "difficulty": []}'):
            with self.subTest(text):
                self.file.write_text(text)
                self.assertEqual(storage.load(), DEFAULT)

    def test_score_from_the_old_format_is_kept(self):
        self.file.write_text('{"high_score": 4580, "sound": false}')
        self.assertEqual(storage.load(), storage.Save({"easy": 0, "normal": 4580, "hard": 0}, False))

    def test_a_second_window_cannot_lower_the_high_score(self):
        storage.save(storage.Save({"easy": 0, "normal": 5000, "hard": 0}))
        storage.save(DEFAULT)
        self.assertEqual(storage.load().high_scores["normal"], 5000)


class AppTests(TempSave):
    def setUp(self):
        super().setUp()
        self.app = App()

    def press(self, *keys):
        for key in keys:
            self.app.handle(pygame.event.Event(pygame.KEYDOWN, key=key))

    def select(self, row):
        while self.app.choice != row:
            self.press(pygame.K_s)

    def test_menu_changes_difficulty_both_ways(self):
        self.select(1)
        seen = [self.app.difficulty]
        for key in (pygame.K_RETURN, pygame.K_d, pygame.K_a, pygame.K_a):
            self.press(key)
            seen.append(self.app.difficulty)
        self.assertEqual(seen, ["normal", "hard", "easy", "hard", "normal"])

    def test_difficulty_reaches_the_game_and_is_remembered(self):
        self.select(1)
        self.press(pygame.K_d)
        self.assertEqual(App().difficulty, "hard")
        self.select(0)
        self.press(pygame.K_RETURN)
        self.assertEqual((self.app.world.difficulty, self.app.world.lives), ("hard", 2))

    def test_high_scores_are_separate(self):
        self.app.high_scores["normal"] = 9000
        self.app.difficulty = "hard"
        self.app.start_game()
        self.assertEqual(self.app.world.high_score, 0)
        self.app.world.add_score(70)
        self.app.update()
        self.app.go_to_menu()
        saved = json.loads(self.file.read_text())["high_scores"]
        self.assertEqual(saved, {"easy": 0, "normal": 9000, "hard": 70})

    def test_wasd_steers_and_pause_freezes(self):
        self.app.start_game()
        self.press(pygame.K_w)
        self.assertEqual(self.app.world.pac.wanted, UP)
        before = self.app.world.phase_left
        self.press(pygame.K_p, pygame.K_s)
        self.app.update()
        self.assertEqual((self.app.world.phase_left, self.app.world.pac.wanted), (before, UP))
        self.press(pygame.K_p)
        self.app.update()
        self.assertLess(self.app.world.phase_left, before)

    def test_arrow_keys_steer_like_wasd(self):
        self.app.start_game()
        for wasd, arrow, direction in ((pygame.K_w, pygame.K_UP, UP), (pygame.K_a, pygame.K_LEFT, LEFT),
                                       (pygame.K_s, pygame.K_DOWN, DOWN), (pygame.K_d, pygame.K_RIGHT, RIGHT)):
            for key in (wasd, arrow):
                self.app.world.pac.wanted = None
                self.press(key)
                self.assertEqual(self.app.world.pac.wanted, direction)

    def test_arrow_keys_work_in_the_menu(self):
        self.press(pygame.K_DOWN)
        self.assertEqual(self.app.choice, 1)
        self.press(pygame.K_RIGHT)
        self.assertEqual(self.app.difficulty, "hard")
        self.press(pygame.K_LEFT)
        self.assertEqual(self.app.difficulty, "normal")
        self.press(pygame.K_UP)
        self.assertEqual(self.app.choice, 0)

    def test_r_starts_the_rocket_but_not_while_paused(self):
        self.app.start_game()
        self.press(pygame.K_p, pygame.K_r)
        self.assertEqual(self.app.world.boost_left, 0)
        self.press(pygame.K_p, pygame.K_r)
        self.assertEqual(self.app.world.boost_left, 10)

    def test_losing_focus_pauses(self):
        self.app.start_game()
        self.app.handle(pygame.event.Event(pygame.WINDOWFOCUSLOST))
        self.assertTrue(self.app.paused)

    def test_every_screen_draws(self):
        self.app.draw()
        self.app.start_game()
        w = self.app.world
        for level in range(1, 14):
            w.level = level
            w.start_level()
            w.fruit = 5
            for phase in ("ready", "play", "caught", "dying", "clear", "over"):
                w.set_phase(phase, 1)
                self.app.draw()
        self.app.paused = True
        self.app.draw()

    def test_unknown_characters_do_not_crash(self):
        art.text("50%", art.WHITE)

    def test_short_blue_time_starts_solid_blue(self):
        for total in (.6, 1, 2, 6):
            self.assertEqual(ghost_mode(True, total - .01, total), "fright")
            self.assertIn("flash", {ghost_mode(True, i / 60, total) for i in range(1, int(total * 30))})


if __name__ == "__main__":
    unittest.main()

# PacMan in Python: Specification

> **Status:** v1.3, all milestones built · **Last updated:** 2026-12-22
> This file is the source of truth for what we are building. Update it after every code change (see `CLAUDE.md`).

## 1. Product

A graphical (GUI) recreation of the original **Pac-Man** arcade game, written entirely in **Python**.

- Gameplay and maze logic follow the original as closely as possible.
- Visuals may be more creative than the original (see Constraints).

## 2. Constraints

| ID | Constraint |
|----|------------|
| C1 | Written fully in Python (no other languages for game logic) |
| C2 | **Almost never use gradient colors.** Use flat, solid colors. A gradient needs the user's approval first |
| C3 | Player controls: **W A S D** keys, and the arrow keys in parallel |

## 3. Milestones

### M1: Map and characters
- [x] Build the maze, as precise as the original layout
- [x] Build Pac-Man (the main character)
- [x] Build the ghosts
- [x] Creative visual style is allowed, but the proportions and layout stay faithful

### M2: Backend and game logic
- [x] Movement with W/A/S/D or the arrow keys
- [x] Collision handling (walls, dots, ghosts)
- [x] Scoring system, including extra points (bonus items)
- [x] Game state handling (playing, lost life, game over)

### M3: Menus, sound and polish
- [x] Main menu
- [x] Sound effects and music
- [x] Any other missing parts (pause, game over screen, high score)

### M4: Difficulty levels
The player picks **Easy**, **Normal** or **Hard** in the main menu. Normal is the arcade game, unchanged.

| | Easy | Normal | Hard |
|---|---|---|---|
| Lives at start | 5 | 3 | 2 |
| Ghost speed | 88% of Normal | arcade | 105% of Normal |
| Blue-ghost time | 150% of Normal | arcade | 60% of Normal |

Acceptance criteria:
- [x] The menu has a DIFFICULTY row. Enter, D or Right goes to the next one, A or Left to the previous one
- [x] Normal gives exactly the same rules as before this feature, on every level
- [x] Ghost speed changes apply when ghosts chase or scatter, not when they are blue, in the tunnel or returning home
- [x] Each difficulty has its own high score
- [x] The chosen difficulty is remembered after closing the game
- [x] A high score saved by an older version is kept, as the Normal high score
- [x] The current difficulty is visible while playing
- [x] Points, maze, fruit and extra life are the same on every difficulty

### M5: Hidden rocket boost
- [x] Pressing **R** during a game doubles Pac-Man's speed for 10 seconds
- [x] Hidden: not mentioned on any game screen or in the README
- [x] Ghost speed is unchanged
- [x] Pressing R again during a boost does nothing; it can be used again afterwards, with no limit
- [x] The boost ends when a life is lost or a level is cleared, and its timer stops while paused
- [x] Points scored while boosted count toward the high score

## 4. Decisions

- **Library:** pygame, installed in the project's own `.venv`.
- **Extra points:** power pellet 50; ghosts 200, 400, 800, 1600 in a row; one fruit type per level, 100 to 5000, shown after 70 and 170 dots. Extra life at 10,000.
- **Levels:** endless. Speeds, blue-ghost time and ghost timing follow the arcade's level table.
- **Creative touches:** filled walls, and a new flat wall color each level (5 in rotation).
- **Sound:** synthesised in code. The start tune is original, not the arcade's.
- **Known differences from the arcade:** Pac-Man does not cut corners, there are no cutscenes, and there is no level 256 glitch.

## 5. Known weaknesses

- Nothing tests how the game sounds or feels; that needs a person.
- `pacman/app.py` handles the window, menu, input and drawing together. Split it before adding many more screens.
- Every sprite size and position assumes 24-pixel tiles, so the picture is scaled, not redrawn, in larger windows.
- Sound can only be switched off in the main menu, not during a game.
- If the computer drops below 10 frames per second, the game slows down instead of skipping ahead.
- After Pac-Man loses a life, Blinky keeps his speed boost at once. The arcade waits until Clyde leaves the house.
- `run.command` uses whichever `python3` comes first, and pygame may not support a brand-new Python version yet.

## 6. Files

| File | Job |
|------|-----|
| `run.command` | Double-click to play |
| `main.py` | Starts the game |
| `pacman/maze.py` | The maze layout |
| `pacman/rules.py` | Speeds, timings, points and difficulties |
| `pacman/storage.py` | Loads and saves `save.json` |
| `pacman/world.py` | Game logic and ghost behavior (no pygame) |
| `pacman/art.py` | Colors, font and sprites |
| `pacman/audio.py` | Sounds |
| `pacman/app.py` | Window, menu, input and drawing |
| `tests/` | Run with `.venv/bin/python -m unittest` |
| `README.md`, `docs/` | Project page and screenshots |
| `.github/workflows/tests.yml` | Runs the tests on GitHub after each push |
| `save.json` | High scores and settings (written by the game) |

## 7. Changelog

| Date | Change | Milestone |
|------|--------|-----------|
| 2026-12-22 | Initial specification | none |
| 2026-12-22 | Corrected C2: gradients are to be avoided, not required. Removed the gradient theme milestone | none |
| 2026-12-22 | Built the first complete version of the game | M1, M2, M3 |
| 2026-12-22 | Added difficulty levels, with a high score for each | M4 |
| 2026-12-22 | Fixed: Pac-Man and a ghost could pass through each other at the tunnel's wrap-around point | M2 |
| 2026-12-22 | Fixed: a damaged `save.json` could stop the game from starting; a second open window could erase a high score | M3 |
| 2026-12-22 | Fixed: ghosts with under 2 seconds of blue time started out flashing; an unknown character in on-screen text crashed the game | M3 |
| 2026-12-22 | Fixed: `run.command` did not recover from an interrupted first install | M3 |
| 2026-12-22 | Added tests for game rules, saving, menus and keys (55 in total) | M2, M3, M4 |
| 2026-12-22 | Added README, screenshots, `.gitignore` and automatic tests for GitHub | none |
| 2026-12-22 | Published to GitHub and updated the test workflow actions | none |
| 2026-12-22 | Added arrow keys alongside W/A/S/D, in the game and the menu | M2, M3 |
| 2026-12-22 | Added the hidden rocket boost on the R key | M5 |

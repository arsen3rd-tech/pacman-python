"""Numbers taken from the arcade game: speeds, timings and points per level."""

from typing import NamedTuple

FPS = 60
FULL_SPEED = 9.47  # tiles per second at "100%"

DOT_POINTS = 10
POWER_POINTS = 50
GHOST_POINTS = (200, 400, 800, 1600)
EXTRA_LIFE_AT = 10_000


class Difficulty(NamedTuple):
    lives: int
    ghost_speed: float  # multiplies the arcade speed
    fright_time: float  # multiplies the arcade's blue-ghost time


DIFFICULTIES = {
    "easy": Difficulty(5, .88, 1.5),
    "normal": Difficulty(3, 1, 1),  # the arcade game
    "hard": Difficulty(2, 1.05, .6),
}

BOOST_SECONDS = 10
BOOST_SPEED = 2  # multiplies Pac-Man's speed

FRUIT_AT_DOTS = (70, 170)
FRUIT_SECONDS = 9.5
FRUITS = (  # one per level; the last repeats forever
    ("cherry", 100), ("strawberry", 300), ("orange", 500), ("orange", 500),
    ("apple", 700), ("apple", 700), ("melon", 1000), ("melon", 1000),
    ("galaxian", 2000), ("galaxian", 2000), ("bell", 3000), ("bell", 3000),
    ("key", 5000),
)

FRIGHT_SECONDS = (6, 5, 4, 3, 2, 5, 2, 2, 1, 5, 2, 1, 1, 3, 1, 1, 0, 1, 0)

FOREVER = float("inf")


class Level(NamedTuple):
    pac: float
    pac_fright: float
    ghost: float
    ghost_fright: float
    ghost_tunnel: float
    elroy_dots: int       # Blinky speeds up at this many dots left, again at half
    fright_seconds: float
    phases: tuple         # alternating scatter, chase, scatter, ...
    house_dots: dict      # dots eaten before each ghost leaves the house
    house_seconds: float  # a ghost also leaves if no dot is eaten for this long
    fruit: tuple


def level_rules(n: int, difficulty: str = "normal") -> Level:
    if n == 1:
        speeds = (.80, .90, .75, .50, .40)
        phases = (7, 20, 7, 20, 5, 20, 5, FOREVER)
    elif n <= 4:
        speeds = (.90, .95, .85, .55, .45)
        phases = (7, 20, 7, 20, 5, 1033, 1 / 60, FOREVER)
    else:
        speeds = (1.0, 1.0, .95, .60, .50) if n <= 20 else (.90, .90, .95, .60, .50)
        phases = (5, 20, 5, 20, 5, 1037, 1 / 60, FOREVER)

    elroy = (20, 30, 40, 40, 40, 50, 50, 50, 60, 60, 60, 80, 80, 80, 100, 100, 100, 100, 120)
    inky, clyde = {1: (30, 60), 2: (0, 50)}.get(n, (0, 0))
    rules = Level(
        *speeds,
        elroy_dots=elroy[min(n, len(elroy)) - 1],
        fright_seconds=FRIGHT_SECONDS[min(n, len(FRIGHT_SECONDS)) - 1],
        phases=phases,
        house_dots={"pinky": 0, "inky": inky, "clyde": clyde},
        house_seconds=4 if n < 5 else 3,
        fruit=FRUITS[min(n, len(FRUITS)) - 1],
    )
    chosen = DIFFICULTIES[difficulty]
    return rules._replace(ghost=rules.ghost * chosen.ghost_speed,
                          fright_seconds=rules.fright_seconds * chosen.fright_time)

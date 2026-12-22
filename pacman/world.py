"""Game logic. Knows nothing about pygame, so it can be tested without a window.

Positions are in tiles: (13, 23) is the centre of column 13, row 23.
Call `World.step()` 60 times per second.
"""

import math
import random

from . import maze
from .rules import (BOOST_SECONDS, BOOST_SPEED, DIFFICULTIES, DOT_POINTS, EXTRA_LIFE_AT, FPS, FRUIT_AT_DOTS,
                    FRUIT_SECONDS, FULL_SPEED, GHOST_POINTS, POWER_POINTS, level_rules)

UP, LEFT, DOWN, RIGHT = (0, -1), (-1, 0), (0, 1), (1, 0)
DIRECTIONS = (UP, LEFT, DOWN, RIGHT)  # also the order ghosts use to break ties

DOOR_X, DOOR_Y, HOUSE_Y = 13.5, 11, 14
WRAP = 30  # tiles once around the tunnel: x = -2 is the same place as x = 28
NO_UP_TILES = {(12, 11), (15, 11), (12, 23), (15, 23)}  # as in the arcade game

SCATTER_TARGETS = {"blinky": (25, -3), "pinky": (2, -3), "inky": (27, 31), "clyde": (0, 31)}
HOUSE_X = {"blinky": 13.5, "pinky": 13.5, "inky": 11.5, "clyde": 15.5}


def opposite(d):
    return -d[0], -d[1]


def distance(a, b):
    """Straight-line distance, also across the tunnel's wrap-around point."""
    dx = abs(a.x - b.x) % WRAP
    return math.hypot(min(dx, WRAP - dx), a.y - b.y)


def approach(value, target, step):
    if abs(target - value) <= step:
        return target
    return value + math.copysign(step, target - value)


class Actor:
    def __init__(self, x, y, direction):
        self.x, self.y, self.dir = x, y, direction

    @property
    def tile(self):
        return math.floor(self.x + .5), math.floor(self.y + .5)

    def travel(self, distance, choose):
        """Move along corridors, asking `choose` for a direction at tile centres.

        `choose` returns None when the way is blocked. Returns whether we moved.
        """
        moved = False
        while distance > 1e-9:
            if self.x == int(self.x) and self.y == int(self.y):
                if self.x <= -2:
                    self.x += WRAP
                elif self.x >= 29:
                    self.x -= WRAP
                direction = choose()
                if direction is None:
                    return moved
                self.dir = direction
            horizontal = self.dir[0] != 0
            sign = self.dir[0] or self.dir[1]
            pos = self.x if horizontal else self.y
            centre = math.floor(pos) + 1 if sign > 0 else math.ceil(pos) - 1
            gap = abs(centre - pos)
            if gap - distance < 1e-6:
                pos, distance = centre, distance - gap
            else:
                pos, distance = pos + sign * distance, 0
            if horizontal:
                self.x = pos
            else:
                self.y = pos
            moved = True
        return moved


class Pac(Actor):
    def __init__(self):
        super().__init__(13.5, 23, LEFT)
        self.wanted = LEFT
        self.moving = False
        self.pause_frames = 0  # eating slows Pac-Man slightly

    def choose(self):
        col, row = self.tile
        for d in (self.wanted, self.dir):
            if maze.is_open(col + d[0], row + d[1]):
                return d
        return None


class Ghost(Actor):
    """state: house -> leaving -> out -> (eaten) eyes -> entering -> leaving"""

    def __init__(self, name):
        self.name = name
        outside = name == "blinky"
        super().__init__(HOUSE_X[name], DOOR_Y if outside else HOUSE_Y, LEFT)
        self.state = "out" if outside else "house"
        self.frightened = False
        self.dots = 0


class World:
    def __init__(self, high_score=0, rng=None, difficulty="normal"):
        self.rng = rng or random.Random()
        self.score = 0
        self.high_score = high_score
        self.difficulty = difficulty
        self.lives = DIFFICULTIES[difficulty].lives
        self.level = 1
        self.events = []  # names of things that happened, read by the sound code
        self.start_level()
        self.set_phase("ready", 3.5)

    # --- setup -----------------------------------------------------------

    def start_level(self):
        self.rules = level_rules(self.level, self.difficulty)
        self.dots = maze.find(".")
        self.powers = maze.find("o")
        self.dots_eaten = 0
        self.after_death_dots = None  # shared house counter, used after losing a life
        self.place_actors()

    def place_actors(self):
        self.pac = Pac()
        self.ghosts = [Ghost(n) for n in ("blinky", "pinky", "inky", "clyde")]
        self.mode_index, self.mode_left = 0, self.rules.phases[0]
        self.fright_left = 0
        self.ghosts_in_row = 0
        self.boost_left = 0
        self.fruit = None  # seconds left
        self.popup = None  # (text, x, y, seconds left)
        self.since_dot = 0

    def set_phase(self, phase, seconds=0):
        self.phase, self.phase_left, self.phase_length = phase, seconds, seconds

    # --- main loop -------------------------------------------------------

    def step(self):
        dt = 1 / FPS
        self.phase_left -= dt
        if self.popup:
            text, x, y, left = self.popup
            self.popup = (text, x, y, left - dt) if left > dt else None

        if self.phase == "play":
            self.play_step(dt)
        elif self.phase == "over" or self.phase_left > 0:
            if self.phase == "ghost_eaten":  # eyes keep flying while others freeze
                for g in self.ghosts:
                    if g.state in ("eyes", "entering") and g is not self.just_eaten:
                        self.move_ghost(g, dt)
        elif self.phase in ("ready", "ghost_eaten"):
            self.set_phase("play")
        elif self.phase == "caught":
            self.events.append("death")
            self.set_phase("dying", 1.6)
        elif self.phase == "dying":
            self.lose_life()
        elif self.phase == "clear":
            self.level += 1
            self.start_level()
            self.set_phase("ready", 2)

    def play_step(self, dt):
        self.update_timers(dt)
        self.move_pac(dt)
        self.eat()
        self.check_ghosts()
        if self.phase != "play":
            return
        self.release_ghosts(dt)
        for g in self.ghosts:
            self.move_ghost(g, dt)
        self.check_ghosts()

    def update_timers(self, dt):
        self.boost_left = max(0, self.boost_left - dt)
        if self.fright_left > 0:  # scatter/chase clock stops while ghosts are blue
            self.fright_left -= dt
            if self.fright_left <= 0:
                for g in self.ghosts:
                    g.frightened = False
        else:
            self.mode_left -= dt
            if self.mode_left <= 0:
                self.mode_index += 1
                self.mode_left = self.rules.phases[self.mode_index]
                self.reverse_ghosts()
        if self.fruit is not None:
            self.fruit -= dt
            if self.fruit <= 0:
                self.fruit = None

    @property
    def scattering(self):
        return self.mode_index % 2 == 0

    # --- Pac-Man ---------------------------------------------------------

    def steer(self, direction):
        self.pac.wanted = direction

    def boost(self):
        """Rocket: a short burst of speed. Does nothing while one is running."""
        if not self.boost_left:
            self.boost_left = BOOST_SECONDS

    def move_pac(self, dt):
        pac = self.pac
        if pac.pause_frames:
            pac.pause_frames -= 1
            return
        if pac.wanted == opposite(pac.dir):
            pac.dir = pac.wanted
        speed = self.rules.pac_fright if self.fright_left > 0 else self.rules.pac
        if self.boost_left:
            speed *= BOOST_SPEED
        pac.moving = pac.travel(speed * FULL_SPEED * dt, pac.choose)

    def eat(self):
        tile = self.pac.tile
        if tile in self.dots:
            self.dots.remove(tile)
            self.add_score(DOT_POINTS)
            self.pac.pause_frames = 1
            self.events.append("dot")
            self.dot_eaten()
        elif tile in self.powers:
            self.powers.remove(tile)
            self.add_score(POWER_POINTS)
            self.pac.pause_frames = 3
            self.frighten()
            self.events.append("power")
            self.dot_eaten()
        if (self.fruit is not None and self.pac.y == 17
                and abs(self.pac.x - 13.5) < .6):
            self.fruit = None
            points = self.rules.fruit[1]
            self.add_score(points)
            self.popup = (str(points), 13.5, 17, 2)
            self.events.append("fruit")

    def dot_eaten(self):
        self.dots_eaten += 1
        self.since_dot = 0
        if self.after_death_dots is not None:
            self.after_death_dots += 1
        else:
            waiting = self.next_in_house()
            if waiting:
                waiting.dots += 1
        if self.dots_eaten in FRUIT_AT_DOTS:
            self.fruit = FRUIT_SECONDS
        if not self.dots and not self.powers:
            self.events.append("clear")
            self.set_phase("clear", 2.5)

    def add_score(self, points):
        if self.score < EXTRA_LIFE_AT <= self.score + points:
            self.lives += 1
            self.events.append("extra_life")
        self.score += points
        self.high_score = max(self.high_score, self.score)

    def lose_life(self):
        self.lives -= 1
        if self.lives == 0:
            self.events.append("game_over")
            self.set_phase("over")
            return
        self.after_death_dots = 0
        self.place_actors()
        self.set_phase("ready", 2)

    # --- ghosts ----------------------------------------------------------

    def reverse_ghosts(self):
        for g in self.ghosts:
            if g.state == "out":
                g.dir = opposite(g.dir)

    def frighten(self):
        self.reverse_ghosts()
        self.ghosts_in_row = 0
        self.fright_left = self.rules.fright_seconds
        for g in self.ghosts:
            if g.state in ("house", "leaving", "out"):
                g.frightened = self.fright_left > 0

    def check_ghosts(self):
        if self.phase != "play":
            return
        for g in self.ghosts:
            if g.state != "out" or distance(g, self.pac) > .6:
                continue
            if not g.frightened:
                self.events.append("caught")
                self.set_phase("caught", 1)
                return
            points = GHOST_POINTS[min(self.ghosts_in_row, 3)]
            self.ghosts_in_row += 1
            self.add_score(points)
            g.frightened, g.state = False, "eyes"
            self.just_eaten = g
            self.popup = (str(points), g.x, g.y, .8)
            self.events.append("ghost")
            self.set_phase("ghost_eaten", .8)
            return

    def next_in_house(self):
        return next((g for g in self.ghosts if g.state == "house"), None)

    def release_ghosts(self, dt):
        self.since_dot += dt
        g = self.next_in_house()
        if not g:
            return
        if self.after_death_dots is not None:
            ready = self.after_death_dots >= {"pinky": 7, "inky": 17, "clyde": 32}[g.name]
            if ready and g.name == "clyde":
                self.after_death_dots = None
        else:
            ready = g.dots >= self.rules.house_dots[g.name]
        if ready or self.since_dot >= self.rules.house_seconds:
            g.state = "leaving"
            self.since_dot = 0

    def elroy(self, g):
        """Blinky's speed boost when few dots are left: 0, 1 or 2."""
        left = len(self.dots) + len(self.powers)
        if g.name != "blinky" or left > self.rules.elroy_dots:
            return 0
        return 2 if left <= self.rules.elroy_dots // 2 else 1

    def ghost_speed(self, g):
        if g.state in ("eyes", "entering"):
            return 1.7
        if g.state != "out" or maze.in_tunnel(*g.tile):
            return self.rules.ghost_tunnel
        if g.frightened:
            return self.rules.ghost_fright
        return self.rules.ghost + .05 * self.elroy(g)

    def move_ghost(self, g, dt):
        step = self.ghost_speed(g) * FULL_SPEED * dt
        if g.state == "leaving":
            if g.x != DOOR_X:
                g.dir = RIGHT if g.x < DOOR_X else LEFT
                g.x = approach(g.x, DOOR_X, step)
            else:
                g.dir = UP
                g.y = approach(g.y, DOOR_Y, step)
                if g.y == DOOR_Y:
                    g.state, g.dir = "out", LEFT
        elif g.state == "entering":
            home = HOUSE_X[g.name]
            if g.y == DOOR_Y and g.x != DOOR_X:
                g.x = approach(g.x, DOOR_X, step)
            elif g.y != HOUSE_Y:
                g.dir = DOWN
                g.y = approach(g.y, HOUSE_Y, step)
            elif g.x != home:
                g.dir = RIGHT if g.x < home else LEFT
                g.x = approach(g.x, home, step)
            else:
                g.state = "leaving"
        elif g.state != "house":
            g.travel(step, lambda: self.choose_for_ghost(g))
            if g.state == "eyes" and g.y == DOOR_Y and abs(g.x - DOOR_X) <= .6:
                g.state = "entering"

    def choose_for_ghost(self, g):
        col, row = g.tile
        options = [d for d in DIRECTIONS
                   if d != opposite(g.dir) and maze.is_open(col + d[0], row + d[1])]
        if g.frightened:
            return self.rng.choice(options)
        if g.state == "out" and (col, row) in NO_UP_TILES and len(options) > 1:
            options = [d for d in options if d != UP]
        tx, ty = self.ghost_target(g)
        return min(options, key=lambda d: (col + d[0] - tx) ** 2 + (row + d[1] - ty) ** 2)

    def ghost_target(self, g):
        if g.state == "eyes":
            return 13, DOOR_Y
        if self.scattering and not self.elroy(g):
            return SCATTER_TARGETS[g.name]
        px, py = self.pac.tile
        dx, dy = self.pac.dir
        if g.name == "pinky":
            return self.ahead(4)
        if g.name == "inky":
            ax, ay = self.ahead(2)
            bx, by = self.ghosts[0].tile
            return 2 * ax - bx, 2 * ay - by
        if g.name == "clyde":
            gx, gy = g.tile
            if (gx - px) ** 2 + (gy - py) ** 2 <= 64:
                return SCATTER_TARGETS["clyde"]
        return px, py

    def ahead(self, n):
        """n tiles in front of Pac-Man, with the arcade's famous 'up' bug."""
        px, py = self.pac.tile
        dx, dy = self.pac.dir
        return px + dx * n - (n if dy < 0 else 0), py + dy * n

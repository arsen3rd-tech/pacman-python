import random

from pacman.world import World


def playing(**kw):
    """A world past the READY! screen."""
    w = World(rng=random.Random(1), **kw)
    w.set_phase("play")
    return w


def keep_only(w, *names):
    """Remove every ghost not named, and stop new ones leaving the house."""
    w.release_ghosts = lambda dt: None
    move = w.move_ghost
    w.move_ghost = lambda g, dt: move(g, dt) if g.name in names else None
    for g in w.ghosts:
        if g.name not in names:
            g.state, g.x, g.y = "parked", -50, -50


def place(actor, x, y, direction):
    actor.x, actor.y, actor.dir = x, y, direction


def run(w, seconds):
    for _ in range(round(seconds * 60)):
        w.step()

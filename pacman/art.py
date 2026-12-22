"""Everything visible is drawn from code, in flat solid colors (see C2 in SPEC.md).

Sprites are drawn SS times too large and scaled down, for smooth edges.
"""

import math
from functools import lru_cache

import pygame

from . import maze

TILE = 24
SS = 4

BLACK = (9, 9, 16)
WHITE = (244, 241, 232)
YELLOW = (255, 214, 10)
PEACH = (255, 190, 152)
RED = (240, 52, 52)
MUTED = (128, 130, 156)
FRIGHT_BLUE = (40, 62, 220)
GHOST_COLORS = {"blinky": RED, "pinky": (255, 158, 205),
                "inky": (52, 214, 226), "clyde": (255, 158, 48)}

# (wall fill, wall outline), changing every level
WALLS = (
    ((22, 28, 96), (74, 98, 255)),
    ((14, 66, 62), (46, 200, 168)),
    ((82, 24, 72), (232, 84, 176)),
    ((88, 44, 16), (244, 138, 52)),
    ((58, 34, 104), (162, 116, 250)),
)

# 5x7 pixel font: five columns per character, lowest bit at the top
FONT = {k: bytes.fromhex(v) for k, v in {
    " ": "0000000000", "!": "00005F0000", "-": "0808080808", ".": "0060600000",
    "/": "2010080402", ":": "0036360000", ">": "007F3E1C08", "'": "0005030000",
    "0": "3E5149453E", "1": "00427F4000", "2": "4261514946", "3": "2141454B31",
    "4": "1814127F10", "5": "2745454539", "6": "3C4A494930", "7": "0171090503",
    "8": "3649494936", "9": "064949291E",
    "A": "7E1111117E", "B": "7F49494936", "C": "3E41414122", "D": "7F4141221C",
    "E": "7F49494941", "F": "7F09090901", "G": "3E4149497A", "H": "7F0808087F",
    "I": "00417F4100", "J": "2040413F01", "K": "7F08142241", "L": "7F40404040",
    "M": "7F020C027F", "N": "7F0408107F", "O": "3E4141413E", "P": "7F09090906",
    "Q": "3E4151215E", "R": "7F09192946", "S": "4649494931", "T": "01017F0101",
    "U": "3F4040403F", "V": "1F2040201F", "W": "3F4038403F", "X": "6314081463",
    "Y": "0708700807", "Z": "6151494543",
}.items()}


@lru_cache(512)
def text(string, color, px=3):
    surf = pygame.Surface(((len(string) * 6 - 1) * px, 7 * px), pygame.SRCALPHA)
    for i, char in enumerate(string):
        for col, bits in enumerate(FONT.get(char, FONT[" "])):
            for row in range(7):
                if bits >> row & 1:
                    surf.fill(color, ((i * 6 + col) * px, row * px, px, px))
    return surf


def draw_text(target, string, color, center, px=3):
    surf = text(string, color, px)
    target.blit(surf, surf.get_rect(center=center))


# --- maze ----------------------------------------------------------------

@lru_cache(32)
def maze_image(fill, outline):
    big = TILE * SS
    surf = pygame.Surface((maze.COLS * big, maze.ROWS * big))
    surf.fill(BLACK)

    def wall(c, r):
        if c in (-1, maze.COLS):  # walls beside the tunnel run off the screen
            return r in (maze.TUNNEL_ROW - 1, maze.TUNNEL_ROW + 1)
        return 0 <= r < maze.ROWS and maze.cell(c, r) == "#"

    # Draw one merged shape slightly large, then again smaller on top: the
    # part left showing is an even outline.
    for radius, color in ((int(.21 * big), outline), (int(.12 * big), fill)):
        for r in range(maze.ROWS):
            for c in range(-1, maze.COLS + 1):
                if not wall(c, r):
                    continue
                x, y = c * big + big // 2, r * big + big // 2
                right, down = wall(c + 1, r), wall(c, r + 1)
                pygame.draw.circle(surf, color, (x, y), radius)
                if right:
                    surf.fill(color, (x, y - radius, big, 2 * radius))
                if down:
                    surf.fill(color, (x - radius, y, 2 * radius, big))
                if right and down and wall(c + 1, r + 1):
                    surf.fill(color, (x, y, big, big))
    for c, r in maze.find("-"):
        surf.fill(GHOST_COLORS["pinky"], (c * big, (r + .4) * big, big, .2 * big))
    return pygame.transform.smoothscale(surf, (maze.COLS * TILE, maze.ROWS * TILE))


# --- sprites -------------------------------------------------------------

def canvas(size):
    return pygame.Surface((size * SS, size * SS), pygame.SRCALPHA)


def shrink(surf):
    return pygame.transform.smoothscale(surf, (surf.get_width() // SS, surf.get_height() // SS))


@lru_cache(512)
def pac(mouth, direction, size=38):
    """mouth: half the opening in degrees; 180 means Pac-Man has vanished."""
    surf = canvas(size)
    middle = size * SS / 2
    if mouth >= 178:
        return shrink(surf)
    if mouth < 2:
        pygame.draw.circle(surf, YELLOW, (middle, middle), middle - SS)
        return shrink(surf)
    facing = math.degrees(math.atan2(direction[1], direction[0]))
    points = [(middle - direction[0] * middle * .12, middle - direction[1] * middle * .12)]
    for i in range(61):
        a = math.radians(facing + mouth + (360 - 2 * mouth) * i / 60)
        points.append((middle + (middle - SS) * math.cos(a), middle + (middle - SS) * math.sin(a)))
    pygame.draw.polygon(surf, YELLOW, points)
    return shrink(surf)


@lru_cache(256)
def ghost(name, direction, frame, mode="normal", size=38):
    """mode: normal, fright, flash or eyes"""
    surf = canvas(size)
    s = size * SS
    if mode != "eyes":
        body = {"fright": FRIGHT_BLUE, "flash": WHITE}.get(mode) or GHOST_COLORS[name]
        left, right, r = .05 * s, .95 * s, .45 * s
        pygame.draw.circle(surf, body, (s / 2, .03 * s + r), r)
        surf.fill(body, (left, .03 * s + r, right - left, .37 * s))
        feet = 3 if frame else 4
        w = (right - left) / feet
        for i in range(feet):
            pygame.draw.ellipse(surf, body, (left + i * w, .70 * s, w + 1, .27 * s))
    if mode in ("fright", "flash"):
        face = PEACH if mode == "fright" else RED
        for x in (.33, .67):
            pygame.draw.circle(surf, face, (x * s, .40 * s), .06 * s)
        zigzag = [((.2 + .1 * i) * s, (.66 if i % 2 else .60) * s) for i in range(7)]
        pygame.draw.lines(surf, face, False, zigzag, int(.05 * s))
        for p in zigzag:
            pygame.draw.circle(surf, face, p, .024 * s)
    else:
        dx, dy = direction
        for x in (.30, .70):
            cx, cy = (x + .05 * dx) * s, (.40 + .05 * dy) * s
            pygame.draw.ellipse(surf, WHITE, (cx - .13 * s, cy - .16 * s, .26 * s, .32 * s))
            pygame.draw.circle(surf, (30, 40, 160), (cx + .06 * dx * s, cy + .08 * dy * s), .075 * s)
    return shrink(surf)


@lru_cache(32)
def fruit(name, size=36):
    surf = canvas(size)
    s = size * SS
    green, brown = (72, 190, 84), (156, 98, 52)

    def circle(color, x, y, r):
        pygame.draw.circle(surf, color, (x * s, y * s), r * s)

    def poly(color, *pts):
        pygame.draw.polygon(surf, color, [(x * s, y * s) for x, y in pts])

    def line(color, a, b, w):
        pygame.draw.line(surf, color, (a[0] * s, a[1] * s), (b[0] * s, b[1] * s), int(w * s))

    def rect(color, x, y, w, h, radius=0):
        pygame.draw.rect(surf, color, (x * s, y * s, w * s, h * s), border_radius=int(radius * s))

    if name == "cherry":
        line(brown, (.30, .62), (.78, .12), .06)
        line(brown, (.68, .70), (.78, .12), .06)
        circle(RED, .28, .68, .20)
        circle(RED, .68, .76, .20)
        circle(WHITE, .22, .63, .045)
        circle(WHITE, .62, .71, .045)
    elif name == "strawberry":
        circle(RED, .32, .42, .22)
        circle(RED, .68, .42, .22)
        poly(RED, (.13, .52), (.32, .22), (.68, .22), (.87, .52), (.5, .95))
        poly(green, (.2, .2), (.5, .3), (.8, .2), (.62, .38), (.5, .5), (.38, .38))
        line(green, (.5, .08), (.5, .28), .07)
        for x, y in ((.28, .5), (.5, .6), (.72, .5), (.4, .74), (.6, .74)):
            circle(WHITE, x, y, .03)
    elif name == "orange":
        circle((255, 146, 30), .5, .58, .36)
        line(brown, (.5, .26), (.5, .1), .07)
        poly(green, (.5, .2), (.68, .06), (.88, .12), (.7, .26))
    elif name == "apple":
        circle(RED, .36, .52, .26)
        circle(RED, .64, .52, .26)
        circle(RED, .42, .68, .24)
        circle(RED, .58, .68, .24)
        line(brown, (.5, .36), (.58, .08), .07)
        circle(WHITE, .27, .46, .05)
    elif name == "melon":
        circle(green, .5, .6, .35)
        for x in (.34, .5, .66):
            line((30, 118, 56), (x, .36), (x, .84), .05)
        line(brown, (.5, .28), (.5, .08), .07)
        line(brown, (.36, .1), (.64, .1), .07)
    elif name == "galaxian":
        poly(YELLOW, (.5, .08), (.64, .36), (.92, .2), (.8, .62), (.5, .72), (.2, .62), (.08, .2), (.36, .36))
        poly(RED, (.5, .08), (.62, .34), (.5, .52), (.38, .34))
        rect((74, 98, 255), .44, .68, .12, .26)
    elif name == "bell":
        circle(YELLOW, .5, .40, .28)
        rect(YELLOW, .22, .40, .56, .34)
        rect(YELLOW, .12, .70, .76, .12, .05)
        circle(WHITE, .5, .86, .09)
    elif name == "key":
        circle((52, 214, 226), .5, .27, .21)
        circle(BLACK, .5, .22, .08)
        rect(WHITE, .44, .46, .12, .48)
        rect(WHITE, .54, .64, .16, .09)
        rect(WHITE, .54, .82, .16, .09)
    return shrink(surf)


@lru_cache(8)
def pellet(radius):
    size = 2 * radius + 2
    surf = canvas(size)
    pygame.draw.circle(surf, PEACH, (size * SS / 2, size * SS / 2), radius * SS)
    return shrink(surf)

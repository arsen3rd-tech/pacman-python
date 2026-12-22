"""The window: main menu, input and drawing."""

import pygame

from . import art, maze, storage
from .art import MUTED, PEACH, RED, TILE, WHITE, YELLOW, draw_text
from .audio import Audio
from .rules import DIFFICULTIES, FPS, FRUITS
from .world import DOWN, LEFT, RIGHT, UP, World

WIDTH, HEIGHT = maze.COLS * TILE, 36 * TILE  # three rows above the maze, two below
MAZE_TOP = 3 * TILE

UP_KEYS, LEFT_KEYS = (pygame.K_w, pygame.K_UP), (pygame.K_a, pygame.K_LEFT)
DOWN_KEYS, RIGHT_KEYS = (pygame.K_s, pygame.K_DOWN), (pygame.K_d, pygame.K_RIGHT)
STEER = {key: direction for keys, direction in ((UP_KEYS, UP), (LEFT_KEYS, LEFT),
         (DOWN_KEYS, DOWN), (RIGHT_KEYS, RIGHT)) for key in keys}
CONFIRM = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
MOUTH = (0, 20, 42, 20)


def to_px(x, y):
    return (x + .5) * TILE, MAZE_TOP + (y + .5) * TILE


def ghost_mode(frightened, left, total):
    """Blue, then flashing white for the last two seconds (or last half, if short)."""
    if not frightened:
        return "normal"
    return "flash" if left < min(2, total / 2) and int(left * 5) % 2 == 0 else "fright"


class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Pac-Man")
        pygame.display.set_icon(art.pac(42, RIGHT))
        desktop_h = pygame.display.get_desktop_sizes()[0][1]
        scale = min(1, (desktop_h - 130) / HEIGHT)  # leave room for menu bar and Dock
        self.window = pygame.display.set_mode(
            (int(WIDTH * scale), int(HEIGHT * scale)), pygame.RESIZABLE)
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        self.high_scores, sound, self.difficulty = storage.load()
        self.audio = Audio(sound)
        self.screen = "menu"  # menu or game
        self.choice = 0
        self.paused = False
        self.world = None
        self.ticks = 0
        self.running = True

    def save(self):
        storage.save(storage.Save(self.high_scores, self.audio.enabled, self.difficulty))

    @property
    def high_score(self):
        return self.high_scores[self.difficulty]

    def run(self):
        clock = pygame.time.Clock()
        behind = 0.0
        while self.running:
            behind = min(behind + clock.tick(FPS) / 1000, .1)
            for event in pygame.event.get():
                self.handle(event)
            while behind >= 1 / FPS:
                behind -= 1 / FPS
                self.update()
            self.draw()
            self.present()
        self.save()
        pygame.quit()

    def present(self):
        ww, wh = self.window.get_size()
        scale = min(ww / WIDTH, wh / HEIGHT)
        size = max(1, int(WIDTH * scale)), max(1, int(HEIGHT * scale))
        image = self.canvas if size == (WIDTH, HEIGHT) else pygame.transform.smoothscale(self.canvas, size)
        self.window.fill(art.BLACK)
        self.window.blit(image, ((ww - size[0]) // 2, (wh - size[1]) // 2))
        pygame.display.flip()

    # --- input -----------------------------------------------------------

    def handle(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.WINDOWFOCUSLOST and self.screen == "game":
            self.set_paused(True)
        elif event.type == pygame.KEYDOWN:
            if self.screen == "menu":
                self.menu_key(event.key)
            else:
                self.game_key(event.key)

    def menu_items(self):
        return ["PLAY", f"DIFFICULTY: {self.difficulty.upper()}",
                f"SOUND: {'ON' if self.audio.enabled else 'OFF'}", "QUIT"]

    def menu_key(self, key):
        if key in UP_KEYS + DOWN_KEYS:
            self.choice = (self.choice + (1 if key in DOWN_KEYS else -1)) % 4
            self.audio.play("select")
        elif self.choice == 1 and (key in CONFIRM or key in LEFT_KEYS + RIGHT_KEYS):
            names = list(DIFFICULTIES)
            step = -1 if key in LEFT_KEYS else 1
            self.difficulty = names[(names.index(self.difficulty) + step) % len(names)]
            self.audio.play("select")
            self.save()
        elif key in CONFIRM:
            if self.choice == 0:
                self.start_game()
            elif self.choice == 2:
                self.audio.enabled = not self.audio.enabled
                self.audio.play("select")
                self.save()
            else:
                self.running = False

    def game_key(self, key):
        if self.world.phase == "over":
            if key in CONFIRM or key == pygame.K_ESCAPE:
                self.go_to_menu()
        elif self.paused and key == pygame.K_q:
            self.go_to_menu()
        elif key in (pygame.K_p, pygame.K_ESCAPE) or (self.paused and key in CONFIRM):
            self.set_paused(not self.paused)
        elif key == pygame.K_r and not self.paused:
            self.world.boost()
        elif key in STEER and not self.paused:
            self.world.steer(STEER[key])

    def start_game(self):
        self.world = World(self.high_score, difficulty=self.difficulty)
        self.screen, self.paused = "game", False
        self.audio.stop()
        self.audio.play("start")

    def go_to_menu(self):
        self.audio.stop()
        self.audio.pause(False)
        self.screen, self.choice, self.paused = "menu", 0, False
        self.save()

    def set_paused(self, paused):
        if self.world.phase != "over":
            self.paused = paused
            self.audio.pause(paused)

    # --- update ----------------------------------------------------------

    def update(self):
        if self.paused:
            return
        self.ticks += 1
        if self.screen != "game":
            return
        w = self.world
        w.step()
        for name in w.events:
            self.audio.play(name)
        self.high_scores[self.difficulty] = w.high_score
        if "game_over" in w.events:
            self.save()
        w.events.clear()

        loop = None
        if w.phase == "play":
            if any(g.state in ("eyes", "entering") for g in w.ghosts):
                loop = "eyes"
            else:
                loop = "fright" if w.fright_left > 0 else "siren"
        self.audio.set_loop(loop)

    # --- drawing ---------------------------------------------------------

    def draw(self):
        self.canvas.fill(art.BLACK)
        if self.screen == "menu":
            self.draw_menu()
        else:
            self.draw_game()
            if self.paused:
                self.draw_pause()

    def sprite(self, image, x, y):
        self.canvas.blit(image, image.get_rect(center=(round(x), round(y))))

    def draw_menu(self):
        c, mid = self.canvas, WIDTH // 2
        draw_text(c, f"HIGH SCORE - {self.difficulty.upper()}", MUTED, (mid, 40))
        draw_text(c, str(self.high_score), WHITE, (mid, 70))
        draw_text(c, "PAC-MAN", YELLOW, (mid, 190), 14)

        # A chase that runs one way, then back with the roles swapped.
        t = self.ticks * 2.4 % (2 * (WIDTH + 400))
        frame = self.ticks // 8 % 2
        chasing = t < WIDTH + 400
        x = t - 50 if chasing else WIDTH + 50 - (t - WIDTH - 400)
        y = 310
        mouth = MOUTH[self.ticks // 4 % 4]
        if chasing:
            self.sprite(art.pac(mouth, RIGHT), x, y)
            for i, name in enumerate(art.GHOST_COLORS):
                self.sprite(art.ghost(name, RIGHT, frame), x - 80 - i * 46, y)
        else:
            for i, name in enumerate(art.GHOST_COLORS):
                self.sprite(art.ghost(name, LEFT, frame, "fright"), x + i * 46, y)
            self.sprite(art.pac(mouth, LEFT), x + 4 * 46 + 40, y)

        for i, item in enumerate(self.menu_items()):
            selected = i == self.choice
            y = 392 + i * 46
            draw_text(c, item, YELLOW if selected else WHITE, (mid, y), 4)
            if selected:
                self.sprite(art.pac(30, RIGHT, 28), mid - len(item) * 12 - 34, y)

        for i, (name, points) in enumerate(dict(FRUITS).items()):
            x, y = 96 + i % 4 * 160, 600 + i // 4 * 84
            self.sprite(art.fruit(name), x, y)
            draw_text(c, str(points), MUTED, (x, y + 34), 2)

        draw_text(c, "WASD/ARROWS  MOVE    ENTER  SELECT    P  PAUSE", MUTED, (mid, HEIGHT - 50), 2)

    def draw_game(self):
        w, c = self.world, self.canvas
        fill, outline = art.WALLS[(w.level - 1) % len(art.WALLS)]
        if w.phase == "clear" and w.phase_left < 1.8 and int(w.phase_left * 5) % 2:
            outline = WHITE
        c.blit(art.maze_image(fill, outline), (0, MAZE_TOP))

        for col, row in w.dots:
            x, y = to_px(col, row)
            c.fill(PEACH, (x - 2, y - 2, 5, 5))
        if w.phase != "play" or self.ticks // 10 % 2:
            for col, row in w.powers:
                self.sprite(art.pellet(9), *to_px(col, row))
        if w.fruit is not None:
            self.sprite(art.fruit(w.rules.fruit[0]), *to_px(13.5, 17))

        self.draw_actors()
        if w.popup:
            string, x, y, _ = w.popup
            draw_text(c, string, (52, 214, 226), to_px(x, y), 2)
        if w.phase == "ready":
            draw_text(c, "READY!", YELLOW, to_px(13.5, 17))
        elif w.phase == "over":
            draw_text(c, "GAME OVER", RED, to_px(13.5, 17))
            if self.ticks // 30 % 2:
                draw_text(c, "PRESS ENTER", WHITE, (WIDTH // 2, HEIGHT - 24), 2)
        self.draw_hud()

    def draw_actors(self):
        w = self.world
        pac = w.pac
        if w.phase == "dying":
            done = 1 - max(0, w.phase_left) / w.phase_length
            self.sprite(art.pac(int(min(1, done * 1.25) * 45) * 4, UP), *to_px(pac.x, pac.y))
            return
        if w.phase == "over":
            return
        if w.phase != "ghost_eaten":  # the score is shown there instead
            still = w.phase in ("ready", "caught", "clear")
            mouth = 0 if still else MOUTH[self.ticks // 2 % 4] if pac.moving else 20
            self.sprite(art.pac(mouth, pac.dir), *to_px(pac.x, pac.y))
        if w.phase == "clear":
            return
        for g in reversed(w.ghosts):
            if w.phase == "ghost_eaten" and g is w.just_eaten:
                continue
            if g.state in ("eyes", "entering"):
                mode = "eyes"
            else:
                mode = ghost_mode(g.frightened, w.fright_left, w.rules.fright_seconds)
            bob = 0
            if g.state == "house":
                bob = (abs(self.ticks % 40 - 20) - 10) / 10 * 5
            x, y = to_px(g.x, g.y)
            self.sprite(art.ghost(g.name, g.dir, self.ticks // 8 % 2, mode), x, y + bob)

    def draw_hud(self):
        w, c = self.world, self.canvas
        for label, value, x in (("SCORE", w.score, 110), ("HIGH SCORE", w.high_score, WIDTH // 2),
                                ("LEVEL", w.level, WIDTH - 110)):
            draw_text(c, label, MUTED, (x, 20), 2)
            draw_text(c, str(value), WHITE, (x, 46))
        y = HEIGHT - 24
        if w.phase != "over":  # PRESS ENTER is shown there instead
            draw_text(c, w.difficulty.upper(), MUTED, (WIDTH // 2, y), 2)
        for i in range(min(w.lives - 1, 5)):
            self.sprite(art.pac(30, LEFT, 30), 40 + i * 38, y)
        for i, level in enumerate(range(w.level, max(0, w.level - 7), -1)):
            name = FRUITS[min(level, len(FRUITS)) - 1][0]
            self.sprite(art.fruit(name, 32), WIDTH - 40 - i * 38, y)

    def draw_pause(self):
        box = pygame.Rect(0, 0, 400, 200)
        box.center = WIDTH // 2, HEIGHT // 2
        self.canvas.fill(art.BLACK, box)
        pygame.draw.rect(self.canvas, YELLOW, box, 3)
        draw_text(self.canvas, "PAUSED", YELLOW, (box.centerx, box.y + 60), 5)
        draw_text(self.canvas, "P  CONTINUE", WHITE, (box.centerx, box.y + 120), 2)
        draw_text(self.canvas, "Q  MAIN MENU", WHITE, (box.centerx, box.y + 150), 2)

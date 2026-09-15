"""A complete, deterministic solo encounter for the first playable build."""

from __future__ import annotations

from dataclasses import dataclass, field
from math import hypot

WIDTH, HEIGHT = 960, 540
SEED = 7


@dataclass
class Enemy:
    x: float
    y: float
    alive: bool = True
    hit_cooldown: float = 0.0


@dataclass
class Encounter:
    """Fixed layout and rules; rendering and input are kept outside this model."""

    x: float = 120.0
    y: float = 270.0
    health: int = 5
    crystals: list[tuple[float, float]] = field(
        default_factory=lambda: [(300, 145), (510, 390), (735, 160)]
    )
    enemies: list[Enemy] = field(
        default_factory=lambda: [Enemy(390, 255), Enemy(680, 330), Enemy(790, 260)]
    )
    attack_cooldown: float = 0.0
    attack_flash: float = 0.0
    damage_cooldown: float = 0.0
    status: str = "playing"

    def update(self, dt: float, horizontal: float, vertical: float, attack: bool) -> None:
        if self.status != "playing":
            return
        dt = min(max(dt, 0.0), 0.05)
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
        self.attack_flash = max(0.0, self.attack_flash - dt)
        self.damage_cooldown = max(0.0, self.damage_cooldown - dt)
        length = hypot(horizontal, vertical)
        if length:
            self.x = min(910, max(50, self.x + horizontal / length * 230 * dt))
            self.y = min(485, max(95, self.y + vertical / length * 230 * dt))

        if attack and self.attack_cooldown == 0:
            self.attack_cooldown = 0.55
            self.attack_flash = 0.22
            for enemy in self.enemies:
                if enemy.alive and hypot(enemy.x - self.x, enemy.y - self.y) < 105:
                    enemy.alive = False

        self.crystals = [
            crystal
            for crystal in self.crystals
            if hypot(crystal[0] - self.x, crystal[1] - self.y) >= 32
        ]
        for enemy in self.enemies:
            if not enemy.alive:
                continue
            distance = hypot(self.x - enemy.x, self.y - enemy.y)
            if distance > 25:
                enemy.x += (self.x - enemy.x) / distance * 72 * dt
                enemy.y += (self.y - enemy.y) / distance * 72 * dt
            if distance < 37 and self.damage_cooldown == 0:
                self.health -= 1
                self.damage_cooldown = 1.0
                if self.health <= 0:
                    self.status = "lost"
                    return

        if not self.crystals and all(not enemy.alive for enemy in self.enemies):
            if hypot(self.x - 845, self.y - 270) < 55:
                self.status = "won"


def run(resolution: tuple[int, int] = (960, 540)) -> int:
    """Open the solo encounter. A replay always starts from the same layout."""
    import pygame

    pygame.init()
    screen = pygame.display.set_mode(resolution, pygame.RESIZABLE)
    pygame.display.set_caption("Kaiju Guardians - First Playable")
    canvas = pygame.Surface((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    title = pygame.font.Font(None, 48)
    body = pygame.font.Font(None, 28)
    encounter = Encounter()
    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                encounter = Encounter()
        keys = pygame.key.get_pressed()
        encounter.update(
            dt,
            int(keys[pygame.K_d] or keys[pygame.K_RIGHT])
            - int(keys[pygame.K_a] or keys[pygame.K_LEFT]),
            int(keys[pygame.K_s] or keys[pygame.K_DOWN])
            - int(keys[pygame.K_w] or keys[pygame.K_UP]),
            bool(keys[pygame.K_SPACE]),
        )
        _draw(canvas, encounter, pygame, title, body)
        size = screen.get_size()
        scale = min(size[0] / WIDTH, size[1] / HEIGHT)
        image = pygame.transform.smoothscale(
            canvas, (max(1, int(WIDTH * scale)), max(1, int(HEIGHT * scale)))
        )
        screen.fill((8, 16, 28))
        screen.blit(image, image.get_rect(center=screen.get_rect().center))
        pygame.display.flip()
    pygame.quit()
    return 0


def _draw(surface, game: Encounter, pg, title, body) -> None:
    """Draw original vector-like art directly with Pygame primitives."""
    surface.fill((20, 47, 61))
    for i in range(0, WIDTH, 48):
        pg.draw.line(surface, (24, 59, 68), (i, 75), (i + 90, HEIGHT), 2)
    for i in range(85, HEIGHT, 48):
        pg.draw.line(surface, (27, 65, 70), (0, i), (WIDTH, i), 2)
    pg.draw.rect(surface, (18, 36, 49), (0, 0, WIDTH, 75))
    pg.draw.rect(surface, (47, 112, 107), (24, 92, 912, 424), 3, 20)
    for x, y, radius in [(170, 145, 30), (575, 105, 24), (610, 450, 38)]:
        pg.draw.circle(surface, (39, 92, 88), (x, y), radius)
        pg.draw.circle(surface, (62, 142, 125), (x, y), radius, 3)
    # The exit beacon is visually locked until the two objectives are complete.
    ready = not game.crystals and all(not e.alive for e in game.enemies)
    pg.draw.circle(surface, (34, 60, 71), (845, 270), 47)
    pg.draw.circle(surface, (103, 227, 184) if ready else (84, 113, 126), (845, 270), 40, 5)
    pg.draw.polygon(surface, (138, 246, 203) if ready else (87, 126, 137),
                    [(845, 239), (865, 270), (845, 301), (825, 270)])
    for x, y in game.crystals:
        pg.draw.circle(surface, (43, 121, 130), (int(x), int(y)), 27)
        pg.draw.polygon(surface, (108, 236, 225),
                        [(x, y - 23), (x + 17, y), (x, y + 23), (x - 17, y)])
        pg.draw.line(surface, (225, 255, 247), (x, y - 15), (x + 7, y), 3)
    for enemy in game.enemies:
        if enemy.alive:
            center = (int(enemy.x), int(enemy.y))
            pg.draw.circle(surface, (36, 35, 58), center, 27)
            pg.draw.circle(surface, (169, 93, 152), center, 22)
            pg.draw.circle(surface, (242, 173, 183), (center[0] - 8, center[1] - 5), 4)
            pg.draw.circle(surface, (242, 173, 183), (center[0] + 8, center[1] - 5), 4)
    center = (int(game.x), int(game.y))
    if game.attack_flash:
        pg.draw.circle(surface, (113, 241, 195), center, 105, 5)
    pg.draw.ellipse(surface, (10, 33, 42), (center[0] - 26, center[1] + 18, 52, 14))
    pg.draw.polygon(surface, (80, 180, 141),
                    [(center[0] - 21, center[1] + 14), (center[0] - 34, center[1] + 27),
                     (center[0] - 26, center[1] - 14), (center[0], center[1] - 31),
                     (center[0] + 25, center[1] - 9), (center[0] + 22, center[1] + 21)])
    pg.draw.circle(surface, (125, 219, 169), (center[0], center[1] - 6), 22)
    pg.draw.circle(surface, (11, 48, 54), (center[0] + 9, center[1] - 12), 4)
    surface.blit(body.render("KAIJU GUARDIANS  /  TEMPLE CLEARING", True, (203, 248, 224)), (24, 18))
    surface.blit(body.render(f"HEALTH {'*' * game.health}    CRYSTALS {3 - len(game.crystals)}/3    SHADOWS {sum(e.alive for e in game.enemies)}/3", True, (226, 243, 236)), (24, 48))
    surface.blit(body.render("WASD / ARROWS move   SPACE pulse   R restart   ESC quit", True, (207, 231, 221)), (260, 510))
    if game.status != "playing":
        overlay = pg.Surface((WIDTH, HEIGHT), pg.SRCALPHA)
        overlay.fill((7, 23, 34, 205))
        surface.blit(overlay, (0, 0))
        message = "TEMPLE SAVED!" if game.status == "won" else "GUARDIAN DOWN"
        subtitle = "You restored the beacon." if game.status == "won" else "The shadows overwhelmed you."
        for font, line, y in [(title, message, 220), (body, subtitle, 275), (body, "Press R to play again or ESC to quit", 315)]:
            image = font.render(line, True, (162, 244, 205))
            surface.blit(image, image.get_rect(center=(WIDTH // 2, y)))

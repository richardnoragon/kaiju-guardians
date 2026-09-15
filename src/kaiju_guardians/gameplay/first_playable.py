"""A deterministic local cooperative encounter for one to three players."""

from __future__ import annotations

from dataclasses import dataclass, field
from math import hypot

WIDTH, HEIGHT = 960, 540
ROLES = ("Godzilla", "Kong", "Suko")
STARTS = ((120.0, 270.0), (120.0, 320.0), (120.0, 220.0))
SPEEDS = (220, 245, 270)
PULSE_RADII = (105, 88, 76)


@dataclass
class Enemy:
    x: float
    y: float
    alive: bool = True


@dataclass
class Player:
    role: str
    x: float
    y: float
    health: int = 5
    active: bool = False
    attack_cooldown: float = 0.0
    attack_flash: float = 0.0
    damage_cooldown: float = 0.0

    @property
    def alive(self) -> bool:
        return self.active and self.health > 0


@dataclass
class Encounter:
    """Fixed layout and rules; rendering and input are kept outside this model."""

    players: list[Player] = field(
        default_factory=lambda: [
            Player(role, *position, active=index == 0)
            for index, (role, position) in enumerate(zip(ROLES, STARTS))
        ]
    )
    crystals: list[tuple[float, float]] = field(
        default_factory=lambda: [(300, 145), (510, 390), (735, 160)]
    )
    enemies: list[Enemy] = field(
        default_factory=lambda: [Enemy(390, 255), Enemy(680, 330), Enemy(790, 260)]
    )
    status: str = "playing"

    def toggle_player(self, index: int) -> bool:
        """Allow drop-in/out while retaining at least one local guardian."""
        if self.status != "playing" or not 0 <= index < len(self.players):
            return False
        player = self.players[index]
        if player.active and sum(p.active for p in self.players) == 1:
            return False
        player.active = not player.active
        if player.active and player.health == 0:
            player.health = 5
            player.x, player.y = STARTS[index]
        return True

    def update(self, dt: float, inputs: dict[int, tuple[float, float, bool]]) -> None:
        if self.status != "playing":
            return
        dt = min(max(dt, 0.0), 0.05)
        for index, player in enumerate(self.players):
            if not player.alive:
                continue
            player.attack_cooldown = max(0.0, player.attack_cooldown - dt)
            player.attack_flash = max(0.0, player.attack_flash - dt)
            player.damage_cooldown = max(0.0, player.damage_cooldown - dt)
            horizontal, vertical, attack = inputs.get(index, (0, 0, False))
            length = hypot(horizontal, vertical)
            if length:
                player.x = min(
                    910, max(50, player.x + horizontal / length * SPEEDS[index] * dt)
                )
                player.y = min(
                    485, max(95, player.y + vertical / length * SPEEDS[index] * dt)
                )
            if attack and player.attack_cooldown == 0:
                player.attack_cooldown = 0.55
                player.attack_flash = 0.22
                for enemy in self.enemies:
                    if enemy.alive and hypot(enemy.x - player.x, enemy.y - player.y) < PULSE_RADII[index]:
                        enemy.alive = False
            self.crystals = [
                crystal
                for crystal in self.crystals
                if hypot(crystal[0] - player.x, crystal[1] - player.y) >= 32
            ]

        living = [player for player in self.players if player.alive]
        for enemy in self.enemies:
            if not enemy.alive or not living:
                continue
            target = min(living, key=lambda p: hypot(p.x - enemy.x, p.y - enemy.y))
            distance = hypot(target.x - enemy.x, target.y - enemy.y)
            if distance > 25:
                enemy.x += (target.x - enemy.x) / distance * 72 * dt
                enemy.y += (target.y - enemy.y) / distance * 72 * dt
            if distance < 37 and target.damage_cooldown == 0:
                target.health -= 1
                target.damage_cooldown = 1.0

        if not any(player.alive for player in self.players):
            self.status = "lost"
            return

        if not self.crystals and all(not enemy.alive for enemy in self.enemies):
            if any(
                player.alive and hypot(player.x - 845, player.y - 270) < 55
                for player in self.players
            ):
                self.status = "won"


def run(resolution: tuple[int, int] = (960, 540)) -> int:
    """Open local co-op; one player is active until others join."""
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
            elif event.type == pygame.KEYDOWN and event.key in (
                pygame.K_1, pygame.K_2, pygame.K_3
            ):
                encounter.toggle_player(event.key - pygame.K_1)
        keys = pygame.key.get_pressed()
        encounter.update(dt, {
            0: (int(keys[pygame.K_d]) - int(keys[pygame.K_a]),
                int(keys[pygame.K_s]) - int(keys[pygame.K_w]),
                bool(keys[pygame.K_SPACE])),
            1: (int(keys[pygame.K_RIGHT]) - int(keys[pygame.K_LEFT]),
                int(keys[pygame.K_DOWN]) - int(keys[pygame.K_UP]),
                bool(keys[pygame.K_RCTRL])),
            2: (int(keys[pygame.K_l]) - int(keys[pygame.K_j]),
                int(keys[pygame.K_k]) - int(keys[pygame.K_i]),
                bool(keys[pygame.K_RETURN])),
        })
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
    colors = [(125, 219, 169), (247, 190, 101), (126, 197, 248)]
    for index, player in enumerate(game.players):
        if not player.active:
            continue
        center = (int(player.x), int(player.y))
        color = colors[index] if player.alive else (90, 107, 111)
        if player.attack_flash:
            pg.draw.circle(surface, color, center, PULSE_RADII[index], 5)
        pg.draw.ellipse(surface, (10, 33, 42), (center[0] - 26, center[1] + 18, 52, 14))
        pg.draw.polygon(surface, (80, 180, 141) if index == 0 else color,
                        [(center[0] - 21, center[1] + 14), (center[0] - 34, center[1] + 27),
                         (center[0] - 26, center[1] - 14), (center[0], center[1] - 31),
                         (center[0] + 25, center[1] - 9), (center[0] + 22, center[1] + 21)])
        pg.draw.circle(surface, color, (center[0], center[1] - 6), 22)
        pg.draw.circle(surface, (11, 48, 54), (center[0] + 9, center[1] - 12), 4)
        label = body.render(str(index + 1), True, (8, 31, 40))
        surface.blit(label, label.get_rect(center=(center[0], center[1] - 6)))
    surface.blit(body.render("KAIJU GUARDIANS  /  TEMPLE CLEARING", True, (203, 248, 224)), (24, 18))
    surface.blit(body.render(f"CRYSTALS {3 - len(game.crystals)}/3    SHADOWS {sum(e.alive for e in game.enemies)}/3", True, (226, 243, 236)), (24, 48))
    status = "   ".join(
        f"{index + 1}:{player.role} {'*' * player.health if player.active else 'OUT'}"
        for index, player in enumerate(game.players)
    )
    surface.blit(body.render(status, True, (218, 235, 224)), (390, 48))
    surface.blit(body.render("1/2/3 join or leave   P1 WASD+SPACE   P2 ARROWS+RCTRL   P3 IJKL+ENTER", True, (207, 231, 221)), (35, 510))
    if game.status != "playing":
        overlay = pg.Surface((WIDTH, HEIGHT), pg.SRCALPHA)
        overlay.fill((7, 23, 34, 205))
        surface.blit(overlay, (0, 0))
        message = "TEMPLE SAVED!" if game.status == "won" else "GUARDIANS DOWN"
        subtitle = "You restored the beacon." if game.status == "won" else "The shadows overwhelmed you."
        for font, line, y in [(title, message, 220), (body, subtitle, 275), (body, "R replay   ESC quit", 315)]:
            image = font.render(line, True, (162, 244, 205))
            surface.blit(image, image.get_rect(center=(WIDTH // 2, y)))

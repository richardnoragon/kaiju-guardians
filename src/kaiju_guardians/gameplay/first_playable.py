"""A deterministic local cooperative encounter for one to three players."""

from __future__ import annotations

from dataclasses import dataclass, field
from math import hypot
from typing import Any, Mapping

from kaiju_guardians.gameplay.first_playable_content import (
    COLORS,
    HEIGHT,
    LEVELS,
    PULSE_RADII,
    ROLES,
    SPEEDS,
    STARTS,
    WIDTH,
)
from kaiju_guardians.gameplay.splash_screen import Lobby, draw_splash

try:
    from kaiju_guardians.utils.pygame_compat import pygame
except ImportError:  # Rules and tests also run without a display dependency.
    pygame = None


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
    """Fixed layout and rules, independent of rendering and input."""

    players: list[Player] = field(
        default_factory=lambda: [
            Player(role, position[0], position[1], active=index == 0)
            for index, (role, position) in enumerate(zip(ROLES, STARTS))
        ]
    )
    crystals: list[tuple[float, float]] = field(
        default_factory=lambda: list(LEVELS[0].crystals)
    )
    enemies: list[Enemy] = field(
        default_factory=lambda: [Enemy(x, y) for x, y in LEVELS[0].enemies]
    )
    status: str = "playing"
    level: int = 1

    @property
    def beacon(self) -> tuple[float, float]:
        return LEVELS[self.level - 1].beacon

    @classmethod
    def with_party(
        cls, roles: list[str], player_count: int, level: int = 1
    ) -> Encounter:
        """Build a repeatable encounter with lobby-selected characters."""
        if sorted(roles) != sorted(ROLES):
            raise ValueError("Each character must be assigned once")
        if not 1 <= player_count <= 3:
            raise ValueError("Player count must be from one to three")
        if not 1 <= level <= len(LEVELS):
            raise ValueError("Unknown level")
        game = cls()
        layout = LEVELS[level - 1]
        game.level = level
        game.crystals = list(layout.crystals)
        game.enemies = [Enemy(x, y) for x, y in layout.enemies]
        for index, player in enumerate(game.players):
            player.role = roles[index]
            player.active = index < player_count
        return game

    def advance(self) -> Encounter | None:
        """Open the next fixed level after activating this one's beacon."""
        if self.status != "won" or self.level == len(LEVELS):
            return None
        roles = [player.role for player in self.players]
        next_game = self.with_party(roles, 1, self.level + 1)
        for old, new in zip(self.players, next_game.players):
            new.active = old.active
        return next_game

    def toggle_player(self, index: int) -> bool:
        """Allow drop-in/out while retaining at least one local guardian."""
        if self.status != "playing" or not 0 <= index < len(self.players):
            return False
        player = self.players[index]
        if player.active and sum(p.active for p in self.players) == 1:
            return False
        if not player.active and player.health == 0:
            return False
        player.active = not player.active
        return True

    def update(
        self, dt: float, inputs: Mapping[int, tuple[float, float, bool]]
    ) -> None:
        if self.status != "playing":
            return
        dt = min(max(dt, 0.0), 0.05)
        for index, player in enumerate(self.players):
            if not player.alive:
                continue
            controls = inputs.get(index, (0, 0, False))
            self._update_player(player, dt, controls)
        living = [player for player in self.players if player.alive]
        for enemy in self.enemies:
            if enemy.alive and living:
                self._update_enemy(enemy, living, dt)
        if not any(player.alive for player in self.players):
            self.status = "lost"
            return
        cleared = all(not enemy.alive for enemy in self.enemies)
        if (
            not self.crystals
            and cleared
            and any(
                player.alive and hypot(
                    player.x - self.beacon[0],
                    player.y - self.beacon[1],
                ) < 55
                for player in self.players
            )
        ):
            self.status = "won"

    def _update_player(
        self,
        player: Player,
        dt: float,
        controls: tuple[float, float, bool],
    ) -> None:
        player.attack_cooldown = max(0.0, player.attack_cooldown - dt)
        player.attack_flash = max(0.0, player.attack_flash - dt)
        player.damage_cooldown = max(0.0, player.damage_cooldown - dt)
        horizontal, vertical, attack = controls
        length = hypot(horizontal, vertical)
        role_index = ROLES.index(player.role)
        if length:
            speed = SPEEDS[role_index] * dt / length
            player.x = min(910, max(50, player.x + horizontal * speed))
            player.y = min(485, max(95, player.y + vertical * speed))
        if attack and player.attack_cooldown == 0:
            player.attack_cooldown = 0.55
            player.attack_flash = 0.22
            for enemy in self.enemies:
                distance = hypot(enemy.x - player.x, enemy.y - player.y)
                if enemy.alive and distance < PULSE_RADII[role_index]:
                    enemy.alive = False
        self.crystals = [
            crystal for crystal in self.crystals
            if hypot(crystal[0] - player.x, crystal[1] - player.y) >= 32
        ]

    @staticmethod
    def _update_enemy(enemy: Enemy, living: list[Player], dt: float) -> None:
        def distance_to(target: Player) -> float:
            return hypot(target.x - enemy.x, target.y - enemy.y)

        target = min(living, key=distance_to)
        distance = distance_to(target)
        if distance > 25:
            enemy.x += (target.x - enemy.x) / distance * 72 * dt
            enemy.y += (target.y - enemy.y) / distance * 72 * dt
        if distance < 37 and target.damage_cooldown == 0:
            target.health -= 1
            target.damage_cooldown = 1.0


def run(resolution: tuple[int, int] = (960, 540)) -> int:
    """Open the character lobby and then the local cooperative encounter."""
    if pygame is None:
        raise RuntimeError("Pygame CE is required to launch the game")
    pygame.init()
    screen = pygame.display.set_mode(resolution, pygame.RESIZABLE)
    pygame.display.set_caption("Kaiju Guardians - First Playable")
    canvas = pygame.Surface((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    title = pygame.font.Font(None, 48)
    body = pygame.font.Font(None, 28)
    lobby = Lobby()
    encounter = Encounter()
    phase = "splash"
    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                running = False
            elif phase == "splash":
                if _handle_splash_event(lobby, event, screen):
                    encounter = Encounter.with_party(
                        lobby.roles, lobby.player_count
                    )
                    phase = "playing"
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    encounter = Encounter.with_party(
                        lobby.roles, lobby.player_count, encounter.level
                    )
                elif event.key in (pygame.K_n, pygame.K_RETURN):
                    next_encounter = encounter.advance()
                    if next_encounter is not None:
                        encounter = next_encounter
                elif event.key == pygame.K_m:
                    phase = "splash"
                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    encounter.toggle_player(event.key - pygame.K_1)
        if phase == "splash":
            draw_splash(canvas, lobby, pygame, title, body)
        else:
            keys = pygame.key.get_pressed()
            player_two_active = encounter.players[1].active
            encounter.update(dt, _read_controls(keys, player_two_active))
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


def _handle_splash_event(lobby: Lobby, event: Any, screen: Any) -> bool:
    """Apply splash input and return True when Start is chosen."""
    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        point = _canvas_point(screen, event.pos)
        return bool(point and lobby.click(*point))
    if event.type != pygame.KEYDOWN:
        return False
    if event.key == pygame.K_RETURN:
        return True
    if event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
        lobby.set_player_count(event.key - pygame.K_1 + 1)
    elif event.key == pygame.K_LEFT:
        lobby.cycle_role(-1)
    elif event.key == pygame.K_RIGHT:
        lobby.cycle_role(1)
    elif event.key == pygame.K_TAB:
        next_slot = (lobby.selected_slot + 1) % lobby.player_count
        lobby.select_slot(next_slot)
    return False


def _read_controls(
    keys: Any, player_two_active: bool
) -> dict[int, tuple[int, int, bool]]:
    arrows_x = int(keys[pygame.K_RIGHT]) - int(keys[pygame.K_LEFT])
    arrows_y = int(keys[pygame.K_DOWN]) - int(keys[pygame.K_UP])
    first_x = int(keys[pygame.K_d]) - int(keys[pygame.K_a])
    first_y = int(keys[pygame.K_s]) - int(keys[pygame.K_w])
    if not player_two_active:
        first_x += arrows_x
        first_y += arrows_y
    return {
        0: (
            first_x,
            first_y,
            bool(keys[pygame.K_SPACE]),
        ),
        1: (
            arrows_x if player_two_active else 0,
            arrows_y if player_two_active else 0,
            bool(keys[pygame.K_RCTRL]),
        ),
        2: (
            int(keys[pygame.K_l]) - int(keys[pygame.K_j]),
            int(keys[pygame.K_k]) - int(keys[pygame.K_i]),
            bool(keys[pygame.K_RETURN]),
        ),
    }


def _canvas_point(
    screen: Any, position: tuple[int, int]
) -> tuple[int, int] | None:
    width, height = screen.get_size()
    scale = min(width / WIDTH, height / HEIGHT)
    left = (width - WIDTH * scale) / 2
    top = (height - HEIGHT * scale) / 2
    x = int((position[0] - left) / scale)
    y = int((position[1] - top) / scale)
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        return x, y
    return None


def _draw(
    surface: Any, game: Encounter, pg: Any, title: Any, body: Any
) -> None:
    """Draw original graphics using small, independent scene layers."""
    _draw_background(surface, game, pg)
    _draw_beacon(surface, game, pg, body)
    _draw_crystals(surface, game, pg)
    _draw_enemies(surface, game, pg)
    _draw_players(surface, game, pg, body)
    _draw_hud(surface, game, body)
    if game.status != "playing":
        _draw_end_screen(surface, game, pg, title, body)


def _draw_background(surface: Any, game: Encounter, pg: Any) -> None:
    layout = LEVELS[game.level - 1]
    surface.fill(layout.background)
    for column in range(0, WIDTH, 48):
        pg.draw.line(surface, (24, 59, 68),
                     (column, 75), (column + 90, HEIGHT), 2)
    for row in range(85, HEIGHT, 48):
        pg.draw.line(surface, (27, 65, 70), (0, row), (WIDTH, row), 2)
    pg.draw.rect(surface, (18, 36, 49), (0, 0, WIDTH, 75))
    pg.draw.rect(surface, (47, 112, 107), (24, 92, 912, 424), 3, 20)
    for x, y, radius in ((170, 145, 30), (575, 105, 24),
                         (610, 450, 38)):
        pg.draw.circle(surface, (39, 92, 88), (x, y), radius)
        pg.draw.circle(surface, (62, 142, 125), (x, y), radius, 3)
    if game.level == 2:
        for x in (210, 570, 760):
            points = ((x - 30, 495), (x, 415), (x + 32, 495))
            pg.draw.polygon(surface, (54, 84, 125), points)
            pg.draw.line(surface, layout.accent,
                         (x, 415), (x + 12, 475), 3)


def _draw_beacon(
    surface: Any, game: Encounter, pg: Any, body: Any
) -> None:
    ready = not game.crystals and all(
        not enemy.alive for enemy in game.enemies
    )
    x, y = (int(value) for value in game.beacon)
    accent = LEVELS[game.level - 1].accent
    ring = accent if ready else (126, 150, 163)
    gem = (230, 255, 239) if ready else (148, 178, 193)
    pg.draw.circle(surface, (20, 42, 56), (x, y), 62)
    pg.draw.circle(surface, ring, (x, y), 58, 6)
    pg.draw.circle(surface, ring, (x, y), 44, 3)
    pg.draw.polygon(surface, gem,
                    ((x, y - 38), (x + 26, y),
                     (x, y + 38), (x - 26, y)))
    label = "BEACON READY" if ready else "BEACON LOCKED"
    _put_text(surface, body, label, (229, 247, 235), (x - 86, y - 91))
    hint = "STEP INSIDE" if ready else "CLEAR OBJECTIVES"
    _put_text(surface, body, hint, (208, 233, 222), (x - 86, y + 69))


def _draw_crystals(surface: Any, game: Encounter, pg: Any) -> None:
    for x, y in game.crystals:
        pg.draw.circle(surface, (43, 121, 130), (int(x), int(y)), 27)
        points = ((x, y - 23), (x + 17, y),
                  (x, y + 23), (x - 17, y))
        pg.draw.polygon(surface, (108, 236, 225), points)
        pg.draw.line(surface, (225, 255, 247),
                     (x, y - 15), (x + 7, y), 3)


def _draw_enemies(surface: Any, game: Encounter, pg: Any) -> None:
    for enemy in game.enemies:
        if not enemy.alive:
            continue
        x, y = int(enemy.x), int(enemy.y)
        pg.draw.circle(surface, (36, 35, 58), (x, y), 27)
        pg.draw.circle(surface, (169, 93, 152), (x, y), 22)
        pg.draw.circle(surface, (242, 173, 183), (x - 8, y - 5), 4)
        pg.draw.circle(surface, (242, 173, 183), (x + 8, y - 5), 4)


def _draw_players(
    surface: Any, game: Encounter, pg: Any, body: Any
) -> None:
    for index, player in enumerate(game.players):
        if player.active:
            role_index = ROLES.index(player.role)
            _draw_player(surface, player, role_index, COLORS[role_index], pg)
            center = (int(player.x), int(player.y) - 6)
            label = body.render(str(index + 1), True, (8, 31, 40))
            surface.blit(label, label.get_rect(center=center))


def _draw_player(
    surface: Any, player: Player, index: int,
    color: tuple[int, int, int], pg: Any
) -> None:
    x, y = int(player.x), int(player.y)
    if not player.alive:
        color = (90, 107, 111)
    if player.attack_flash:
        pg.draw.circle(surface, color, (x, y), PULSE_RADII[index], 5)
    pg.draw.ellipse(surface, (10, 33, 42), (x - 26, y + 18, 52, 14))
    points = ((x - 21, y + 14), (x - 34, y + 27),
              (x - 26, y - 14), (x, y - 31),
              (x + 25, y - 9), (x + 22, y + 21))
    pg.draw.polygon(surface, color, points)
    pg.draw.circle(surface, color, (x, y - 6), 22)
    pg.draw.circle(surface, (11, 48, 54), (x + 9, y - 12), 4)


def _draw_hud(surface: Any, game: Encounter, body: Any) -> None:
    zone = LEVELS[game.level - 1].name
    heading = f"KAIJU GUARDIANS  /  LEVEL {game.level}: {zone}"
    _put_text(surface, body, heading,
              (203, 248, 224), (24, 18))
    cleared = sum(not enemy.alive for enemy in game.enemies)
    progress = f"CRYSTALS {3 - len(game.crystals)}/3    SHADOWS {cleared}/3"
    _put_text(surface, body, progress, (226, 243, 236), (24, 48))
    status = "   ".join(
        f"{index + 1}:{player.role} "
        f"{'*' * player.health if player.active else 'OUT'}"
        for index, player in enumerate(game.players)
    )
    _put_text(surface, body, status, (218, 235, 224), (390, 48))
    controls = (
        "1/2/3 join/leave   P1 WASD/ARROWS(solo)+SPACE   "
        "P2 ARROWS+RCTRL   P3 IJKL+ENTER"
    )
    _put_text(surface, body, controls, (207, 231, 221), (35, 510))


def _put_text(
    surface: Any, font: Any, text: str,
    color: tuple[int, int, int], position: tuple[int, int]
) -> None:
    surface.blit(font.render(text, True, color), position)


def _draw_end_screen(
    surface: Any, game: Encounter, pg: Any,
    title: Any, body: Any
) -> None:
    overlay = pg.Surface((WIDTH, HEIGHT), pg.SRCALPHA)
    overlay.fill((7, 23, 34, 205))
    surface.blit(overlay, (0, 0))
    if game.status == "won" and game.level == 1:
        message = "TEMPLE SAVED!"
        subtitle = "Beacon restored. Crystal Caverns await."
        action = "N or ENTER: next level   R: replay   M: menu"
    elif game.status == "won":
        message = "CAVERNS SAVED!"
        subtitle = "Both beacons restored. Earth is safe."
        action = "R replay   M menu   ESC quit"
    else:
        message = "GUARDIANS DOWN"
        subtitle = "The shadows overwhelmed you."
        action = "R replay   M menu   ESC quit"
    lines = ((title, message, 220), (body, subtitle, 275),
             (body, action, 315))
    for font, line, y in lines:
        image = font.render(line, True, (162, 244, 205))
        surface.blit(image, image.get_rect(center=(WIDTH // 2, y)))

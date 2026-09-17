"""Playable chamber puzzles, safe timed traversal, and miniboss shield gates."""

from dataclasses import dataclass, field
from math import hypot

from kaiju_guardians.gameplay.campaign_content import NODES, ZONES
from kaiju_guardians.gameplay.world_sprites import ZONE_DECOR, draw_asset, puzzle_asset

# Retained names for callers that draw resonators or a central mechanism.
RESONATORS = NODES[:3]
GEAR = NODES[1]


@dataclass
class ZoneObjective:
    level: int = 1
    progress: int = 0
    complete: bool = False
    message: str = ""
    chamber: int = 0
    rotations: list[int] = field(default_factory=lambda: [0, 0, 0, 0])
    clock: float = 0
    transition: float = 0
    race_left: float = 10
    exposure: float = 0
    harmony_aligned: bool = False
    harmony_clock: float = 0

    @property
    def required(self):
        return True

    @property
    def design(self):
        return ZONES[self.level - 1].chambers[self.chamber]

    @property
    def hint(self):
        if self.complete:
            return (
                "Shield open: attack the miniboss!"
                if self.exposure > 0
                else "Pulse any puzzle node to reopen the miniboss shield."
            )
        return f"{self.chamber + 1}/3 {self.design.name}: {self.message or self.design.clue}"

    def safe(self, index):
        return (self.clock + index * 0.7) % 4 < 2.6

    def update(self, game, dt):
        self.clock += dt
        self.exposure = max(0, self.exposure - dt)
        self.transition = max(0, self.transition - dt)
        if self.harmony_clock > 0:
            self.harmony_clock = max(0, self.harmony_clock - dt)
            if self.harmony_clock == 0 and self.design.kind == "harmony":
                self.progress = 0
                self.message = "The rhythm faded. Channel pads 1, 2, 3, 4 again."
        if self.complete or self.transition > 0:
            return
        design = self.design
        if design.kind == "race" and self.progress:
            self.race_left -= dt
            if self.race_left <= 0:
                checkpoint = NODES[design.sequence[self.progress - 1]]
                for player in game.players:
                    if player.alive:
                        player.x, player.y = checkpoint
                        game.hurt_player(player, 0.5, floor=0.5)
                self.race_left = 10
                self.message = "Checkpoint restored. Reach the next numbered pad!"
        if design.kind in ("timed", "race"):
            index = design.sequence[self.progress]
            x, y = NODES[index]
            if any(p.alive and hypot(p.x - x, p.y - y) < 35 for p in game.players) and (
                design.kind == "race" or self.safe(index)
            ):
                self._correct(game)

    def pulse(self, x, y, radius, _crystals_left=0):
        if self.transition > 0:
            return None
        count = max(3, max(self.design.sequence) + 1)
        nearest = min(
            range(count), key=lambda i: hypot(x - NODES[i][0], y - NODES[i][1])
        )
        if hypot(x - NODES[nearest][0], y - NODES[nearest][1]) >= radius:
            return None
        if self.complete:
            self.exposure = 12
            return None
        kind = self.design.kind
        if kind in ("timed", "race"):
            return None
        if kind in ("mirrors", "harmony") and not self.harmony_aligned:
            self.rotations[nearest] = (self.rotations[nearest] + 1) % 4
            self.message = (
                f"Current: {self.rotations}. Target: {list(self.design.sequence)}"
            )
            if tuple(self.rotations[: len(self.design.sequence)]) == self.design.sequence:
                if kind == "harmony":
                    self.harmony_aligned = True
                    self.progress = 0
                    self.message = "Sigils aligned. Pulse pads 1, 2, 3, 4 on the beat."
                else:
                    return self._finish()
        elif kind == "harmony":
            if nearest == self.progress:
                self.progress += 1
                self.harmony_clock = 1.4
                self.message = f"Cosmic forces channeled: {self.progress}/4"
                if self.progress == 4:
                    return self._finish()
            else:
                self.progress = 0
                self.harmony_clock = 0
                self.message = "The forces fell out of rhythm. Begin again at pad 1."
        elif nearest == self.design.sequence[self.progress]:
            self.progress += 1
            self.message = f"{self.progress}/{len(self.design.sequence)} correct. {self.design.clue}"
            if self.progress == len(self.design.sequence):
                return self._finish()
        else:
            self.progress = 0
            self.message = "Try again. " + self.design.clue
        return None

    def _correct(self, game):
        self.progress += 1
        self.race_left = 10
        self.message = (
            f"Checkpoint {self.progress}/{len(self.design.sequence)}. "
            + self.design.clue
        )
        if self.progress == len(self.design.sequence):
            event = self._finish()
            game.combat.path_revealed = True
            if event:
                game.queue_story(event)

    def _finish(self):
        completed_chamber = self.chamber
        self.message = ""
        self.progress = 0
        self.rotations = [0, 0, 0, 0]
        self.harmony_aligned = False
        self.harmony_clock = 0
        self.transition = 1.2
        if self.chamber == 2:
            self.complete = True
            self.exposure = 12
        else:
            self.chamber += 1
        if self.level == 2 and completed_chamber == 1:
            return "echoing"
        if self.level == 4 and completed_chamber == 2:
            return "clockwork"
        return None

    def draw(self, surface, pg, body):
        count = max(3, max(self.design.sequence) + 1)
        for i, (x, y) in enumerate(NODES[:count]):
            safe = self.safe(i) if self.design.kind == "timed" else True
            color = (127, 219, 191) if safe else (190, 111, 114)
            draw_asset(surface, pg, puzzle_asset(self.level, self.design.kind),
                       (x, y), size=64, opacity=255 if safe else 100)
            pg.draw.circle(surface, color, (int(x), int(y)), 34, 3)
            label = str(i + 1)
            if self.design.kind in ("mirrors", "harmony") and not self.harmony_aligned:
                label += f":{self.rotations[i]}"
                angle = self.rotations[i]
                dx, dy = ((22, 0), (16, 16), (0, 22), (-16, 16))[angle]
                pg.draw.line(surface, color, (x - dx, y - dy), (x + dx, y + dy), 4)
            surface.blit(body.render(label, True, (244, 230, 177)), (x - 10, y - 12))
        if self.design.kind == "harmony" and self.harmony_aligned:
            for i, (x, y) in enumerate(NODES[:4]):
                charged = i < self.progress
                color = (249, 221, 137) if charged else (125, 154, 206)
                pg.draw.circle(surface, color, (int(x), int(y)), 24, 5)
        if self.design.kind == "race" and self.progress and not self.complete:
            surface.blit(
                body.render(
                    f"Checkpoint timer: {self.race_left:.1f}s", True, (249, 212, 152)
                ),
                (350, 465),
            )


def draw_zone_decor(surface, level, pg, accent):
    if hasattr(pg, "image") and hasattr(pg, "transform"):
        primary, secondary = ZONE_DECOR[level - 1]
        for x in (45, 920):
            draw_asset(surface, pg, primary, (x, 310), size=48)
        for i, x in enumerate(range(65, 935, 125)):
            draw_asset(surface, pg, secondary if i % 2 else primary,
                       (x, 458), size=42)
        return
    if level == 1:
        for x in (45, 925):
            pg.draw.line(surface, accent, (x, 110), (x, 480), 3)
            for y in range(140, 480, 50):
                pg.draw.ellipse(surface, (47, 119, 85), (x - 15, y, 30, 12))
    elif level == 2:
        for x in range(70, 940, 120):
            pg.draw.polygon(
                surface, (40, 96, 127), ((x, 480), (x + 20, 405), (x + 45, 480))
            )
            pg.draw.line(surface, accent, (x + 20, 420), (x + 25, 470), 2)
    elif level in (3, 5):
        for x in range(60, 920, 110):
            pg.draw.polygon(
                surface, (121, 56, 36), ((x, 480), (x + 25, 435), (x + 55, 480))
            )
            pg.draw.line(surface, accent, (x + 20, 475), (x + 25, 452), 3)
    elif level == 4:
        for x in range(50, 900, 100):
            pg.draw.rect(surface, (38, 65, 92), (x, 120, 45, 70 + x % 40), 3)
            pg.draw.line(surface, accent, (x, 125), (x + 40, 125), 3)
    elif level == 6:
        for x in (70, 895):
            pg.draw.circle(surface, accent, (x, 280), 48, 4)
            pg.draw.rect(surface, (109, 91, 65), (x - 20, 350, 40, 80), 4)
    else:
        for index in range(40):
            x = 45 + index * 113 % 870
            y = 110 + index * 79 % 380
            pg.draw.circle(surface, (87, 78, 139), (x, y), 2)

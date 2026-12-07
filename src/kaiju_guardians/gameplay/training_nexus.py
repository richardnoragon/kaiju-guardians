"""Playable pre-level practice inspired by the missions training storyboard.

Practice uses the same movement and pulse rules as the first playable, without
hostile damage or campaign rewards. Later storyboard powers remain unlocks for
future missions rather than promises of controls that do not exist yet.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from math import hypot
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from kaiju_guardians.gameplay.first_playable import Encounter


@dataclass(frozen=True)
class Lesson:
    title: str
    story: str
    instruction: str


LESSONS = (
    Lesson(
        "ECHOES BENEATH THE EARTH",
        "Kong found glowing glyphs. Follow their trail with your team.",
        "Walk onto all three glowing crystals to practice moving.",
    ),
    Lesson(
        "STORM OF SCALES",
        "Godzilla prepares the guardians to defend Earth.",
        "Clear targets with a pulse or starter ability (P1 Q / P2 DEL / P3 comma).",
    ),
    Lesson(
        "TITAN TRIALS",
        "Suko calls everyone together. Guardians are stronger as a team!",
        "Bring every active guardian into the beacon ring.",
    ),
)
CRYSTALS = ((280.0, 260.0), (490.0, 380.0), (680.0, 270.0))
TARGETS = ((320.0, 290.0), (520.0, 380.0), (690.0, 270.0))
BEACON = (815.0, 335.0)


@dataclass
class TrainingNexus:
    """Guide an existing party through safe, action-driven lessons."""

    game: Encounter
    lesson: int = 0
    ready: bool = False

    def __post_init__(self) -> None:
        self.game.training = True
        self.game.crystals = list(CRYSTALS)
        self.game.enemies = []

    @property
    def complete(self) -> bool:
        return self.lesson == len(LESSONS) - 1 and self.ready

    def update(
        self, dt: float, inputs: Mapping[int, tuple[float, float, bool]]
    ) -> None:
        if self.ready:
            return
        dt = min(max(dt, 0.0), 0.05)
        self.game.combat.update(self.game, dt)
        # Use real encounter controls, but never run enemy pursuit or damage.
        for index, player in enumerate(self.game.players):
            if player.alive:
                self.game.update_player(player, dt, inputs.get(index, (0, 0, False)))
                player.y = min(440, max(215, player.y))
        if self.lesson == 0:
            self.ready = not self.game.crystals
        elif self.lesson == 1:
            self.ready = all(not target.alive for target in self.game.enemies)
        else:
            active = [p for p in self.game.players if p.active]
            self.ready = bool(active) and all(
                hypot(p.x - BEACON[0], p.y - BEACON[1]) < 55 for p in active
            )

    def advance(self) -> bool:
        """Acknowledge success; return True only when all practice is done."""
        if not self.ready:
            return False
        if self.complete:
            return True
        self.lesson += 1
        self.ready = False
        if self.lesson == 1:
            # Local import avoids a cycle with the runtime session module.
            from kaiju_guardians.gameplay.first_playable import Enemy

            self.game.enemies = [Enemy(x, y) for x, y in TARGETS]
        return False


def draw_training(
    surface: Any,
    training: TrainingNexus,
    pg: Any,
    body: Any,
    *,
    can_skip: bool = False,
    notice: str = "",
) -> None:
    """Draw a compact guide around the shared encounter graphics."""
    lesson = LESSONS[training.lesson]
    pg.draw.rect(surface, (15, 35, 48), (0, 0, 960, 190))
    lines = (
        (f"TRAINING NEXUS  /  PRACTICE {training.lesson + 1}/{len(LESSONS)}", 16),
        (lesson.title, 46),
        (lesson.story, 78),
        (lesson.instruction, 108),
        ("Safe practice: no damage, no timer.  1/2/3: join or leave", 140),
    )
    for text, y in lines:
        surface.blit(body.render(text, True, (203, 248, 224)), (24, y))
    pg.draw.rect(surface, (15, 35, 48), (0, 465, 960, 75))
    controls = "P1 WASD/Arrows + SPACE   P2 Arrows + RCTRL   P3 IJKL + ENTER"
    surface.blit(body.render(controls, True, (203, 248, 224)), (24, 474))
    action = "R: restart   M: lobby   TAB: solo switch   B: journal"
    if can_skip:
        action += "   F6: leave practice"
    if training.ready:
        action = "F: continue to mission" if training.complete else "F: next exercise"
        action = "Great work!  " + action + "   R: practice again"
    surface.blit(body.render(action, True, (247, 220, 150)), (24, 506))
    if notice:
        surface.blit(
            body.render(
                "Training save failed. F: retry"
                if notice.startswith("Could not save training:") else notice,
                True, (255, 190, 150),
            ),
            (24, 170),
        )

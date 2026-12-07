"""Character lobby and instructions for the local first playable."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from kaiju_guardians.gameplay.guardian_sprites import draw_guardian

from kaiju_guardians.gameplay.first_playable_content import (
    COLORS,
    ROLES,
    WIDTH,
)

ROLE_INFO = (
    ("GODZILLA", "The Abyssal Warden", "Atomic Breath / radiation"),
    ("KONG", "The Primal Sentinel", "Thunder Slam / earth"),
    ("SUKO", "Young Titan tunnel runner", "Heat Dash / crystal traps"),
)
CONTROLS = (
    "P1  WASD/ARROWS + SPACE",
    "P2  ARROWS + RIGHT CTRL",
    "P3  IJKL + ENTER",
)
CARD_RECTS = ((38, 216, 280, 185), (340, 216, 280, 185), (642, 216, 280, 185))
SLOT_RECTS = ((40, 154, 284, 48), (338, 154, 284, 48), (636, 154, 284, 48))
COUNT_RECTS = ((528, 102, 54, 38), (592, 102, 54, 38), (656, 102, 54, 38))
PRACTICE_RECT = (420, 458, 260, 58)
START_RECT = (708, 458, 214, 58)


@dataclass
class Lobby:
    """Keep unique character assignments for one to three local players."""

    player_count: int = 1
    selected_slot: int = 0
    roles: list[str] = field(default_factory=lambda: list(ROLES))

    def set_player_count(self, count: int) -> None:
        if not 1 <= count <= 3:
            raise ValueError("Player count must be from one to three")
        self.player_count = count
        self.selected_slot = min(self.selected_slot, count - 1)

    def select_slot(self, index: int) -> None:
        if not 0 <= index < self.player_count:
            raise ValueError("Select an active player slot")
        self.selected_slot = index

    def choose_role(self, role: str) -> None:
        if role not in ROLES:
            raise ValueError("Unknown character")
        other = self.roles.index(role)
        selected = self.selected_slot
        self.roles[selected], self.roles[other] = (
            self.roles[other],
            self.roles[selected],
        )

    def cycle_role(self, direction: int) -> None:
        current = ROLES.index(self.roles[self.selected_slot])
        self.choose_role(ROLES[(current + direction) % len(ROLES)])

    def click(self, x: int, y: int) -> bool:
        """Apply a logical-canvas click; return True for Start Game."""
        if _contains(START_RECT, x, y):
            return True
        for index, rect in enumerate(COUNT_RECTS):
            if _contains(rect, x, y):
                self.set_player_count(index + 1)
                return False
        for index, rect in enumerate(SLOT_RECTS):
            if _contains(rect, x, y) and index < self.player_count:
                self.select_slot(index)
                return False
        for index, rect in enumerate(CARD_RECTS):
            if _contains(rect, x, y):
                self.choose_role(ROLES[index])
                return False
        return False


def _contains(rect: tuple[int, int, int, int], x: int, y: int) -> bool:
    left, top, width, height = rect
    return left <= x < left + width and top <= y < top + height


def draw_splash(
    surface: Any,
    lobby: Lobby,
    pg: Any,
    title: Any,
    body: Any,
    *,
    training_completed: bool = False,
) -> None:
    """Draw gameplay instructions and character choices before play."""
    surface.fill((15, 35, 48))
    for x in range(0, WIDTH, 48):
        pg.draw.line(surface, (22, 53, 62), (x, 0), (x + 90, 540), 2)
    _text(surface, title, "KAIJU GUARDIANS", (188, 246, 212), (38, 26))
    _text(surface, body, "TRAINING NEXUS  /  LOCAL CO-OP", (128, 205, 194), (40, 70))
    _text(
        surface,
        body,
        "Practice moving, pulses, and teamwork before",
        (228, 242, 234),
        (40, 101),
    )
    _text(
        surface,
        body,
        "level 1. No damage or timer in training.",
        (228, 242, 234),
        (40, 126),
    )
    _text(surface, body, "PLAYERS", (220, 238, 228), (526, 75))
    _draw_counts(surface, lobby, pg, body)
    _draw_slots(surface, lobby, pg, body)
    _draw_cards(surface, lobby, pg, title, body)
    hint = (
        "Training complete. Start level 1 or replay practice."
        if training_completed
        else "Complete practice once to unlock level 1. No timer."
    )
    _text(surface, body, hint, (215, 231, 224), (40, 420))
    _text(
        surface,
        body,
        "1-3 / TAB slot / arrows choose / B lore",
        (128, 205, 194),
        (40, 444),
    )
    _text(surface, body, "ENTER: start / T: practice", (128, 205, 194), (40, 475))
    _text(surface, body, "C: campaign map", (128, 205, 194), (40, 501))
    pg.draw.rect(surface, (116, 184, 235), PRACTICE_RECT, border_radius=12)
    practice_label = "T: REPLAY PRACTICE" if training_completed else "T: PRACTICE"
    _text(surface, body, practice_label, (10, 44, 48), (440, 475))
    pg.draw.rect(surface, (101, 215, 167), START_RECT, border_radius=12)
    label = "START GAME  >" if training_completed else "PRACTICE  >"
    _text(surface, body, label, (10, 44, 48), (735, 475))


def _draw_counts(surface: Any, lobby: Lobby, pg: Any, body: Any) -> None:
    for index, rect in enumerate(COUNT_RECTS):
        selected = lobby.player_count == index + 1
        color = (101, 215, 167) if selected else (43, 85, 94)
        pg.draw.rect(surface, color, rect, border_radius=8)
        text_color = (10, 44, 48) if selected else (222, 242, 231)
        _text(surface, body, str(index + 1), text_color, (rect[0] + 20, rect[1] + 8))


def _draw_slots(surface: Any, lobby: Lobby, pg: Any, body: Any) -> None:
    for index, rect in enumerate(SLOT_RECTS):
        active = index < lobby.player_count
        selected = active and index == lobby.selected_slot
        color = (64, 130, 126) if selected else (34, 70, 80)
        pg.draw.rect(surface, color, rect, border_radius=8)
        if selected:
            pg.draw.rect(surface, (176, 240, 196), rect, 2, border_radius=8)
        label = f"P{index + 1}: {lobby.roles[index]}"
        if not active:
            label = f"P{index + 1}: not joined"
        _text(surface, body, label, (226, 244, 233), (rect[0] + 13, rect[1] + 12))


def _draw_cards(
    surface: Any,
    lobby: Lobby,
    pg: Any,
    title: Any,
    body: Any,
    *,
    training_completed: bool = False,
) -> None:
    small = pg.font.Font(None, 22)
    for index, rect in enumerate(CARD_RECTS):
        role = ROLES[index]
        chosen = lobby.roles[lobby.selected_slot] == role
        pg.draw.rect(surface, (30, 67, 76), rect, border_radius=13)
        pg.draw.rect(surface, COLORS[index], rect, 3 if chosen else 1, border_radius=13)
        x, y = rect[:2]
        if not draw_guardian(surface, pg, role, (x + 44, y + 43), size=70):
            pg.draw.circle(surface, COLORS[index], (x + 44, y + 47), 25)
            _text(surface, title, str(index + 1), (12, 44, 52), (x + 34, y + 29))
        name, style, ability = ROLE_INFO[index]
        _text(surface, body, name, COLORS[index], (x + 82, y + 23))
        _text(surface, body, style, (225, 241, 232), (x + 20, y + 84))
        _text(surface, body, ability, (225, 241, 232), (x + 20, y + 112))
        _text(
            surface,
            small,
            CONTROLS[lobby.selected_slot],
            (140, 202, 194),
            (x + 20, y + 148),
        )


def _text(
    surface: Any,
    font: Any,
    text: str,
    color: tuple[int, int, int],
    position: tuple[int, int],
) -> None:
    surface.blit(font.render(text, True, color), position)

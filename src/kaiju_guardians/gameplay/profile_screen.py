"""Username, Continue, and developer-level selection GUI."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from kaiju_guardians.gameplay.first_playable_content import LEVELS, WIDTH
from kaiju_guardians.gameplay.profile_store import DEV_USERNAME

NAME_RECT = (40, 138, 550, 58)
NEW_RECT = (40, 226, 260, 58)
CONTINUE_RECT = (320, 226, 260, 58)
DEV_RECT = (640, 382, 280, 60)
DEV_LEVEL_RECTS = (
    (410, 382, 96, 60),
    (520, 382, 96, 60),
    (80, 445, 70, 40),
    (160, 445, 70, 40),
    (240, 445, 70, 40),
    (320, 445, 70, 40),
    (400, 445, 70, 40),
)


@dataclass
class ProfileScreen:
    """Track text input and an optional local developer level picker."""

    username: str = ""
    error: str = ""
    developer_enabled: bool = False
    developer_level: int = 1

    def add_text(self, text: str) -> None:
        allowed = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
        allowed += "0123456789_-"
        self.username += "".join(char for char in text if char in allowed)
        self.username = self.username[:24]
        self.error = ""

    def backspace(self) -> None:
        self.username = self.username[:-1]
        self.error = ""

    def click(self, x: int, y: int) -> str | None:
        if _contains(NEW_RECT, x, y):
            return "new"
        if _contains(CONTINUE_RECT, x, y):
            return "continue"
        if self.developer_enabled:
            for index, rect in enumerate(DEV_LEVEL_RECTS):
                if _contains(rect, x, y):
                    self.developer_level = index + 1
                    return None
            if _contains(DEV_RECT, x, y):
                return "developer"
        return None


def _contains(rect: tuple[int, int, int, int], x: int, y: int) -> bool:
    left, top, width, height = rect
    return left <= x < left + width and top <= y < top + height


def draw_profile(
    surface: Any, model: ProfileScreen, pg: Any, title: Any, body: Any
) -> None:
    """Show a required username and accessible profile actions."""
    surface.fill((15, 35, 48))
    for x in range(0, WIDTH, 48):
        pg.draw.line(surface, (22, 53, 62), (x, 0), (x + 90, 540), 2)
    _text(surface, title, "KAIJU GUARDIANS", (188, 246, 212), (40, 33))
    _text(
        surface,
        body,
        "CREATE A USERNAME TO SAVE AND CONTINUE",
        (226, 242, 233),
        (40, 82),
    )
    _text(
        surface,
        body,
        "3-24 characters: letters, numbers, _ or -.",
        (145, 207, 196),
        (40, 109),
    )
    pg.draw.rect(surface, (30, 69, 79), NAME_RECT, border_radius=10)
    pg.draw.rect(surface, (120, 223, 174), NAME_RECT, 3, border_radius=10)
    display = model.username or "Type your username"
    color = (240, 252, 240) if model.username else (137, 182, 179)
    _text(surface, body, display, color, (58, 154))
    _button(surface, pg, body, NEW_RECT, "CREATE / NEW GAME")
    _button(surface, pg, body, CONTINUE_RECT, "CONTINUE SAVE")
    _text(
        surface,
        body,
        "ENTER starts a new game. F5 continues a save.",
        (145, 207, 196),
        (40, 305),
    )
    if model.error:
        _text(surface, body, model.error, (252, 178, 168), (40, 337))
    if model.developer_enabled:
        _draw_developer(surface, model, pg, body)
    else:
        _text(
            surface,
            body,
            "Your progress is saved after each level",
            (226, 242, 233),
            (40, 401),
        )
        _text(
            surface,
            body,
            "when you choose SAVE on the victory screen.",
            (226, 242, 233),
            (40, 429),
        )
    _text(
        surface,
        body,
        "ESC quits / LEFT-RIGHT chooses developer level",
        (145, 207, 196),
        (40, 519),
    )


def _draw_developer(surface: Any, model: ProfileScreen, pg: Any, body: Any) -> None:
    _text(surface, body, f"DEV ACCOUNT: {DEV_USERNAME}", (230, 241, 230), (40, 378))
    _text(surface, body, "Choose level:", (145, 207, 196), (250, 398))
    for index, rect in enumerate(DEV_LEVEL_RECTS):
        selected = model.developer_level == index + 1
        color = (112, 199, 239) if selected else (42, 84, 102)
        pg.draw.rect(surface, color, rect, border_radius=10)
        text_color = (10, 44, 48) if selected else (224, 241, 234)
        _text(surface, body, str(index + 1), text_color, (rect[0] + 25, rect[1] + 10))
    _button(surface, pg, body, DEV_RECT, "START DEV LEVEL")
    name = LEVELS[model.developer_level - 1].name
    _text(
        surface,
        body,
        f"F10 enters level {model.developer_level}: {name}",
        (145, 207, 196),
        (40, 490),
    )


def _button(
    surface: Any, pg: Any, body: Any, rect: tuple[int, int, int, int], label: str
) -> None:
    pg.draw.rect(surface, (100, 214, 167), rect, border_radius=10)
    _text(surface, body, label, (11, 44, 49), (rect[0] + 16, rect[1] + 17))


def _text(
    surface: Any,
    font: Any,
    text: str,
    color: tuple[int, int, int],
    position: tuple[int, int],
) -> None:
    surface.blit(font.render(text, True, color), position)

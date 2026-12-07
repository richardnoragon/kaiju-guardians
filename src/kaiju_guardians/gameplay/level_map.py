"""Campaign map and Kaiju Camp navigation for the seven-zone route."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise
from typing import Any

from kaiju_guardians.gameplay.campaign_content import ZONES
from kaiju_guardians.gameplay.first_playable_content import COLORS, ROLES
from kaiju_guardians.gameplay.player_markers import draw_player_marker
from kaiju_guardians.gameplay.guardian_sprites import draw_guardian
from kaiju_guardians.gameplay.world_sprites import ZONE_DECOR, draw_asset

MAP_NODES = (
    (440, 375),  # Temple
    (315, 280),  # Caverns
    (420, 195),  # Tunnel
    (605, 270),  # City
    (800, 375),  # Ridge
    (840, 210),  # Arena
    (660, 160),  # Rift
)
CAMP_RECT = (48, 412, 190, 70)
NEXUS_RECT = (48, 322, 190, 70)
NODE_RADIUS = 34

MISSIONS = (
    "Echoes Beneath the Earth",
    "Frozen Fury",
    "Suko's Leap",
    "Storm of Scales",
    "Frozen Fury: Part 2",
    "Titan Trials",
    "Guardians United",
)
REGIONS = (
    ("HOLLOW EARTH", (40, 62, 69), (260, 175, 260, 280)),
    ("SURFACE WORLD", (42, 67, 86), (540, 180, 390, 290)),
    ("SKY RIFT", (47, 38, 79), (565, 110, 190, 115)),
)


@dataclass
class CampaignMap:
    """Selection, accessible-zone rules, and the lightweight map-side hub."""

    selected: int = 0
    camp: bool = False
    camp_tab: int = 0
    pebble_score: int = 0
    pebble_target: int = 1
    message: str = ""

    def clamp(self, unlocked: int) -> None:
        self.selected = min(max(0, self.selected), max(0, unlocked - 1))

    def select(self, direction: int, unlocked: int) -> None:
        self.selected = (self.selected + direction) % max(1, unlocked)

    def click(self, point: tuple[int, int], unlocked: int) -> str | int | None:
        x, y = point
        if _contains(CAMP_RECT, x, y):
            self.camp = True
            return "camp"
        if _contains(NEXUS_RECT, x, y):
            return "training"
        for index, (nx, ny) in enumerate(MAP_NODES):
            if (x - nx) ** 2 + (y - ny) ** 2 <= NODE_RADIUS**2:
                if index < unlocked:
                    self.selected = index
                    return index + 1
                self.message = "Complete the glowing mission before entering this region."
                return None
        return None

    def play_pebble_dash(self, rewards: set[str]) -> None:
        if self.pebble_score < 3:
            self.pebble_score += 1
            self.pebble_target = self.pebble_score % 3 + 1
            self.message = f"Suko caught pebble {self.pebble_score}/3!"
        if self.pebble_score == 3:
            rewards.add("Camp: Pebble Dash")
            self.message = "Pebble Dash complete! Suko earned a camp badge."

    def draw(
        self,
        surface: Any,
        pg: Any,
        title: Any,
        body: Any,
        *,
        unlocked: int,
        cleared: set[int],
        rewards: set[str],
        roles: list[str],
        active: list[bool],
        current_level: int = 1,
    ) -> None:
        if self.camp:
            self._draw_camp(surface, pg, title, body, rewards, roles, active)
            return
        self._draw_map(surface, pg, title, body, unlocked, cleared, rewards, roles, active, current_level)

    def _draw_map(
        self, surface, pg, title, body, unlocked, cleared, rewards, roles, active, current_level
    ):
        surface.fill((13, 30, 45))
        for label, color, rect in REGIONS:
            pg.draw.ellipse(surface, color, rect)

        for index, (start, end) in enumerate(pairwise(MAP_NODES)):
            color = (112, 216, 180) if index + 1 < unlocked else (67, 91, 112)
            pg.draw.line(surface, color, start, end, 4)
        self._draw_map_header(surface, title, body, unlocked, cleared, rewards, roles, active)
        for index, (x, y) in enumerate(MAP_NODES):
            available = index < unlocked
            done = index + 1 in cleared
            selected = index == self.selected
            color = (98, 224, 171) if available else (82, 93, 110)
            if done:
                color = (237, 209, 111)
            pg.draw.circle(surface, (27, 51, 66), (x, y), NODE_RADIUS + 6)
            pg.draw.circle(surface, color, (x, y), NODE_RADIUS, 0 if available else 3)
            draw_asset(surface, pg, ZONE_DECOR[index][0], (x, y), size=50,
                       opacity=255 if available else 100)
            if selected:
                pg.draw.circle(surface, (235, 247, 229), (x, y), NODE_RADIUS + 10, 3)
            marker = "!" if index + 1 == 7 else str(index + 1)
            surface.blit(body.render(marker, True, (14, 39, 48)), (x - 7, y - 11))
            zone = ZONES[index]
            surface.blit(body.render(zone.name, True, (225, 242, 233)), (x - 55, y + 43))
            state = "Cleared" if done else "Available" if available else "Locked"
            surface.blit(body.render(state, True, color), (x - 35, y + 65))
        current_level = min(len(ZONES), max(1, current_level))
        x, y = MAP_NODES[current_level - 1]
        for slot, enabled in enumerate(active):
            if enabled:
                draw_player_marker(surface, pg, body, slot, (x + (slot - 1) * 42, y))
        surface.blit(body.render(f"Party location: {ZONES[current_level - 1].name}",
                                 True, (219, 237, 226)), (28, 142))
        self._draw_side_buttons(surface, pg, body)
        zone = ZONES[self.selected]
        detail = f"{zone.name}: {MISSIONS[self.selected]} / Boss: {zone.boss}"
        surface.blit(body.render(detail, True, (242, 226, 165)), (265, 492))
        footer = "LEFT/RIGHT: select   ENTER: launch   click a node   T: Training Nexus   C: Kaiju Camp   B: guide"
        surface.blit(body.render(footer, True, (174, 219, 211)), (28, 518))

    def _draw_map_header(self, surface, title, body, unlocked, cleared, rewards, roles, active):
        surface.blit(title.render("EARTH'S PROTECTORS MAP", True, (177, 242, 207)), (25, 20))
        progress = f"{len(cleared)}/7 missions complete  |  {unlocked}/7 unlocked"
        surface.blit(body.render(progress, True, (219, 237, 226)), (28, 66))
        tracker = " / ".join(
            f"P{index + 1}:{role}" for index, role in enumerate(roles) if active[index]
        )
        surface.blit(body.render(f"KAIJU TRACKER  {tracker or 'Choose a guardian'}", True, (139, 210, 202)), (28, 92))
        icons = [
            ("Available", (98, 224, 171)),
            ("Cleared", (237, 209, 111)),
            ("Locked", (130, 145, 165)),
            ("Selected: white ring", (235, 247, 229)),
        ]
        for index, (label, color) in enumerate(icons):
            surface.blit(body.render(label, True, color), (28, 183 + index * 25))
        for index, text in enumerate(("BUILD: 7 zones playable", "Local party: 1-3 players",
                                      "Next: playtest / release review")):
            surface.blit(body.render(text, True, (177, 206, 219)), (610, 20 + index * 24))
        if rewards:
            surface.blit(body.render(f"{len(rewards)} relics / titles tracked", True, (237, 209, 111)), (28, 117))

    def _draw_side_buttons(self, surface, pg, body):
        pg.draw.rect(surface, (77, 132, 178), NEXUS_RECT, border_radius=12)
        surface.blit(body.render("T: TRAINING", True, (12, 37, 50)), (61, 345))
        pg.draw.rect(surface, (109, 176, 129), CAMP_RECT, border_radius=12)
        surface.blit(body.render("C: KAIJU CAMP", True, (12, 37, 50)), (76, 435))

    def _draw_camp(self, surface, pg, title, body, rewards, roles, active):
        surface.fill((24, 50, 47))
        surface.blit(title.render("KAIJU CAMP", True, (191, 245, 194)), (32, 26))
        tabs = ("GUARDIANS", "ACHIEVEMENTS", "SUKO'S PEBBLE DASH")
        for index, label in enumerate(tabs):
            x = 34 + index * 300
            color = (133, 221, 173) if index == self.camp_tab else (72, 122, 117)
            pg.draw.rect(surface, color, (x, 91, 278, 46), border_radius=9)
            surface.blit(body.render(label, True, (12, 42, 46)), (x + 12, 104))
        if self.camp_tab == 0:
            surface.blit(body.render("Choose a guardian for the next mission from camp.", True, (229, 243, 230)), (36, 174))
            for index, role in enumerate(roles):
                x = 48 + index * 300
                color = COLORS[ROLES.index(role)]
                pg.draw.rect(surface, color, (x, 220, 255, 150), border_radius=12)
                state = "ACTIVE" if active[index] else "ON CALL"
                surface.blit(body.render(f"P{index + 1}: {role}", True, (12, 42, 46)), (x + 18, 245))
                surface.blit(body.render(state, True, (12, 42, 46)), (x + 18, 278))
                draw_guardian(surface, pg, role, (x + 210, 288), size=76)
                surface.blit(body.render("1 / 2 / 3: assign", True, (12, 42, 46)), (x + 18, 324))
        elif self.camp_tab == 1:
            earned = sorted(rewards) or ["Complete missions to earn relics and titles."]
            surface.blit(body.render("ACHIEVEMENTS & RELICS", True, (237, 219, 141)), (38, 172))
            for index, reward in enumerate(earned[:9]):
                surface.blit(body.render("+ " + reward, True, (228, 241, 230)), (55, 216 + index * 30))
        else:
            surface.blit(body.render("SUKO'S PEBBLE DASH", True, (135, 210, 246)), (38, 172))
            surface.blit(body.render("Press F to catch the next glowing pebble.", True, (228, 241, 230)), (38, 213))
            for index in range(3):
                color = (242, 214, 111) if index < self.pebble_score else (70, 119, 112)
                pg.draw.circle(surface, color, (320 + index * 150, 316), 36)
                draw_asset(surface, pg, "Star Fragment", (320 + index * 150, 316),
                           size=52, opacity=255 if index < self.pebble_score else 110)
            surface.blit(body.render(self.message or f"Target pebble: {self.pebble_target}", True, (237, 219, 141)), (38, 390))
        surface.blit(body.render("LEFT/RIGHT: tab   1-3: guardian   F: Pebble Dash   C/B: map", True, (174, 219, 211)), (35, 510))


def _contains(rect: tuple[int, int, int, int], x: int, y: int) -> bool:
    left, top, width, height = rect
    return left <= x < left + width and top <= y < top + height

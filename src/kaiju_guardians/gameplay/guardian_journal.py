"""Readable in-game source lore, progression, relationship, and combo journal."""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from kaiju_guardians.gameplay.cutscenes import wrapped_lines
from kaiju_guardians.gameplay.guardian_content import (
    ABILITIES,
    ARMOR,
    RESISTANCE,
    TITLES,
)


@dataclass
class GuardianJournal:
    tab: int = 0
    scroll: int = 0
    documents: list[dict] = field(
        default_factory=lambda: json.loads(
            Path(__file__).with_name("guardian_lore.json").read_text(encoding="utf-8")
        )
    )

    def change_tab(self, direction: int) -> None:
        self.tab = (self.tab + direction) % (len(self.documents) + 1)
        self.scroll = 0

    def lines(self, stage: int) -> list[str]:
        if self.tab:
            return self.documents[self.tab - 1]["lines"]
        lines = [
            "GUARDIAN FIELD GUIDE",
            "Seven zones: Temple, Caverns, Tunnel, City, Ridge, Arena, Sky Rift.",
            "SPACE / Right Ctrl / Enter: basic pulse. Pulse the numbered puzzle nodes.",
            "U: upgrade trees. TAB selects guardian; LEFT/RIGHT branch; ENTER buys.",
            "Each zone awards 2 points per guardian once. Spend or save them.",
            "Each completed zone permits the next tier, up to four tiers per branch.",
            "Base abilities still unlock through zones; branches add chosen enhancements.",
            "F: talk to nearby NPCs or use a shrine. Conversations pause combat.",
            "Shrines heal and revive once per zone. Pulsing a revealed gold relic collects it.",
            "Three chamber puzzles expose each miniboss. Pulse a node to reopen its shield.",
            "Green traversal pads are safe; timed tunnels reset you to the last checkpoint.",
            "Sovereign: solve gravity, time, light and void puzzles before attacking each core.",
            "Gravity: pulse directions, F locks a weight, then F at the core.",
            "Time: gates 2,4,1,3; F toggles solo view or changes the core time rate.",
            "Light: F unlocks mirrors; align 1,2,3,0; F at core blocks false rays.",
            "Void: F equips the lens; pulse solid platforms and defeat Echo enemies.",
            "Harmony: align sigils 1,3,2,0; pulse pads 1,2,3,4 on the beat.",
            "Celestial Forms: each living player uses their FIRST ability within five seconds.",
            "Then use the four ability keys in order, within five seconds per step.",
            "The optional finale uses F on four one-second beats; F6 skips with victory.",
            "S on the victory screen saves upgrades, relics and the next zone checkpoint.",
            "P1: Q / E / Z / X. P2: Delete / End / Page Down / Home.",
            "P3: comma / period / slash / Right Shift. Fourth key = ultimate.",
            "Keep the usual movement and pulse controls. Move to aim abilities.",
            "TAB: cycle solo guardian. Each keeps health, cooldowns and energy.",
            "The ultimate needs 100 energy. Energy returns over time and on hits.",
            "Synergies: use both listed abilities within 5 seconds (10 for Titan Resonance).",
            "Titan Trinity needs all three ultimates within 5 seconds.",
            "Phantom Dash is Heat Dash's zone-four evolution: use the first ability key.",
            "Trinity reveals a golden gate: approach it and press F for Echo of You.",
            "In the optional Titan Arena simulation, F9 returns to the campaign.",
            "Kong climbs the ridges; Suko's dash crosses them safely.",
        ]
        for role, abilities in ABILITIES.items():
            lines.append(f"{role.upper()} - {TITLES[role]}")
            lines.append(
                f"Armor at zone 2: {ARMOR[role]}; resistance at zone 3: {RESISTANCE[role]}."
            )
            for ability in abilities:
                state = "READY" if stage >= ability.unlock else f"ZONE {ability.unlock}"
                lines.append(f"{ability.name} [{state}] - {ability.description}")
        return lines

    def draw(
        self, surface: Any, pg: Any, title: Any, body: Any, stage: int, rewards=()
    ) -> None:
        surface.fill((12, 28, 39))
        heading = (
            "GUARDIAN JOURNAL"
            if self.tab == 0
            else self.documents[self.tab - 1]["title"]
        )
        surface.blit(body.render(heading.upper(), True, (158, 232, 192)), (26, 22))
        rendered = []
        lines = self.lines(stage)
        if self.tab == 0 and rewards:
            lines += ["YOUR RELICS, EQUIPMENT AND TITLES", *sorted(rewards)]
        for line in lines:
            rendered.extend(wrapped_lines(line, body, 900))
            rendered.append("")
        self.scroll = min(max(0, self.scroll), max(0, len(rendered) - 14))
        for index, line in enumerate(rendered[self.scroll : self.scroll + 14]):
            surface.blit(
                body.render(line, True, (230, 241, 235)), (26, 65 + index * 29)
            )
        footer = f"LEFT/RIGHT: section {self.tab + 1}/{len(self.documents) + 1}   UP/DOWN: scroll   B: return"
        surface.blit(body.render(footer, True, (161, 207, 222)), (26, 508))

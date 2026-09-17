"""Nearby NPC conversations pause combat and grant one-time zone assistance."""

import json
from dataclasses import dataclass, field
from math import hypot
from pathlib import Path

from kaiju_guardians.gameplay.cutscenes import wrapped_lines
from kaiju_guardians.gameplay.world_sprites import draw_asset

NPCS = json.loads(
    Path(__file__).with_name("zone_npcs.json").read_text(encoding="utf-8")
)
POSITIONS = ((155, 395), (275, 445))


@dataclass
class NpcVisit:
    npc: dict
    line: int = 0

    def draw(self, surface, pg, title, body):
        surface.fill((16, 30, 46))
        surface.blit(title.render(self.npc["name"], True, (157, 230, 203)), (35, 35))
        draw_asset(surface, pg, self.npc["name"], (870, 55), size=94)
        y = 115
        for detail in self.npc["details"]:
            for text in wrapped_lines(detail, body, 880):
                surface.blit(body.render(text, True, (172, 188, 205)), (35, y))
                y += 25
        y = max(310, y + 25)
        for text in wrapped_lines(self.npc["lines"][self.line], body, 870):
            surface.blit(body.render(text, True, (247, 222, 171)), (40, y))
            y += 30
        service = {
            "Tharn the Gemsmith": "U: spend upgrade points on equipment branches",
            "Dr. Vex": "U: Suko's heat gear and crystal upgrades",
            "Echo of You": "1: accept your reflection (heal) / 2: challenge it (energy)",
        }.get(self.npc["name"])
        if service:
            surface.blit(body.render(service, True, (238, 214, 166)), (35, 460))
        surface.blit(
            body.render(
                "F: next / return   B: close conversation", True, (165, 222, 210)
            ),
            (35, 505),
        )


@dataclass
class ZoneNpcs:
    zone: str
    helped: set[str] = field(default_factory=set)

    @property
    def characters(self):
        return [npc for npc in NPCS if npc["zone"].casefold() == self.zone.casefold()]

    def nearby(self, game):
        for npc, (x, y) in zip(self.characters, POSITIONS):
            if any(p.alive and hypot(p.x - x, p.y - y) < 75 for p in game.players):
                return npc
        return None

    def meet(self, game):
        npc = self.nearby(game)
        if npc is None:
            return None
        name = npc["name"]
        if name not in self.helped:
            self.helped.add(name)
            self.assist(game, name)
        return NpcVisit(npc)

    def assist(self, game, name):
        if name in ("Luma the Echokeeper", "Elder Pyra", "The Riftwalker"):
            game.combat.announce(game.objective.hint)
            game.combat.lore_revealed = True
        elif name in ("Korr the Climber", "Suko the Survivor"):
            game.combat.path_revealed = True
        elif name in ("Dr. Vex", "Tharn the Gemsmith"):
            for player in game.players:
                player.health = min(game.max_health(player), player.health + 1)
            game.combat.announce(
                "Supplies restored one health to each guardian. U: upgrade trees."
            )
        elif name in ("Nyra the Hacker", "Captain Rell"):
            for enemy in game.enemies:
                if enemy.element == "tech":
                    enemy.stunned = max(enemy.stunned, 8)
            game.combat.announce("Drone jammer active for 8 seconds.")
        elif name in ("Arkon the Trialmaster", "Lyra of the Echo Flame"):
            if name == "Lyra of the Echo Flame":
                game.combat.buffs["Lyra Companion"] = game.combat.clock + 30
            else:
                game.combat.trial_unlocked = True
                game.combat.trial_until = game.combat.clock + 60
            for fighter in game.combat.fighters.values():
                fighter.energy = 100
                fighter.boosted = 12
            game.combat.announce(
                "Trial blessing: energy restored and 12-second damage boost."
            )
        elif name == "Echo of You":
            game.combat.lore_revealed = True
            game.combat.announce(
                "Your choices reveal the true reflection. Follow the marked sigils."
            )

    def draw(self, surface, game, pg, body):
        for npc, (x, y) in zip(self.characters, POSITIONS):
            if not draw_asset(surface, pg, npc["name"], (x, y - 9),
                              size=62, clock=game.combat.clock):
                pg.draw.circle(surface, (123, 211, 185), (x, y), 17, 3)
                pg.draw.circle(surface, (223, 225, 183), (x, y - 6), 6)
            short = npc["name"].split(" the ")[0].split(" of ")[0]
            surface.blit(body.render(short, True, (188, 223, 202)), (x - 30, y + 22))
        npc = self.nearby(game)
        if npc:
            surface.blit(
                body.render(f"F: talk to {npc['name']}", True, (237, 221, 160)),
                (32, 155),
            )

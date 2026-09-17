"""Branch purchases and effects shared by campaign saves and the upgrade menu."""

import json
from dataclasses import dataclass, field
from pathlib import Path

TREES = json.loads(
    Path(__file__).with_name("upgrade_trees.json").read_text(encoding="utf-8")
)


@dataclass
class Upgrades:
    """Each guardian earns two points per cleared zone, once per campaign."""

    cleared: set[int] = field(default_factory=set)
    ranks: dict[str, list[int]] = field(
        default_factory=lambda: {role: [0, 0, 0] for role in TREES}
    )

    def points(self, role: str) -> int:
        return len(self.cleared) * 2 - sum(self.ranks[role])

    def has(self, role: str, name: str) -> bool:
        return any(
            node["name"] == name
            for branch, rank in zip(TREES[role], self.ranks[role])
            for node in branch["nodes"][:rank]
        )

    def buy(self, role: str, branch: int) -> bool:
        if role not in TREES or not 0 <= branch < 3:
            return False
        rank = self.ranks[role][branch]
        if rank >= 4 or self.points(role) < 1 or rank >= len(self.cleared):
            return False
        self.ranks[role][branch] += 1
        return True

    def to_dict(self) -> dict:
        return {
            "cleared": sorted(self.cleared),
            "ranks": {role: list(ranks) for role, ranks in self.ranks.items()},
        }

    @classmethod
    def from_dict(cls, data: dict, levels: int) -> "Upgrades":
        if not isinstance(data, dict):
            raise TypeError("Invalid upgrade progress")
        cleared = data.get("cleared", [])
        ranks = data.get("ranks", {role: [0, 0, 0] for role in TREES})
        if (
            not isinstance(cleared, list)
            or any(type(n) is not int or not 1 <= n <= levels for n in cleared)
            or len(set(cleared)) != len(cleared)
        ):
            raise ValueError("Invalid cleared zones")
        if not isinstance(ranks, dict) or set(ranks) != set(TREES):
            raise ValueError("Invalid upgrade roles")
        for values in ranks.values():
            if (
                not isinstance(values, list)
                or len(values) != 3
                or any(
                    type(n) is not int or not 0 <= n <= min(4, len(cleared))
                    for n in values
                )
                or sum(values) > len(cleared) * 2
            ):
                raise ValueError("Invalid branch ranks")
        return cls(set(cleared), {role: list(v) for role, v in ranks.items()})


@dataclass
class UpgradeMenu:
    role: int = 0
    branch: int = 0
    message: str = ""

    def draw(self, surface, pg, title, body, upgrades):
        from kaiju_guardians.gameplay.cutscenes import wrapped_lines

        surface.fill((12, 28, 39))
        role = tuple(TREES)[self.role]
        surface.blit(
            title.render(f"{role} / UPGRADE TREES", True, (166, 235, 206)), (28, 22)
        )
        subtitle = (
            f"{upgrades.points(role)} points available / "
            f"{len(upgrades.cleared)} zones completed"
        )
        surface.blit(body.render(subtitle, True, (226, 226, 210)), (28, 76))
        for i, branch in enumerate(TREES[role]):
            x = 24 + i * 310
            color = (146, 221, 185) if i == self.branch else (84, 121, 140)
            pg.draw.rect(surface, color, (x, 117, 298, 337), 3, 10)
            surface.blit(body.render(branch["name"], True, color), (x + 12, 130))
            for rank, node in enumerate(branch["nodes"]):
                owned = rank < upgrades.ranks[role][i]
                text = ("[+] " if owned else f"{rank + 1}. ") + node["name"]
                node_color = (169, 237, 177) if owned else (226, 226, 210)
                for line, value in enumerate(wrapped_lines(text, body, 270)):
                    surface.blit(
                        body.render(value, True, node_color),
                        (x + 12, 175 + rank * 63 + line * 23),
                    )
        rank = min(3, upgrades.ranks[role][self.branch])
        node = TREES[role][self.branch]["nodes"][rank]
        text = self.message or node["description"]
        for i, line in enumerate(wrapped_lines(text, body, 900)[:2]):
            surface.blit(body.render(line, True, (239, 217, 156)), (28, 465 + i * 22))
        surface.blit(
            body.render(
                "TAB: guardian  LEFT/RIGHT: branch  ENTER: buy  U: return",
                True,
                (168, 208, 224),
            ),
            (28, 515),
        )

"""Seven-zone route and deterministic arena adaptations of the design documents."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Chamber:
    name: str
    kind: str
    sequence: tuple[int, ...]
    clue: str


@dataclass(frozen=True)
class Zone:
    name: str
    element: str
    enemies: tuple[str, str, str]
    boss: str
    chambers: tuple[Chamber, ...]
    shrine: str
    relic: str


ZONES = (
    Zone(
        "Temple of Titans",
        "earth",
        ("Stone Scarab", "Titan Warden", "Echo Bat"),
        "Guardian of the Glyph",
        (
            Chamber(
                "Glyph Hall", "sequence", (0, 2, 1), "Match the wall glyphs: 1, 3, 2."
            ),
            Chamber(
                "Weight of Titans",
                "plates",
                (2, 0, 1),
                "Move statues onto plates: 3, 1, 2. Pulse each statue.",
            ),
            Chamber(
                "Echo Chamber", "memory", (0, 1, 2, 1), "Echo the drums: 1, 2, 3, 2."
            ),
        ),
        "Ritual Shrine",
        "Titan Relic",
    ),
    Zone(
        "Crystal Caverns",
        "pressure",
        ("Shardling", "Cave Wyrm", "Mirror Wraith"),
        "Crystal Sentinel",
        (
            Chamber(
                "Prism Vault",
                "mirrors",
                (1, 2, 3),
                "Rotate mirrors to orientations 1, 2, 3.",
            ),
            Chamber(
                "Echo Shards", "memory", (2, 0, 1, 2), "Echo the crystals: 3, 1, 2, 3."
            ),
            Chamber(
                "Crystal Matrix",
                "timed",
                (0, 1, 2),
                "Cross pads 1, 2, 3 while their rings are green.",
            ),
        ),
        "Echo Crystal Shrine",
        "Echo Shard",
    ),
    Zone(
        "Suko’s Tunnel Run",
        "heat",
        ("Magma Crawler", "Tunnel Drake", "Ash Wraith"),
        "Flamebound Titan",
        (
            Chamber(
                "Tunnel Dash",
                "race",
                (0, 1, 2),
                "Reach checkpoints 1, 2, 3; ten seconds per leg.",
            ),
            Chamber(
                "Steam Valve Grid",
                "mirrors",
                (2, 1, 3),
                "Redirect steam: valve gauges must read 2, 1, 3.",
            ),
            Chamber(
                "Lava Lift",
                "timed",
                (2, 1, 0),
                "Ride safe lift pads 3, 2, 1 while their rings are green.",
            ),
        ),
        "Cooling Crystal Shrine",
        "Tunnel Ember Shard",
    ),
    Zone(
        "Coastal City",
        "tech",
        ("Urban Drone", "Flood Fiend", "Signal Wraith"),
        "Titan Enforcer",
        (
            Chamber(
                "Power Grid Plaza",
                "mirrors",
                (3, 1, 2),
                "Route the circuit: orientations 3, 1, 2.",
            ),
            Chamber(
                "Flooded Metro",
                "race",
                (1, 0, 2),
                "Seal leaks and run to pumps 2, 1, 3; ten seconds per leg.",
            ),
            Chamber(
                "Skybridge Nexus", "sequence", (2, 0, 1), "Hack jammer towers: 3, 1, 2."
            ),
        ),
        "Emergency Terminal",
        "City Echo Relic",
    ),
    Zone(
        "Volcanic Ridge",
        "heat",
        ("Lava Sprite", "Ash Stalker", "Molten Titan"),
        "Ridge Tyrant",
        (
            Chamber(
                "Molten Path",
                "timed",
                (0, 2, 1),
                "Cross stable ledges 1, 3, 2 while their rings are green.",
            ),
            Chamber(
                "Ash Beacon Array",
                "sequence",
                (0, 1, 2),
                "Channel fire, wind, earth: pulse beacons 1, 2, 3.",
            ),
            Chamber(
                "Core Conduit",
                "mirrors",
                (2, 3, 1),
                "Stabilize lava conduits: orientations 2, 3, 1.",
            ),
        ),
        "Ember Heart Shrine",
        "Volcanic Sigil",
    ),
    Zone(
        "Titan Arena",
        "thunder",
        ("Arena Phantom", "Rune Sentinel", "Skyborn Wyrm"),
        "Titan Echo",
        (
            Chamber(
                "Trial of Balance",
                "timed",
                (0, 2, 1),
                "Balance the platforms: green pads 1, 3, 2.",
            ),
            Chamber(
                "Trial of Echoes",
                "memory",
                (1, 0, 2, 0),
                "Break the mirrored rhythm: 2, 1, 3, 1.",
            ),
            Chamber(
                "Trial of Titans",
                "sequence",
                (0, 1, 2, 3),
                "Activate all four elemental pillars: 1, 2, 3, 4.",
            ),
        ),
        "Titan Spark Altar",
        "Arena Sigil",
    ),
    Zone(
        "Sky Rift",
        "rift",
        ("Void Wisp", "Rift Sentinel", "Chrono Shade"),
        "Rift Sovereign",
        (
            Chamber(
                "Phase Shift Labyrinth",
                "timed",
                (2, 0, 1),
                "Memorize safe phases: green platforms 3, 1, 2.",
            ),
            Chamber(
                "Chrono Gate Sequence",
                "memory",
                (0, 2, 1, 0),
                "Sync past and future: gates 1, 3, 2, 1.",
            ),
            Chamber(
                "Celestial Harmony",
                "harmony",
                (1, 3, 2, 0),
                "Align four cosmic sigils, then channel pads 1, 2, 3, 4 in rhythm.",
            ),
        ),
        "Star Fragment Altar",
        "Rift Echo",
    ),
)
NODES = ((300.0, 210.0), (500.0, 365.0), (690.0, 210.0), (490.0, 160.0))
SHRINE = (85, 190)
SECRET = (850, 455)

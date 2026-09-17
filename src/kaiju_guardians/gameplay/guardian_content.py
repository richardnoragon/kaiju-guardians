"""Playable definitions adapted from the four guardian design documents."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Ability:
    name: str
    unlock: int
    cooldown: float
    description: str


ABILITIES = {
    "Godzilla": (
        Ability("Atomic Breath", 1, 2.5, "Aim by moving; fire a piercing atomic beam."),
        Ability(
            "Tectonic Roar", 2, 6, "Stun nearby enemies and disrupt Rift anomalies."
        ),
        Ability(
            "Radiation Pulse", 3, 8, "Passive damaging aura; activate to widen it."
        ),
        Ability(
            "Void Breaker", 4, 15, "Stomp, stun Rift foes, and reveal hidden paths."
        ),
    ),
    "Kong": (
        Ability(
            "Thunder Slam", 1, 3, "Slam nearby foes; lightning jumps between them."
        ),
        Ability(
            "Titan Grapple", 2, 5, "Throw the nearest foe or boulder into enemies."
        ),
        Ability("Trial Echo", 3, 8, "A nearby beacon strengthens your attacks."),
        Ability(
            "Echo Surge", 4, 15, "Release a shockwave strengthened by restored beacons."
        ),
    ),
    "Suko": (
        Ability("Heat Dash", 1, 3, "Dash in your facing direction through danger."),
        Ability("Crystal Trap", 2, 4, "Place a crystal mine that explodes on contact."),
        Ability("Tunnel Instinct", 3, 8, "Slow nearby enemies while you evade."),
        Ability(
            "Volcanic Bloom", 4, 15, "Erupt a crystal field; moving builds its power."
        ),
    ),
}
TITLES = {
    "Godzilla": "The Abyssal Warden",
    "Kong": "The Primal Sentinel",
    "Suko": "The Tunnel Runner",
}
ARMOR = {"Godzilla": "Abyssal Plating", "Kong": "Ridge Gauntlets", "Suko": "Ember Suit"}
RESISTANCE = {"Godzilla": "Oceanic Core", "Kong": "Stormhide", "Suko": "Crystal Core"}
KEY_LABELS = ("Q / E / Z / X", "DEL / END / PGDN / HOME", ", / . / / / RSHIFT")


@dataclass(frozen=True)
class Combo:
    name: str
    ingredients: tuple[str, ...]
    window: float
    duration: float
    description: str


COMBOS = (
    Combo(
        "Titan Resonance",
        ("Void Breaker", "Echo Surge"),
        10,
        30,
        "Rivals unite: stun all foes, reveal the beacon path, +15% Rift damage.",
    ),
    Combo(
        "Core Overload",
        ("Radiation Pulse", "Volcanic Bloom"),
        5,
        10,
        "The protector fuels the scout: chain blasts, disable tech, heat immunity, +25% aura.",
    ),
    Combo(
        "Trial Spark",
        ("Echo Surge", "Phantom Dash"),
        5,
        20,
        "Mentor and scout: charged dash traps and Kong's chain lightning.",
    ),
    Combo(
        "Stormfire Pulse",
        ("Thunder Slam", "Crystal Trap"),
        5,
        8,
        "Crystal mines burst into chain lightning.",
    ),
    Combo(
        "Core Tempest",
        ("Atomic Breath", "Trial Echo"),
        5,
        8,
        "The beacon emits damaging atomic waves.",
    ),
    Combo(
        "Molten Singularity",
        ("Void Breaker", "Volcanic Bloom"),
        5,
        8,
        "A gravity well pulls foes into a crystal eruption.",
    ),
    Combo(
        "Titan Trinity",
        ("Void Breaker", "Echo Surge", "Volcanic Bloom"),
        5,
        30,
        "Cosmic surge: stun, reveal lore, +25% resistance; open the Echo of You trial.",
    ),
)

# Scaled top-down hazards make resistance and traversal upgrades tangible.
HAZARDS = {
    1: (),
    2: ((550, 440, 35, "pressure"),),
    3: ((580, 285, 38, "heat"),),
    4: ((600, 420, 35, "pressure"), (370, 300, 32, "thunder")),
    5: ((380, 325, 35, "heat"), (580, 285, 38, "heat")),
    6: ((550, 440, 35, "thunder"),),
    7: ((580, 285, 35, "rift"),),
}
RIDGE = (425, 215, 42, 80)

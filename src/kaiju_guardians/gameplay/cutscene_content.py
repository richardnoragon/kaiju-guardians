"""Narration and cinematic cues from the two cutscene design documents.

Sources: assets/00 Cutscene Dialogues by Zone.md and
assets/00 Cutscene Enhancements by Zone.md. Voice direction is production
metadata; the playable uses generic synthesized speech and subtitles.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Cutscene:
    key: str
    title: str
    trigger: str
    lines: tuple[str, ...]
    voice_direction: str
    music_direction: str
    shots: tuple[str, ...]
    background: tuple[int, int, int]
    accent: tuple[int, int, int]
    notes: tuple[float, ...]


CUTSCENES = {
    "verdant": Cutscene(
        "verdant",
        "Verdant Abyss",
        "zone_entered",
        (
            "Long before the stars blinked into being, life took root in silence.",
            "Here, the earth remembers.",
            "Vines whisper secrets. Stones weep moss.",
            "But beneath the green lies something older… something waiting.",
        ),
        "Soft, ethereal, reverent, ancient, poetic.",
        "Forest ambience; slow cello and harp with reverb.",
        (
            "Overgrown ruins and growing vines",
            "Pan to moss-covered statues",
            "Close-up of a blooming flower",
        ),
        (12, 37, 31),
        (129, 222, 157),
        (130.81, 196.00, 261.63, 329.63),
    ),
    "ashen": Cutscene(
        "ashen",
        "Ashen Spire",
        "flamebound_titan_defeated",
        (
            "The mountain screamed, and the sky answered.",
            "Fire does not forgive—it consumes.",
            "Yet you endured the inferno.",
            "The Spire bows not to strength, but to resolve.",
        ),
        "Deep, commanding, intense, mythic.",
        "Percussive drums, crackling fire, low brass and volcanic rumble.",
        (
            "Aerial lava flows and crumbling cliffs",
            "Zoom into a molten crater",
            "Flames form a phoenix silhouette",
        ),
        (43, 19, 24),
        (255, 160, 87),
        (65.41, 98.00, 116.54, 130.81),
    ),
    "echoing": Cutscene(
        "echoing",
        "Echoing Deep",
        "resonance_puzzle_solved",
        (
            "In the deep, sound is memory.",
            "Every ripple, a forgotten song.",
            "You have heard the echoes of the ancients…",
            "And they have heard you.",
        ),
        "Haunting, melodic, dreamlike, mysterious.",
        "Echoing chimes, underwater ambience, distant whale song and soft piano.",
        (
            "Fade into bioluminescent ruins",
            "Slow ripples across the water",
            "Reflections of ancient singers",
        ),
        (10, 28, 53),
        (112, 220, 243),
        (261.63, 392.00, 523.25, 587.33),
    ),
    "clockwork": Cutscene(
        "clockwork",
        "Clockwork Bastion",
        "central_gear_activated",
        (
            "Time is a machine.",
            "It ticks, it turns, it traps.",
            "But you are no cog.",
            "You are the anomaly—the one who rewrites the rhythm.",
        ),
        "Precise, slightly robotic, analytical, then subtly admiring.",
        "Ticking clocks, metallic clinks and layered synths; orchestral swell.",
        (
            "Synchronized gears briefly slip",
            "Zoom out to the clock tower",
            "Guardians silhouetted against rotating cogs",
        ),
        (29, 29, 42),
        (237, 192, 115),
        (146.83, 220.00, 293.66, 440.00),
    ),
    "rift": Cutscene(
        "rift",
        "Sky Rift",
        "rift_entered",
        (
            "You stand at the edge of everything.",
            "Stars fracture. Time bends.",
            "The Rift does not welcome—it tests.",
            "Beyond this threshold lies the Sovereign…",
            "And the truth of your journey.",
        ),
        "Layered voices, cosmic, omniscient, awe-inspiring.",
        "Choir harmonics, ambient synths and celestial bells with dissonance.",
        (
            "Guardians float toward the rift",
            "Stars form constellations",
            "A full camera rotation into the rift",
        ),
        (20, 15, 43),
        (187, 158, 251),
        (174.61, 261.63, 349.23, 523.25),
    ),
    "sovereign": Cutscene(
        "sovereign",
        "The Rift Sovereign Falls",
        "sovereign_defeated",
        (
            "The Sovereign is undone.",
            "Not by power, but by unity.",
            "The Rift closes—not with silence, but with song.",
            "And the sky remembers your name.",
        ),
        "Gentle, victorious, reflective, with a hint of sadness.",
        "Orchestral swell and celestial choir; one piano note fades to silence.",
        (
            "The Sovereign implodes into light",
            "Guardians float above the rift",
            "Constellations realign",
        ),
        (21, 23, 51),
        (248, 225, 168),
        (261.63, 329.63, 392.00, 523.25),
    ),
}

CUTSCENES["sovereign_restored"] = Cutscene(
    "sovereign_restored",
    "The Sky Rift Restored",
    "celestial_convergence_mastered",
    (
        "Gravity finds its balance. Time finds its course.",
        "Through light and shadow, three guardians become one constellation.",
        "The Rift is healed. Its echoes carry a promise: the world will endure.",
    ),
    "Generic narrator, warm and quietly triumphant.",
    "Celestial bells and a resolved instrumental chord.",
    (
        "The Sovereign implodes into light",
        "Guardians float above the rift",
        "Constellations realign",
    ),
    (21, 23, 51),
    (248, 225, 168),
    (261.63, 329.63, 392.00, 523.25),
)

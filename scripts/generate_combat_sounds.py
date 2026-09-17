"""Generate the original, deterministic synthetic combat sound library.

No downloads or API calls. Requires numpy; runtime only needs the packaged WAVs.
"""

from __future__ import annotations

import hashlib
import json
import wave
from pathlib import Path

import numpy as np

from kaiju_guardians.gameplay.guardian_content import ABILITIES, COMBOS
from kaiju_guardians.gameplay.rift_sovereign import ATTACKS, FORMS
from kaiju_guardians.gameplay.world_sprites import SHEETS

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "src/kaiju_guardians/gameplay/sounds"
RATE = 44100


def family(name):
    name = name.lower()
    groups = {
        "beam": ("atomic", "solar", "photon", "light", "radiation"),
        "crystal": ("crystal", "shard", "prism", "mirror", "glass"),
        "storm": ("thunder", "storm", "spark", "surge", "tempest"),
        "void": ("void", "rift", "chrono", "time", "gravity", "graviton"),
        "fire": (
            "heat",
            "fire",
            "flame",
            "magma",
            "lava",
            "molten",
            "ember",
            "ash",
            "volcan",
        ),
        "echo": ("echo", "resonance", "trinity", "trial"),
        "tech": ("drone", "signal", "enforcer", "mine", "barrage"),
        "roar": ("godzilla", "roar", "wyrm", "drake", "beast", "tyrant"),
        "quick": ("suko", "dash", "step", "split", "bat"),
    }
    return next(
        (key for key, words in groups.items() if any(w in name for w in words)),
        "impact",
    )


def synthesize(cue):
    kind, name = cue.split(":", 1)
    identity = cue.split("|")[0]
    seed = int.from_bytes(hashlib.sha256(identity.encode()).digest()[:4], "little")
    rng = np.random.default_rng(seed)
    style = family(name)
    duration = {"attack": 0.55, "hurt": 0.23, "eliminated": 0.95}[kind]
    if kind == "attack" and style in ("beam", "roar", "void", "echo"):
        duration = 0.8
    t = np.arange(round(RATE * duration)) / RATE
    u = t / duration
    base = {
        "beam": 170,
        "crystal": 730,
        "storm": 75,
        "void": 120,
        "fire": 95,
        "echo": 250,
        "tech": 390,
        "roar": 62,
        "quick": 330,
        "impact": 85,
    }[style] * (0.85 + (seed % 10001) / 33333)
    severity = 2 if cue.endswith("|critical") else 1 if cue.endswith("|wounded") else 0
    base *= (1.0, 0.82, 0.64)[severity]
    noise = rng.uniform(-1, 1, len(t))
    low = np.convolve(noise, np.ones(25) / 25, mode="same") * 3
    phase = 2 * np.pi * base * (t + 0.6 * duration * (1 - np.exp(-t / duration)))
    tone = np.sin(phase) + 0.3 * np.sin(phase * 2.03) + 0.13 * np.sin(phase * 3.1)
    if style == "crystal":
        signal = (
            sum(
                np.sin(2 * np.pi * base * r * t) * np.exp(-t * (4 + i * 2))
                for i, r in enumerate((1, 1.41, 2.13, 2.9))
            )
            / 2
        )
    elif style == "beam":
        signal = (
            0.45 * tone + 0.35 * noise + 0.35 * np.sin(phase * 4 + 3 * np.sin(t * 32))
        )
    elif style == "storm":
        signal = low * 1.1 + 0.4 * tone + noise * np.maximum(0, np.sin(t * 67)) ** 8
    elif style == "void":
        signal = tone * (0.6 + 0.4 * np.sin(t * 24)) + 0.4 * low
    elif style == "fire":
        signal = (
            0.8 * noise * (0.5 + 0.5 * np.sin(t * 113) ** 2) + 0.7 * low + 0.2 * tone
        )
    elif style == "echo":
        signal = (np.sin(phase) + 0.4 * np.sin(phase * 1.5)) * (
            0.4 + 0.6 * np.cos(t * 19) ** 2
        )
    elif style == "tech":
        signal = (
            0.4 * np.tanh(4 * np.sin(phase)) + 0.3 * noise + 0.3 * np.sin(phase * 2.7)
        )
    elif style == "roar":
        signal = np.tanh(2 * tone + low) * (0.65 + 0.35 * np.sin(t * 43)) + 0.3 * low
    elif style == "quick":
        signal = noise * 0.6 + np.sin(phase * (1 + u)) * 0.4
    else:
        signal = 0.6 * tone + 1.1 * low + 0.25 * noise * np.exp(-t * 35)
    if kind == "hurt":
        signal = signal * 0.65 + 0.5 * np.sin(
            2 * np.pi * base * (1.8 * t - 1.2 * t * t / duration)
        )
        if severity:
            signal = (
                signal * (0.7 + 0.3 * np.cos(t * (60 + severity * 25)))
                + low * severity * 0.22
            )
    elif kind == "eliminated":
        # A falling three-note cadence plus a crumble tail, unlike a short hit.
        note = np.choose(np.minimum(2, (u * 3).astype(int)), [1.5, 1.0, 0.67])
        death_phase = np.cumsum(2 * np.pi * base * note / RATE)
        signal = 0.35 * signal + 0.75 * np.sin(death_phase) + low * 0.3 * u
    envelope = np.minimum(1, t / 0.009) * np.minimum(1, (duration - t) / 0.055)
    envelope *= np.exp(-u * (2.8 if kind == "hurt" else 1.8))
    signal *= envelope
    signal -= signal.mean()
    signal *= 0.65 / max(1e-6, np.abs(signal).max())
    # Final fade prevents a DC-correction click at either endpoint.
    signal *= np.minimum(1, t / 0.003) * np.minimum(1, (duration - t) / 0.006)
    return np.round(signal * 32767).astype("<i2")


def main():
    attacks = [role + " Pulse" for role in ABILITIES]
    attacks += [a.name for abilities in ABILITIES.values() for a in abilities]
    attacks += [c.name for c in COMBOS]
    attacks += [name for phase in ATTACKS for name in phase] + list(FORMS)
    enemies = [
        name
        for sheet in SHEETS.values()
        if sheet["kind"] == "enemy"
        for name in sheet["items"]
    ] + ["Echo of You"]
    attacks += enemies
    entities = list(ABILITIES) + enemies
    cues = ["attack:" + name for name in attacks]
    cues += [kind + ":" + name for kind in ("hurt", "eliminated") for name in entities]
    cues += [
        "hurt:" + name + "|" + band
        for name in entities
        for band in ("wounded", "critical")
    ]
    DEST.mkdir(exist_ok=True)
    manifest = {}
    for cue in sorted(set(cues)):
        filename = hashlib.sha256(cue.encode()).hexdigest()[:16] + ".wav"
        with wave.open(str(DEST / filename), "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(RATE)
            out.writeframes(synthesize(cue).tobytes())
        manifest[cue] = filename
    (DEST / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Generated {len(manifest)} original WAV cues in {DEST}")


if __name__ == "__main__":
    main()

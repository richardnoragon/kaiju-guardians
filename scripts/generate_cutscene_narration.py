"""Regenerate bundled generic narration with a local eSpeak NG installation.

Uses the official synchronous C API (no network, credentials, or cloned voices):
https://github.com/espeak-ng/espeak-ng/blob/master/src/include/espeak-ng/speak_lib.h
Run from the repository root: PYTHONPATH=src python3 scripts/generate_cutscene_narration.py
The game only needs the generated WAV files, not eSpeak NG.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import wave
from pathlib import Path

from kaiju_guardians.gameplay.cutscene_content import CUTSCENES


def main() -> None:
    library = ctypes.util.find_library("espeak-ng")
    if library is None:
        raise RuntimeError("Install eSpeak NG to regenerate narration")
    engine = ctypes.CDLL(library)
    callback_type = ctypes.CFUNCTYPE(
        ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p
    )
    engine.espeak_Initialize.argtypes = [
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_int,
    ]
    engine.espeak_Initialize.restype = ctypes.c_int
    engine.espeak_SetSynthCallback.argtypes = [callback_type]
    engine.espeak_SetVoiceByName.argtypes = [ctypes.c_char_p]
    engine.espeak_SetParameter.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]
    engine.espeak_Synth.argtypes = [
        ctypes.c_void_p,
        ctypes.c_size_t,
        ctypes.c_uint,
        ctypes.c_int,
        ctypes.c_uint,
        ctypes.c_uint,
        ctypes.c_void_p,
        ctypes.c_void_p,
    ]
    rate = engine.espeak_Initialize(2, 0, None, 0x8000)
    if rate <= 0:
        raise RuntimeError("eSpeak NG voice data unavailable")
    chunks: list[bytes] = []

    @callback_type
    def receive(samples, count, _events):
        if samples and count:
            chunks.append(ctypes.string_at(samples, count * 2))
        return 0

    engine.espeak_SetSynthCallback(receive)
    if engine.espeak_SetVoiceByName(b"en-us") != 0:
        raise RuntimeError("Generic en-us narrator is unavailable")
    output = (
        Path(__file__).resolve().parents[1] / "src/kaiju_guardians/gameplay/narration"
    )
    output.mkdir(parents=True, exist_ok=True)
    settings = {
        "verdant": (140, 47),
        "ashen": (145, 33),
        "echoing": (135, 56),
        "clockwork": (150, 43),
        "rift": (135, 48),
        "sovereign": (135, 44),
        "sovereign_restored": (135, 44),
    }
    try:
        for key, scene in CUTSCENES.items():
            speed, pitch = settings[key]
            engine.espeak_SetParameter(1, speed, 0)
            engine.espeak_SetParameter(3, pitch, 0)
            for index, text in enumerate(scene.lines):
                chunks.clear()
                encoded = text.encode("utf-8") + b"\0"
                if (
                    engine.espeak_Synth(encoded, len(encoded), 0, 1, 0, 1, None, None)
                    != 0
                ):
                    raise RuntimeError(f"Synthesis failed: {key}/{index}")
                if not chunks:
                    raise RuntimeError(f"No audio produced: {key}/{index}")
                with wave.open(str(output / f"{key}_{index}.wav"), "wb") as stream:
                    stream.setnchannels(1)
                    stream.setsampwidth(2)
                    stream.setframerate(rate)
                    stream.writeframes(b"".join(chunks))
        print(
            f"Generated {sum(len(s.lines) for s in CUTSCENES.values())} narration clips"
        )
    finally:
        engine.espeak_Terminate()


if __name__ == "__main__":
    main()

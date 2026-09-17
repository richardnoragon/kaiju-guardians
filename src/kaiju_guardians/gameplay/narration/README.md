# Bundled cutscene narration

These 25 mono, 16-bit PCM WAV clips use the generic `en-us` voice from eSpeak NG
1.51, generated locally from `gameplay/cutscene_content.py`. They contain
synthesized speech, not human actor recordings or cloned celebrity voices.
Each filename pairs a scene key with its zero-based subtitle line index.

Regenerate from the repository root with:

```sh
PYTHONPATH=src python3 scripts/generate_cutscene_narration.py
```

Generation requires a local eSpeak NG shared library and its voice data.
Playback requires only the bundled files and Pygame. eSpeak NG is not bundled.
The generator uses the [official synchronous API](https://github.com/espeak-ng/espeak-ng/blob/master/src/include/espeak-ng/speak_lib.h).

Replace a clip with a new recording using the same filename to change the
performance without altering dialogue timing: each line starts with its subtitle
and stops when the player advances, skips, mutes, or quits.

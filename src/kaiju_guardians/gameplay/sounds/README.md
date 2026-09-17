# Combat sound bank

235 original stylized synthetic kaiju and elemental cues, generated locally by
[`scripts/generate_combat_sounds.py`](../../../../scripts/generate_combat_sounds.py).
No recordings, external services, or downloaded audio are used. The WAVs are
44.1 kHz, mono, 16-bit PCM with fades and bounded peaks. `manifest.json` maps
readable event names to the packaged WAV files.

Each guardian's basic pulse, all twelve guardian abilities, seven elemental
fusions, twelve Sovereign attacks, four Celestial actions, and every enemy's
attack have distinct cues. Every combatant has its own hurt and elimination
sound, including training targets and the Echo of You simulation opponent.

Hurt sounds use three health bands: normal above 50%, wounded at 50% or below,
and critical at 25% or below. Wounded and critical variants lower the pitch and
add roughness. Eliminations use a separate falling cadence. Boss phase breaks
produce hurt feedback; only final defeat produces the elimination cue.

Health bars show exact remaining fractions with green/amber/red thresholds.
Brief outlines and damage numbers mark hits, and the HUD displays numeric
guardian health. Damage does not change campaign level or difficulty.

Press **V** to toggle combat and cutscene sound together. Combat uses six
ordinary channels plus three enemy and three guardian elimination channels;
cutscenes use the remaining channels. Elimination tails can finish when a
cutscene starts. Pausing in menus stops combat audio. Simultaneous identical
area hits are coalesced, queues are bounded, and muted/no-device events are
discarded rather than replayed later. No mixer dependency enters combat rules.

Regenerate with:

```sh
.venv/bin/python scripts/generate_combat_sounds.py
```

Generation requires numpy; gameplay loads packaged WAVs with pygame.
`tests/unit/p0/gameplay/test_combat_audio.py` checks cue uniqueness, mixer loading,
cast rejection, damage/defeat events, health thresholds, boss phases and mute.

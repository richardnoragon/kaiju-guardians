# Solo First Playable

The first playable is a single local player defending a Temple Clearing. On
launch, the guardian can move, collect three crystals, defeat three shadows with
a short-range pulse, and activate a beacon. Five hits cause defeat. Victory and
defeat both offer a repeatable restart. The default layout is fixed (`SEED = 7`)
and requires no account or network session.

The graphics are drawn with Pygame primitives at a 960×540 logical size and
scale to the window. HUD text and the end screens state objectives and controls.
The color cues have shape cues: diamond crystals, round shadows, and a diamond
beacon. Keyboard alternatives are WASD and arrows. Frame pacing is capped at
60 FPS and movement uses elapsed time with a bounded step.

This slice meets the constitution's solo fallback requirement. Cooperative role
coverage remains a future milestone: extra players would need independent
guardians and objective sharing through the event system. The first playable is
an isolated encounter module because the current menu and mode runtime reach
state transitions without entering a complete playable zone. Future integration
should register the encounter through DI and emit objective, hit, win, and loss
events through the core dispatcher. There is one encounter instance per local
session; it runs on the main Pygame thread and contains no background tasks.

Acceptance: launch `python -m kaiju_guardians`, collect all crystals, pulse all
shadows, reach the beacon, and see victory; restart with R; take five hits and
see defeat; quit with Escape. Unit tests under `tests/unit/p0/gameplay/` cover
the deterministic rules. Manual frame capture on the target hardware is needed
before a performance or cooperative release claim.

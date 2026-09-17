# Local Cooperative First Playable

The first playable requires a local username before normal play. A profile
screen creates a named account or continues a saved checkpoint. Usernames are
3–24 safe characters with a letter first; the `developer` name is reserved.
Each account has one versioned JSON file under the user data directory, with
an environment override for test isolation. A victory screen offers a clickable
Save button and S shortcut after each level. The checkpoint records the next
level, character assignments, active slots, and final completion. Continue
restores that team at the level start with fresh health. In-progress movement,
damage, and objectives are deliberately outside these completed-level saves.

The first playable starts with one local player defending a Temple Clearing.
Before play, a splash screen explains the mission, win/loss conditions, controls,
and each character's speed and pulse style. Players choose one to three slots
and assign unique characters by mouse or keyboard; Enter or the Start button
begins the encounter. Restart preserves the selected party, and M returns to
character selection.
Godzilla, Kong, and Suko can join or leave during play; the last active guardian
cannot leave. Each has independent movement, pulse range, cooldown, and health.
The team shares three crystals, three shadows, and one beacon. Any living
guardian may complete the beacon objective. The exit beacon is labeled while
locked and ready, remains visible in both states, and lights up once the shared
objectives are complete. Level one completion opens the victory screen; N or
Enter advances to a playable Crystal Caverns level with its own layout,
objectives, and beacon. Level two completion ends this first playable. The
current team and character assignments carry into level two with fresh health.
Five hits knock out a guardian;
defeat occurs only when no active guardian remains alive. A knocked-out
guardian cannot rejoin until the encounter restarts. The HUD counts crystals
collected and shadows cleared. Victory and defeat
offer a repeatable restart of the current level. The layouts are fixed and
require no network session.

The local `developer` profile is enabled only when
`KAIJU_GUARDIANS_DEV_MODE=1`. Its GUI level picker can open either level without
playing preceding levels. It is a local testing shortcut, not a password based
administrator identity, and it does not write player checkpoints. This profile
store is isolated from the existing numbered-slot SaveManager because the first
playable requires username ownership. File operations occur on the main thread
only at profile choice or explicit Save; no networking or background tasks run.

The graphics are drawn with Pygame primitives at a 960×540 logical size and
scale to the window. HUD text and the end screens state objectives and controls.
The color cues have shape cues: diamond crystals, round shadows, and a diamond
beacon. Controls are WASD/Space (with arrow keys as a solo alternative),
arrows/Right Ctrl, and IJKL/Enter; number
keys 1–3 toggle membership. Frame pacing is capped at
60 FPS and movement uses elapsed time with a bounded step.

This slice covers the constitution's one-to-three-player local fallback. The first playable is
an isolated encounter module because the current menu and mode runtime reach
state transitions without entering a complete playable zone. Future integration
should register the encounter through DI and emit objective, hit, win, and loss
events through the core dispatcher. Online synchronization is outside this local
first playable. There is one encounter instance per local session; it runs on
the main Pygame thread and contains no background tasks.

Acceptance: create a username, launch the campaign, save after level one, exit,
reopen with the same username and Continue, and verify Crystal Caverns and the
saved team. Save after level two and verify the completion record. Enable local
dev mode and enter level two directly without playing level one. Join Kong and
Suko with 2 and 3,
choose a different character for player one on the splash screen, confirm the
chosen movement and pulse rules in play, return with M, and restart with R;
collect crystals and pulse shadows with separate players, step into the clearly
labeled ready beacon, press N to enter Crystal Caverns, complete its beacon,
and see the final victory; leave a player with the number key, restart with R,
let all active
guardians take five hits and see defeat, then quit with Escape. Solo play must
remain possible. Unit tests under `tests/unit/p0/gameplay/` cover
the deterministic rules. Manual frame capture on the target hardware is needed
before a performance or online cooperative release claim.

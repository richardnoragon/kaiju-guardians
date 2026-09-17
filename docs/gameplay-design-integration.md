# Seven-zone playable campaign

The default game launched by `python -m kaiju_guardians.main` now uses the
seven-zone route selected for these design documents. The older `--legacy`
framework remains separate.

## Route and playable challenges

| Zone | Three chamber objectives | Guardian |
| --- | --- | --- |
| Temple of Titans | Glyph Hall; Weight of Titans; Echo Chamber | Guardian of the Glyph |
| Crystal Caverns | Prism Vault; Echo Shards; Crystal Matrix | Crystal Sentinel |
| Suko’s Tunnel Run | Tunnel Dash; Steam Valve Grid; Lava Lift | Flamebound Titan |
| Coastal City | Power Grid Plaza; Flooded Metro; Skybridge Nexus | Titan Enforcer |
| Volcanic Ridge | Molten Path; Ash Beacon Array; Core Conduit | Ridge Tyrant |
| Titan Arena | Trial of Balance; Trial of Echoes; Trial of Titans | Titan Echo |
| Sky Rift | Phase Shift Labyrinth; Chrono Gate Sequence; Celestial Harmony | Rift Sovereign |

Pulse numbered nodes to match sequences or rotate mirrors/valves. Walk onto
green traversal pads in the indicated order. Tunnel and metro races allow ten
seconds per leg and return players to the previous checkpoint on failure.
All clues are visible, so a solo player can complete puzzles and co-op players
can share their steps. The three puzzles expose each miniboss; pulsing a node
reopens its twelve-second shield window. Collect crystals, defeat enemies,
complete the puzzles, and enter the exit beacon to advance.

Enemy archetypes include swarms, charging heavies, swooping flyers, exploding
shardlings, scanning drones, mirrored movement and phased enemies. Their
colors, danger rings and shields communicate states. Each zone also has a
one-use healing/revival shrine and a hidden collectible that grants a cosmetic
ring and a saved journal entry. Puzzles and route guides reveal the collectible.

## Controls and progression

- P1: WASD, Space pulse, Q/E/Z/X abilities. Arrows also move P1 in solo play.
- P2: arrows, Right Ctrl pulse, Delete/End/Page Down/Home abilities.
- P3: IJKL, Enter pulse, comma/period/slash/Right Shift abilities.
- TAB switches guardians in solo play, preserving each guardian’s health,
  energy and cooldowns. 1/2/3 join or leave co-op slots.
- F talks to nearby NPCs, uses shrines, or enters an available trial gate.
- U opens upgrade trees; TAB selects guardian, Left/Right selects branch,
  Enter purchases the next tier, and U returns. Combat pauses in the menu.
- B opens the journal. It contains the controls, original guardian lore,
  campaign guide and earned equipment/relics.
- S on the victory screen saves the next zone checkpoint, branch purchases,
  collected relics and finale rewards. N/Enter advances, R restarts the zone.

Each cleared zone awards **two points per guardian, once**. One point buys a
node; tiers require one, two, three or four completed zones respectively and
all preceding nodes in that branch. Points can be saved. All 36 authored nodes
are available, with combat, resistance, movement, detection or traversal effects.
The earlier baseline ability unlocks remain gradual; the ultimate nodes upgrade
the corresponding baseline ultimate. Godzilla’s regeneration works in the
water-themed caverns and city. Stormhide converts lightning into health and
energy. Cosmetic and equipment rewards persist when replaying the final zone.

Practice remains required once per profile and replayable. Suko remains a young
Titan ape. “Suko the Survivor” is a separate miner NPC; the Flamebound miniboss
also remains distinct from the playable character.

## NPC interactions

The twelve NPCs preserve all 24 authored dialogue samples and their biographies.
Conversations pause the encounter. Services are granted once per zone attempt:

- Luma, Elder Pyra and the Riftwalker provide puzzle guidance and reveal lore.
- Tharn and Dr. Vex restore supplies and offer direct access to the upgrade menu.
  Gear uses earned upgrade points rather than a second shard currency.
- Suko the Survivor and Korr reveal the route and hidden collectible.
- Nyra and Captain Rell disable technological enemies temporarily.
- Arkon restores energy and opens a timed optional trial; Lyra provides a
  thirty-second combat companion and a temporary blessing.
- Echo of You offers acceptance (healing) or challenge (energy). The decision is
  recorded and its reward cannot be repeatedly claimed.

## Rift Sovereign

After Celestial Harmony, the boss follows the selected four-phase design:

1. **Gravity Collapse:** pulse each stabilizer to aim its gravity flow in the
   shown direction, stand beside it and press F to place a weight, then press F
   at the central stabilizer. Unweighted fields physically push nearby players.
2. **Temporal Distortion:** activate gates in order 2, 4, 1, 3 before the time
   window closes. Co-op guardians receive separate past/future clues; a solo
   guardian presses F away from the core to toggle perspectives. Pressing F at
   the central time crystal cycles slow, normal and fast activation rates.
3. **Light Singularity:** press F beside locked mirrors, pulse each prism to
   orientations 1, 2, 3, 0, then press F at the core to place shadow blocks.
   The rendered rays turn with the optics and converge when correctly aligned.
4. **Void Unleashed:** press F to equip the Void Lens for eight seconds, then
   mark all three solid platforms with pulses. A hollow platform clears current
   marks. Surviving Echo enemies erase a mark every five seconds and must be
   defeated before the solution holds.

Celestial Harmony now uses all four cosmic-force sigils. Players rotate them to
1, 3, 2, 0, then pulse energy pads 1, 2, 3, 4 with no more than 1.4 seconds
between beats. The same sequence works with one guardian or a co-op party.

Each phase has its three named attacks, advance warnings, enemy summons and a
fourteen-second damage window. Failed windows can be reopened without resetting
core damage. A wrong cosmic-puzzle action resets the current pair or set of
marks, deals a small nonlethal hazard pulse, and preserves earlier boss phases.
Time reversal uses three seconds of recorded movement. Allies can
pulse to release frozen players; freezes also expire in solo play. Repeated
starter attacks influence the Sovereign’s counterattack selection.

The three-phase draft is incorporated as fusion opportunities: Stormfire Pulse,
Molten Singularity and Core Tempest clear or disable summoned enemies; Titan
Resonance and Trial Spark counter hazardous windows; Titan Trinity extends an
already exposed core window. Fusions cannot bypass the four cosmic puzzles.

After all four phases, each living player activates their first ability within
five seconds to enter Celestial Convergence (one player suffices in solo play).
Use the four ability slots in order for Mass Slam, Chrono Split, Solar Pierce and
Echo Step, within five seconds per step. These temporary forms replace normal
ability requirements during the finisher. Chrono Split produces its delayed
visual echo after two seconds.

An optional finale asks for F on four one-second beats. Success grants bonus
gear/titles and a restored-Rift ending with bundled generic spoken narration.
Early presses, missed beats or F6 all produce standard victory. Both victories
award the core equipment set and lead to the final beacon/save screen.

## Sources and adaptation boundaries

The implementation uses `00 Upgrade Trees and Ability Unlock Paths`, `00 Zone
Design Drafts`, both `00 Zone-Specific NPC` documents, the seven numbered zone
designs (including the approved Coastal City and Titan Arena additions), and
all four `08` Sovereign/final-strike documents.

The current playable is a top-down Pygame arena game. Vertical platforming,
statue physics and alternate 2.5D routes are represented by traversal pads and
ordered interactions. Past/future information appears as separate guardian
labels in co-op rather than separate physical displays, and keyboard solo play
can toggle the view. It does not implement new controller support, physical
climbing simulations, or fully modeled cinematic animations. Enemy behaviors and companion combat
are compact arena adaptations. NPC conversations use text; cutscenes have
recorded generic synthesized narration. No actor voices are imitated.

The earlier cutscenes remain: Verdant at the Temple entrance, Echoing after the
cavern echo puzzle, Ashen after the Flamebound Titan, Clockwork after city power
restoration, and Rift/Sovereign at the final zone and victory. Old five-zone
checkpoints migrate to Temple, Tunnel, Caverns, City or Sky Rift respectively;
training completion is preserved. New saves carry a campaign identifier.

## Level map and Kaiju Camp

`C` from the opening screen opens the Earth’s Protectors map; `M` opens it
during a mission. Its spiral route presents Hollow Earth (Temple of Titans,
Crystal Caverns and Suko’s Tunnel Run), Surface World (Coastal City, Volcanic
Ridge and Titan Arena), then Sky Rift. A glowing green node is playable, a
yellow node is complete, the Sky Rift carries a red boss marker, and the blue
Training Nexus starts or replays the required practice sequence. The selected
node shows its authored mission and boss preview, while the Kaiju Tracker shows
the active local party.

Completing a mission unlocks the next node. The unlocked frontier is saved
separately from the current mission, so replaying an earlier zone never removes
later access. Players may click an unlocked node or use left/right and Enter to
replay it with their earned upgrades and rewards.

Kaiju Camp is available from the map with `C`. It offers a guardian assignment
for the next map-launched mission (keys 1–3 exchange the selected player-one
guardian with Godzilla, Kong, or young Titan Suko), an achievements/relics
display, and Suko’s three-catch Pebble Dash mini-game. Completing Pebble Dash
adds its badge to the persistent reward collection. Training remains available
from the blue Nexus button or `T`.

## Verification

Run the focused gameplay suite:

```sh
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest tests/unit/p0/gameplay -q -o addopts=''
```

The suite covers the complete seven-zone route, puzzle and boss gates, upgrade
costs/prerequisites/persistence, old-save migration, NPC rewards, shrine revival,
solo and co-op celestial forms, telegraphed attacks, time reversal, both endings,
and narration files. Pygame dummy-video smoke checks render every zone, all
upgrade branches, NPC conversations and the alternate ending. Narration can be
regenerated with `scripts/generate_cutscene_narration.py` using local eSpeak NG.

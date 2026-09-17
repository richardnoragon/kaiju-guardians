# World sprite atlases

18 PNG sheets provide 288 frames for 108 world assets: 35 enemies and bosses, one training target, 12 NPCs, 32 interactive objects and treasures, 16 scenery props, and 12 combat effects. The three playable guardian sheets remain separate.

Generated using the built-in imagegen tool. The exact final prompt for every sheet and its ordered asset list are in [world_manifest.json](world_manifest.json). PNGs retain their generated transparency. No generated image paths outside the package are needed at runtime.

## Sheets

| File | Contents |
| --- | --- |
| [enemies_1.png](enemies_1.png) | Stone Scarab, Titan Warden, Echo Bat, Guardian of the Glyph |
| [enemies_2.png](enemies_2.png) | Shardling, Cave Wyrm, Mirror Wraith, Crystal Sentinel |
| [enemies_3.png](enemies_3.png) | Magma Crawler, Tunnel Drake, Ash Wraith, Flamebound Titan |
| [enemies_4.png](enemies_4.png) | Urban Drone, Flood Fiend, Signal Wraith, Titan Enforcer |
| [enemies_5.png](enemies_5.png) | Lava Sprite, Ash Stalker, Molten Titan, Ridge Tyrant |
| [enemies_6.png](enemies_6.png) | Arena Phantom, Rune Sentinel, Skyborn Wyrm, Titan Echo |
| [enemies_7.png](enemies_7.png) | Void Wisp, Rift Sentinel, Chrono Shade, Rift Sovereign |
| [rift_minions.png](rift_minions.png) | Graviton Leech, Orbital Mine, Time Wraith, Photon Serpent |
| [rift_elites.png](rift_elites.png) | Mirror Sentinel, Void Echo, Rift Beast, Training Target |
| [npcs_1.png](npcs_1.png) | Luma the Echokeeper, Tharn the Gemsmith, Suko the Survivor, Dr. Vex |
| [npcs_2.png](npcs_2.png) | Nyra the Hacker, Captain Rell, Elder Pyra, Korr the Climber |
| [npcs_3.png](npcs_3.png) | Arkon the Trialmaster, Lyra of the Echo Flame, The Riftwalker, Echo of You |
| [objects.png](objects.png) | Crystal, Beacon Locked, Beacon Ready, Puzzle Glyph, Puzzle Statue, Puzzle Drum, Puzzle Mirror, Puzzle Platform, Puzzle Checkpoint, Puzzle Valve, Puzzle Circuit, Puzzle Pump, Puzzle Tower, Puzzle Conduit, Puzzle Pillar, Puzzle Sigil |
| [treasures.png](treasures.png) | Ritual Shrine, Echo Crystal Shrine, Cooling Crystal Shrine, Emergency Terminal, Ember Heart Shrine, Titan Spark Altar, Star Fragment Altar, Titan Relic, Echo Shard, Tunnel Ember Shard, City Echo Relic, Volcanic Sigil, Arena Sigil, Rift Echo, Trial Portal, Void Lens |
| [scenery.png](scenery.png) | Temple Pillar, Temple Vine, Cavern Crystal, Cavern Rock, Tunnel Vent, Tunnel Ridge, City Tower, City Barrier, Volcanic Rock, Lava Pool, Arena Pillar, Arena Gong, Rift Gate, Rift Island, Boulder, Star Fragment |
| [effects_1.png](effects_1.png) | roar, thunder, echo, dash |
| [effects_2.png](effects_2.png) | trap, electric_trap, void, surge |
| [effects_3.png](effects_3.png) | bloom, tempest, gravity, atomic |

## Runtime use

Enemies, NPCs and effects use four frames per row at six frames per second. Static prop sheets contain sixteen different objects in reading order. Enemy animation freezes while stunned, phasing uses reduced opacity, and spent shrines fade. Combat rays rotate the atomic beam along their actual direction. Existing hit areas, danger rings, puzzle numbers, shield indicators and health markers remain authoritative.

`world_frames.json` stores the inspected frame rectangles. Generated sheets do not always obey a mathematically uniform grid, so the indexer finds transparent gutters. The renderer fits each animation strip with a shared scale and baseline, caches loaded sheets and scaled frames, and never modifies cached opacity. Frame metadata is used by gameplay, training, NPC conversations, the campaign map, camp and cutscenes. The existing procedural scene backgrounds and UI remain in use.

To re-index after replacing a sheet:

```sh
.venv/bin/python tools/asset_pipeline/index_world_sprites.py
```

This reads PNG alpha with pygame and numpy and writes only rectangle metadata. Inspect the resulting frames before committing a replacement. Runtime requires pygame, not numpy for indexing.

Coverage: `tests/unit/p0/gameplay/test_world_sprites.py` validates all frame bounds and alpha, roster mappings, every zone chamber, summoned boss minions, four boss phases, effects, NPC conversations, cutscenes and map/camp screens.



### 🧩 1. Module Overview

| Module | Description | Key Responsibilities |
|--------|-------------|----------------------|
| **Game Loop Controller** | Central orchestrator | Manages game states (menu, gameplay, pause, etc.) |
| **Character Controller** | Player movement & abilities | Handles input, physics, ability execution |
| **Puzzle Engine** | Puzzle logic & triggers | Validates solutions, triggers events |
| **Combat System** | Enemy AI & combat mechanics | Manages attacks, damage, health |
| **Multiplayer System** | Online co-op sync | Syncs player actions and game state |
| **Zone Manager** | Environment loading | Loads zones, transitions, secrets |
| **UI System** | Interface rendering | Displays health, abilities, dialogue |
| **Audio System** | Sound playback | Plays music, effects, voice lines |
| **Progression System** | XP, upgrades, unlocks | Tracks player growth and rewards |
| **Narrative System** | Cutscenes & dialogue | Manages story events and NPC interactions |

---

### 🧠 Core Modules

| Module         | Description                                                                 |
|----------------|-----------------------------------------------------------------------------|
| `core/`        | Game loop, global event dispatcher, and state management                   |
| `characters/`  | Kaiju movement, abilities, and player control logic                         |
| `puzzles/`     | Puzzle definitions, triggers, and puzzle resolution logic                   |
| `combat/`      | Enemy AI, combat mechanics, and ability effects                             |
| `multiplayer/` | Networking layer for co-op gameplay and state synchronization               |
| `zones/`       | Zone transitions, loading, and unlock logic                                 |
| `ui/`          | HUD elements, menus, and user interaction                                   |
| `audio/`       | Sound effects, music playback, and audio triggers                           |
| `progression/` | XP system, upgrades, and achievement tracking                               |
| `narrative/`   | Cutscene handling, dialogue systems, and story progression                  |
| `assets/`      | Static resources: sprites, audio files, UI elements                         |
| `tests/`       | Unit and integration tests for core systems                                 |

---

### 🔄 Event-Driven Communication

The project uses a centralized `EventDispatcher` to decouple modules. This allows systems to react to events without tight coupling.

#### Example Flow:
- `PuzzleManager` emits `"PUZZLE_SOLVED"` event.
- `ZoneManager` listens and unlocks the next area.
- `UI`, `Audio`, and `Multiplayer` modules can also respond to the same event.

---

### 🧩 Puzzle System

Each puzzle is a self-contained module:
- `gravity_collapse.py`: Physics-based puzzle
- `temporal_distortion.py`: Time manipulation puzzle

All puzzles are managed by `puzzle_manager.py`, which handles state and triggers.

---

### 🦖 Character System

Each kaiju has its own module:
- `godzilla.py`: Tank-style character with ranged attacks
- `kong.py`: Agile melee fighter
- `suko.py`: Support character with puzzle-enhancing abilities

`controller.py` handles input and ability usage.

---

### 🛡️ Combat System

- `enemy.py`: Base enemy class and behavior
- `combat_system.py`: Damage, targeting, and status effects
- `abilities.py`: Kaiju powers and cooldowns

---

### 🌐 Multiplayer System

- `network_manager.py`: Handles connections and message passing
- `sync_handler.py`: Ensures game state consistency across clients

---

### 🧪 Testing Strategy

Tests are located in `tests/` and cover:
- Event dispatching
- Puzzle resolution
- Zone unlocking
- Combat interactions

Use `pytest` to run all tests.


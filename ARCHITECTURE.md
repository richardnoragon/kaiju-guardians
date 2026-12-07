# Architecture

Reviewed against the checkout on 2026-10-02.

## Runtime

```text
python -m kaiju_guardians
  -> main.main: arguments and logging
     -> gameplay.first_playable.run: default local campaign
     -> core.gameloop.game_application.GameApplication: --legacy
```

The default runtime owns profile selection, party selection, training, campaign navigation, encounters, and rendering. Pygame input and simulation run in the local game loop. Normal play does not require an account server or relational database.

## Modules

| Module | Responsibility |
| --- | --- |
| `gameplay/first_playable.py` | Session flow, encounters, input, presentation |
| `gameplay/campaign_content.py` | Seven-zone and chamber definitions |
| `gameplay/first_playable_content.py` | Levels and guardian roles |
| `gameplay/profile_store.py` | Username validation, training completion, checkpoints |
| `gameplay/training_nexus.py`, `gameplay/level_map.py` | Training and navigation |
| `gameplay/guardian_combat.py`, `gameplay/zone_objectives.py` | Combat and objectives |
| `gameplay/upgrade_trees.py`, `gameplay/zone_npcs.py` | Progression and interactions |
| `core/dependency_injection/`, `core/events/`, `core/state/` | Shared framework services |
| `accounts/`, `multiplayer/`, `save_system/` | Separate account, networking, numbered-save systems |

## Persistence and relationships

One normalized username maps to one JSON profile containing a format version, username, training completion, and optional checkpoint. Checkpoints include level, roles, active slots, completion, upgrades, rewards, and highest unlocked level. The campaign identifier is `seven-zones-v1`; the loader translates supported older campaign indices.

Writes use a temporary file and `os.replace`. This does not provide multi-process locking or backups. The profile store has no relational tables; the [account data model](specs/003-Accounts/002-data-models.md) belongs to a separate system.

## Services, adapters, and communication

The broader framework provides DI, lifecycle, events, and state infrastructure. A compatibility adapter is in `core/dependency_injection/compat/legacy_service_registry_adapter.py`. Consult the [DI guide](docs/technical/architecture/di_usage_guide.md) and [event architecture](docs/technical/architecture/event_system_architecture.md) for framework changes.

The active playable coordinates its own state directly. Integrating its transitions with shared services remains distinct work; the older [first playable spec](specs/004-solo-first-playable/spec.md) describes that intention. Do not assume the event bus already owns the default campaign.

## Extensibility

Extend content definitions and focused gameplay modules with deterministic tests. Preserve profile compatibility when changing progression. Keep Pygame work on its runtime thread. A public plugin discovery API is not established; Python modules provide the current extension mechanism. Record changes to state ownership or persistence in [Decisions](DECISIONS.md).

# Kaiju Guardians: Earth's Protectors

A Python/Pygame action-adventure game featuring Godzilla, Kong, and Suko defending Earth. The current development playable supports one to three local players, a Training Nexus, and a seven-zone campaign.

**Maintainer:** Richard Noragon. **Package version:** 0.1.0 (alpha metadata). **Priority:** polish and stabilize local play.

## Install and play

Requires Python 3.10+ and a desktop display.

```sh
git clone https://github.com/richardnoragon/kaiju-guardians.git
cd kaiju-guardians
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m kaiju_guardians --resolution 1280x720
```

On Windows, use `python` to create the environment and `.venv\Scripts\activate` to activate it.

Create a local profile, choose your guardians, complete training, and enter the campaign. Save at the victory screen and use the same username to continue later. See [User guide](USER_GUIDE.md) for controls and saves.

## Current implementation

- One to three local players with distinct guardian combat and abilities.
- Training, campaign map, zone objectives, bosses, NPCs, upgrades, and a guardian journal.
- Seven zones: Temple of Titans, Crystal Caverns, Suko's Tunnel Run, Coastal City, Volcanic Ridge, Titan Arena, and Sky Rift.
- Named JSON checkpoints and optional developer level selection.
- Pygame rendering, world sprites, audio, and cutscene modules.

These features are present in source; release quality requires the checks in [Testing](TESTING.md). Account and multiplayer modules exist separately from the default local runtime. Broader ambitions are in the [game design document](docs/design/core/game_design_document.md).

## Development and layout

```sh
python -m pip install -e ".[dev]"
python -m pip install -r requirements-dev.txt
pre-commit install
python -m pytest tests/unit/p0/gameplay -q
```

| Path | Purpose |
| --- | --- |
| `src/kaiju_guardians/gameplay/` | Active playable, campaign, training, combat, profiles |
| `src/kaiju_guardians/core/` | Framework lifecycle, DI, events, input, state |
| `assets/` | Art, audio, data, original design material |
| `tests/` | Automated tests |
| `docs/`, `specs/` | Detailed documentation and feature specifications |
| `reports/` | Historical validation evidence |

The default launcher enters `gameplay.first_playable`. Use `--legacy --windowed` for the older framework. See [Architecture](ARCHITECTURE.md) and [Contributing](CONTRIBUTING.md).

## Documentation and support

Start with the [document index](TOC.md), [roadmap](ROADMAP.md), [FAQ](FAQ.md), and [changelog](CHANGELOG.md). Report ordinary bugs through [GitHub Issues](https://github.com/richardnoragon/kaiju-guardians/issues). Include reproduction steps, OS, Python version, and commit. Security and conduct reporting also use GitHub; see [Security](SECURITY.md) and [Code of conduct](CODE_OF_CONDUCT.md).

## License

See the existing [MIT license](LICENSE) and [license notes](LICENSE.md). Asset provenance needs review before distribution.

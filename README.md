# 🦖 Kaiju Guardians: Earth's Protectors

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Project Status: Active](https://www.repostatus.org/badges/latest/active.svg)](https://www.repostatus.org/#active)

A family-friendly cooperative action-adventure game featuring heroic kaiju protecting Earth from cosmic threats.

## 🎮 About the Game

**Kaiju Guardians: Earth's Protectors** is an ambitious cooperative action-adventure game that reimagines iconic kaiju as Earth's heroic protectors. Players control Godzilla, Kong, and Suko as they work together to solve environmental puzzles, battle cosmic threats, and save the planet.

### ✨ Key Features

- 🤝 **Cooperative Gameplay**: Local and online co-op with complementary abilities
- 🧩 **Environmental Puzzles**: Five unique puzzle types with escalating complexity
- 🌍 **Seven Unique Zones**: From Crystal Caverns to the cosmic Sky Rift
- 🦖 **Three Playable Characters**: Each with unique abilities and upgrade paths
- 👨‍👩‍👧‍👦 **Family-Friendly**: Designed for ages 8+ with positive themes
- 🎨 **Beautiful 2.5D Graphics**: Vibrant art style with heroic character designs

## 🚀 Quick Start

For a concise player and developer launch guide, see
[Play and develop Kaiju Guardians](docs/PLAY_AND_DEVELOP.md).

### Prerequisites

- Python 3.10 or higher
- pip (Python package installer)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/kaiju-guardians/earth-protectors.git
   cd earth-protectors
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install the game**
   ```bash
   pip install -e .
   ```

4. **Run the game**
   ```bash
   python -m kaiju_guardians
   ```

The default launch first asks for a **username** (3–24 letters, numbers, `_`, or
`-`). Choose **Create / New Game** to open character selection. After clearing
each level, press **S** or click **Save Progress** on the victory screen. Enter
the same username next time and choose **Continue Save** (or press F5) to resume
at the saved level with the saved team. Saving after level one resumes in Crystal
Caverns; saving after level two records completion and allows replay of level two.
Profiles are stored under `~/.local/share/kaiju-guardians/profiles/` on Linux
(or under `XDG_DATA_HOME` when set). Set `KAIJU_GUARDIANS_SAVE_DIR` to use a
different profile directory.

After creating a username, the splash screen opens for the local cooperative first playable.
It explains the objectives, controls, and each character's strengths. Choose one
to three players and assign Godzilla, Kong, and Suko to the active player slots
with the mouse. With the keyboard, use 1–3 to set the player count, Tab to select
a slot, Left/Right to change its character, and Enter to start. Each character is
assigned once. Player 1 uses WASD and Space, or arrow keys when playing alone;
player 2 uses arrow keys and Right
Ctrl; player 3 uses IJKL and Enter. During play, keys 1–3 toggle players in or
out; one guardian always stays active. Together, collect three crystals, clear
three shadows with short-range pulses, and step into the labeled exit beacon
on the right. Once it unlocks, completing level one offers **N** or **Enter**
to advance to the playable Crystal Caverns level. Complete its objectives and
beacon to finish the first playable. Each guardian has separate health;
the encounter ends in defeat when all active guardians are knocked out. R
restarts the current level with the chosen team, M returns to the splash screen,
and Escape quits.
Victory and defeat can both be replayed. The
encounter uses original graphics drawn by Pygame and scales to the window size.
Use `--resolution 1280x720` to choose a window size. The previous framework is
available with `--legacy --windowed` for development.

For local level testing, enable the built-in **developer** profile before launch:

```bash
KAIJU_GUARDIANS_DEV_MODE=1 python -m kaiju_guardians
```

The profile screen then shows a level picker. Select level 1 or 2 and click
**Start Dev Level**, or use Left/Right and F10. The reserved username `developer`
is available only in this explicit local dev mode and does not write player saves.

### Development Setup

For development work, install with development dependencies:

```bash
pip install -e ".[dev]"
pre-commit install
```

## 📁 Project Structure

This project follows industry best practices with a clean, hierarchical structure:

```
kaiju-guardians/
├── 📁 docs/                    # Comprehensive documentation
│   ├── 📁 design/              # Game design documents
│   ├── 📁 technical/           # Technical documentation
│   └── 📁 development/         # Development guides
├── 📁 assets/                  # Game assets
│   ├── 📁 art/                 # Visual assets (concept, sprites, UI)
│   ├── 📁 audio/               # Audio assets (music, SFX, voice)
│   └── 📁 data/                # Game data and localization
├── 📁 src/kaiju_guardians/     # Source code
│   ├── 📁 core/                # Core game systems
│   ├── 📁 characters/          # Character system
│   ├── 📁 gameplay/            # Gameplay mechanics
│   └── 📁 ui/                  # User interface
├── 📁 tests/                   # Test suite
├── 📁 scripts/                 # Automation scripts
└── 📁 tools/                   # Development tools
```

> 📋 **Structure Audit**: This project has undergone a comprehensive structure audit and optimization. See [`docs/PROJECT_STRUCTURE_AUDIT_REPORT.md`](docs/PROJECT_STRUCTURE_AUDIT_REPORT.md) for details.

## 🎯 Game Design

### Characters

- **🐉 Godzilla (The Abyssal Warden)**: Tank-style character with area control and radiation-based abilities
- **🦍 Kong (The Primal Sentinel)**: Agile melee fighter with thunder-based powers and environmental interaction
- **🔥 Suko (The Tunnel Runner)**: Speed-focused character with heat abilities and trap deployment

### Zones

1. **Temple of Titans** - Ancient jungle temple with pattern recognition puzzles
2. **Crystal Caverns** - Subterranean caves with light refraction mechanics
3. **Suko's Tunnel Run** - Volcanic tunnels with reflex challenges
4. **Coastal City** - Futuristic urban environment with tech puzzles
5. **Volcanic Ridge** - Mountain environment with elemental mastery
6. **Titan Arena** - Floating arena with combat-puzzle hybrids
7. **Sky Rift** - Cosmic finale with reality distortion puzzles

## 🛠️ Development

### Available Commands

```bash
# Development
make install-dev          # Install development dependencies
make run                  # Run the game
make run-debug           # Run with debug mode

# Code Quality
make format              # Format code with black and isort
make lint                # Run linting checks
make test                # Run test suite

# Project Maintenance
make validate-all        # Validate project structure
make cleanup             # Clean up temporary files
make docs                # Generate documentation
```

### Project Validation

The project includes comprehensive validation scripts:

```bash
# Validate entire project structure
python scripts/validation/validate_all.py

# Validate specific components
python scripts/validation/check_structure.py
python scripts/validation/check_assets.py
```

## 🧪 Testing

Run the test suite:

```bash
# All tests
make test

# Specific test types
make test-unit           # Unit tests only
make test-integration    # Integration tests only
make test-coverage       # With coverage report
```

## 📚 Documentation

- **[Game Design Document](docs/design/core/game_design_document.md)** - Complete game design overview
- **[Character System](docs/design/characters/)** - Character abilities and progression
- **[Zone Design](docs/design/zones/)** - Detailed zone specifications
- **[Technical Architecture](docs/technical/architecture/)** - System design and code organization
- **[Development Setup](docs/development/setup/)** - Environment setup and contribution guides

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](docs/development/contributing/dev_contributing_guide.md) for details.

### Development Workflow

1. Fork the repository
2. Create a feature branch
3. Follow our coding standards (enforced by pre-commit hooks)
4. Add tests for new functionality
5. Ensure all validation passes
6. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Legendary Entertainment** - For the inspiring kaiju universe
- **Python Community** - For the excellent development tools
- **Game Development Community** - For best practices and patterns

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/kaiju-guardians/earth-protectors/issues)
- **Discussions**: [GitHub Discussions](https://github.com/kaiju-guardians/earth-protectors/discussions)
- **Documentation**: [Project Wiki](https://github.com/kaiju-guardians/earth-protectors/wiki)

---

**Status**: 🏗️ In Development | **Version**: 0.1.0 | **Python**: 3.10+

*Kaiju Guardians: Earth's Protectors - Where legendary creatures become Earth's greatest heroes.*

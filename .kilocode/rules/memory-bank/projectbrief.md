# 🦖 Kaiju Guardians: Earth's Protectors

**Project**: Kaiju Guardians: Earth's Protectors  
**Version**: 0.1.0  
**Status**: 🏗️ In Development  
**Python**: 3.10+  
**License**: MIT

---

## 🎮 About the Game

Kaiju Guardians: Earth's Protectors is a family-friendly cooperative action-adventure game featuring heroic kaiju protecting Earth from cosmic threats. Players control Godzilla, Kong, and Suko as they work together to solve environmental puzzles, battle cosmic threats, and save the planet.

### ✨ Key Features

- **🤝 Cooperative Gameplay**: Local and online co-op with complementary abilities
- **🧩 Environmental Puzzles**: Five unique puzzle types with escalating complexity
- **🌍 Seven Unique Zones**: From Crystal Caverns to the cosmic Sky Rift
- **🦖 Three Playable Characters**: Each with unique abilities and upgrade paths
- **👨‍👩‍👧‍👦 Family-Friendly**: Designed for ages 8+ with positive themes
- **🎨 Beautiful 2.5D Graphics**: Vibrant art style with heroic character designs

---

## 🐉 Characters

### Godzilla (The Abyssal Warden)
- **Role**: Tank-style character with area control and radiation-based abilities
- **Strengths**: High health, area damage, crowd control
- **Specialization**: Radiation pulses, atomic breath, seismic slam

### Kong (The Primal Sentinel)
- **Role**: Agile melee fighter with thunder-based powers
- **Strengths**: Speed, environmental interaction, combo attacks
- **Specialization**: Thunder strikes, vine swinging, Boulder throw

### Suko (The Tunnel Runner)
- **Role**: Speed-focused character with heat abilities
- **Strengths**: Speed, trap deployment, precision strikes
- **Specialization**: Heat vision, tunnel digging, magma traps

---

## 🌍 Zones

1. **Temple of Titans** - Ancient jungle temple with pattern recognition puzzles
2. **Crystal Caverns** - Subterranean caves with light refraction mechanics
3. **Suko's Tunnel Run** - Volcanic tunnels with reflex challenges
4. **Coastal City** - Futuristic urban environment with tech puzzles
5. **Volcanic Ridge** - Mountain environment with elemental mastery
6. **Titan Arena** - Floating arena with combat-puzzle hybrids
7. **Sky Rift** - Cosmic finale with reality distortion puzzles

---

## 🛠️ Technology Stack

### Core Technologies
- **Python 3.10+**: Primary development language
- **pyproject.toml**: Modern Python packaging and configuration
- **black**: Code formatting
- **pytest**: Testing framework
- **pre-commit**: Git hooks for code quality

### Architecture Patterns
- **Event-Driven Architecture**: High-performance event system (Task 1.1 complete)
- **Dependency Injection**: Service container for loose coupling
- **Factory Pattern**: Character and puzzle creation
- **Observer Pattern**: State change notifications

### Project Structure
```
kaiju-guardians/
├── 📁 src/kaiju_guardians/     # Source code
├── 📁 tests/                   # Test suite
├── 📁 docs/                    # Comprehensive documentation
├── 📁 assets/                  # Game assets
├── 📁 config/                  # Configuration files
└── 📁 scripts/                 # Utility scripts
```

---

## 🚀 Quick Start

### Installation
```bash
pip install -e ".[dev]"
pre-commit install
```

### Running the Game
```bash
python -m kaiju_guardians
```

### Development Commands
```bash
make run-debug     # Run with debug mode
make format        # Format code
make lint          # Run linting
make test          # Run tests
```

---

## 📚 Documentation

- **[Game Design Document](docs/design/core/game_design_document.md)**: Complete game design overview
- **[Character System](docs/design/characters/)**: Character abilities and progression
- **[Zone Design](docs/design/zones/)**: Detailed zone specifications
- **[Technical Architecture](docs/technical/architecture/)**: System design and code organization
- **[Development Setup](docs/development/setup/)**: Environment setup and contribution guides

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Follow coding standards (enforced by pre-commit hooks)
4. Add tests for new functionality
5. Ensure all validation passes
6. Submit a pull request

---

*Last Updated: 2025-12-29*

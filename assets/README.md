## Current maps — 2026-10-03

[Current campaign map](maps/00-current-campaign.svg) and seven zone maps in
[`maps/`](maps/) reflect the playable campaign. They show implementation status,
example campaign progress, and stable P1 (cyan), P2 (amber), P3 (violet) markers.
The original PNG illustrations are historical design concepts. These SVG maps
are the current implementation references. Regenerate them with
`PYTHONPATH=src .venv/bin/python scripts/art_map_status.py`.
Live progress and positions come from the active session in the in-game map.
See [Roadmap](../ROADMAP.md) for validation and release status.

---

# 🎮 Kaiju Guardians: Earth's Protectors

> **A family-friendly cooperative action-adventure game featuring iconic kaiju characters**

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://python.org)
[![Pygame](https://img.shields.io/badge/pygame-2.6%2B-green.svg)](https://pygame.org)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Development Status](https://img.shields.io/badge/status-Alpha-orange.svg)](https://github.com/kaiju-guardians/earth-protectors)

## 📋 Table of Contents

- [🎯 Project Overview](#-project-overview)
- [🚀 Quick Start](#-quick-start)
- [🛠️ Development Environment Setup](#️-development-environment-setup)
- [📦 Dependencies](#-dependencies)
- [🏗️ Project Structure](#️-project-structure)
- [🎮 Game Features](#-game-features)
- [🧪 Testing](#-testing)
- [🔧 Development Tools](#-development-tools)
- [📚 Documentation](#-documentation)
- [🤝 Contributing](#-contributing)

## 🎯 Project Overview

**Kaiju Guardians: Earth's Protectors** is an ambitious cooperative action-adventure game that reimagines iconic kaiju as Earth's heroic protectors. Designed for families and players aged 8-15, the game combines puzzle-solving, cooperative gameplay, and positive environmental themes.

### 🌟 Key Features

- **Three Playable Characters**: Godzilla (Abyssal Warden), Kong (Primal Sentinel), Suko (Tunnel Runner)
- **Six Major Zones**: From Crystal Caverns to the cosmic Sky Rift
- **Cooperative Gameplay**: Local and online co-op with complementary abilities
- **Progressive Difficulty**: Adaptive challenges suitable for different age groups
- **Positive Themes**: Teamwork, environmental protection, heroism over destruction

### 🎮 Target Platforms

- **Primary**: Desktop (Windows, macOS, Linux) via Python/Pygame
- **Secondary**: Browser version for wider accessibility
- **Future**: Mobile adaptation consideration

## 🚀 Quick Start

### Prerequisites

- **Python 3.10 or higher** (Python 3.13.5 recommended)
- **Git** (for version control)
- **Windows 10/11** (primary development platform)

### Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/kaiju-guardians/earth-protectors.git
   cd earth-protectors
   ```

2. **Set up the virtual environment**:
   ```bash
   python -m venv venv --upgrade-deps --prompt kaiju-guardians
   ```

3. **Activate the environment**:
   
   **Windows (Command Prompt)**:
   ```cmd
   activate_env.bat
   ```
   
   **Windows (PowerShell)**:
   ```powershell
   .\activate_env.ps1
   ```
   
   **Manual activation**:
   ```cmd
   venv\Scripts\activate
   ```

4. **Install dependencies**:
   ```bash
   pip install -r requirements-dev.txt
   ```

5. **Test the installation**:
   ```bash
   python test_pygame_setup.py
   ```

## 🛠️ Development Environment Setup

### 🐍 Virtual Environment

The project uses Python's built-in `venv` module for environment isolation:

```bash
# Create virtual environment
python -m venv venv --upgrade-deps --prompt kaiju-guardians

# Activate (Windows)
venv\Scripts\activate

# Verify activation
python --version  # Should show Python 3.13.5
pip --version     # Should point to venv directory
```

### 📦 Package Installation

**Production dependencies**:
```bash
pip install -r requirements.txt
```

**Development dependencies** (includes production):
```bash
pip install -r requirements-dev.txt
```

### 🔧 Pre-commit Hooks

Set up automated code quality checks:

```bash
# Install pre-commit hooks
pre-commit install

# Run hooks manually
pre-commit run --all-files
```

## 📦 Dependencies

### 🎮 Core Game Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| **pygame** | 2.6.1 | Core game engine and rendering |
| **pygame-ce** | 2.5.5 | Enhanced pygame community edition |
| **pygame-gui** | 0.6.14 | Advanced UI components |
| **numpy** | 2.3.2 | Mathematical operations for physics |
| **pillow** | 11.3.0 | Image processing and manipulation |
| **python-i18n** | 0.3.9 | Internationalization support |

### 🛠️ Development Tools

| Package | Version | Purpose |
|---------|---------|---------|
| **pytest** | 8.4.1 | Testing framework |
| **black** | 25.1.0 | Code formatting |
| **pylint** | 3.3.8 | Code analysis and linting |
| **mypy** | 1.17.1 | Static type checking |
| **isort** | 6.0.1 | Import sorting |
| **pre-commit** | 4.2.0 | Git hooks for code quality |

## 🏗️ Project Structure

```
kaiju-guardians/
├── 📁 venv/                    # Virtual environment
├── 📁 src/                     # Source code
│   ├── 📁 core/               # Core game engine
│   ├── 📁 gameplay/           # Gameplay systems
│   ├── 📁 puzzles/            # Puzzle mechanics
│   └── 📁 multiplayer/        # Co-op functionality
├── 📁 tests/                   # Test files
├── 📁 assets/                  # Game assets
├── 📁 docs/                    # Documentation (existing design docs)
├── 📄 requirements.txt         # Production dependencies
├── 📄 requirements-dev.txt     # Development dependencies
├── 📄 pyproject.toml          # Project configuration
├── 📄 .gitignore              # Git ignore rules
├── 📄 .pre-commit-config.yaml # Pre-commit hooks
├── 📄 test_pygame_setup.py    # Environment verification
├── 📄 activate_env.bat        # Windows activation script
├── 📄 activate_env.ps1        # PowerShell activation script
└── 📄 README.md               # This file
```

### 📚 Design Documentation

The project includes comprehensive design documentation:

- **Game Design Document**: Core gameplay and mechanics
- **Zone Design**: 7 detailed zone specifications
- **Character Development**: Abilities, progression, and synergies
- **Puzzle Mechanics**: 5 unique puzzle types
- **Boss Battles**: Final boss encounter design
- **Visual Assets**: Concept art and diagrams

## 🎮 Game Features

### 🦖 Playable Characters

#### 🐉 Godzilla - The Abyssal Warden
- **Combat Style**: Area control, long-range attacks
- **Key Abilities**: Atomic Breath, Tectonic Roar, Void Breaker
- **Specialization**: Radiation mastery, planetary guardian

#### 🦍 Kong - The Primal Sentinel
- **Combat Style**: Melee combat, environmental interaction
- **Key Abilities**: Thunder Slam, Titan Grapple, Echo Surge
- **Specialization**: Primal strength, thunder channeling

#### 🔥 Suko - The Tunnel Runner
- **Combat Style**: Speed and agility, trap deployment
- **Key Abilities**: Heat Dash, Crystal Trap, Volcanic Bloom
- **Specialization**: Kinetic reflexes, crystal manipulation

### 🗺️ Game Zones

1. **Temple of Titans** (Beginner) - Pattern recognition, physics puzzles
2. **Crystal Caverns** (Beginner) - Light refraction, sound puzzles
3. **Suko's Tunnel Run** (Intermediate) - Reflex challenges, environmental hazards
4. **Coastal City** (Intermediate) - Tech puzzles, stealth mechanics
5. **Volcanic Ridge** (Advanced) - Elemental mastery, survival challenges
6. **Titan Arena** (Expert) - Combat-puzzle hybrids, trials
7. **Sky Rift** (Master) - Cosmic puzzles, reality distortion

## 🧪 Testing

### 🔍 Environment Verification

Test your setup:
```bash
python test_pygame_setup.py
```

This script verifies:
- ✅ Python and package versions
- ✅ Pygame initialization and display capabilities
- ✅ Audio system functionality
- ✅ Sprite and collision detection
- ✅ Font rendering and image support
- ✅ NumPy integration

### 🧪 Running Tests

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test categories
pytest -m unit          # Unit tests only
pytest -m integration   # Integration tests only
pytest -m "not slow"    # Skip slow tests

# Generate coverage report
pytest --cov=src --cov-report=html
```

### 📊 Test Categories

- **Unit Tests**: Individual component testing
- **Integration Tests**: System interaction testing
- **Performance Tests**: Frame rate and resource usage
- **Gameplay Tests**: Game mechanics validation

## 🔧 Development Tools

### 🎨 Code Formatting

```bash
# Format all Python files
black src/ tests/

# Check formatting without changes
black --check src/ tests/

# Format specific files
black src/core/game_engine.py
```

### 🔍 Code Analysis

```bash
# Lint all source code
pylint src/

# Lint specific modules
pylint src/core/ src/gameplay/

# Type checking
mypy src/

# Import sorting
isort src/ tests/
```

### 🔗 Git Hooks

Pre-commit hooks automatically run on each commit:

- **Trailing whitespace removal**
- **End-of-file fixing**
- **YAML validation**
- **Large file detection**
- **Code formatting** (Black)
- **Import sorting** (isort)
- **Linting** (Pylint)
- **Type checking** (mypy)

## 📚 Documentation

### 📖 Design Documents

Comprehensive game design documentation is available in the project:

- [`00 PROJECT_OVERVIEW.md`](00%20PROJECT_OVERVIEW.md) - Complete project analysis
- [`00 Kaiju Guardians Earths Protectors – Game Design Document.md`](00%20Kaiju%20Guardians%20Earths%20Protectors%20–%20Game%20Design%20Document.md) - Core game design
- Zone-specific design documents (01-07)
- Character development and progression systems
- Puzzle mechanics and boss battle designs

### 🔧 Technical Documentation

- **API Documentation**: Generated from code docstrings
- **Architecture Guide**: System design and module relationships
- **Deployment Guide**: Build and distribution instructions

## 🤝 Contributing

### 🚀 Getting Started

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Set up development environment**: Follow the setup instructions above
4. **Install pre-commit hooks**: `pre-commit install`
5. **Make your changes**: Follow the coding standards
6. **Run tests**: `pytest`
7. **Commit your changes**: `git commit -m 'Add amazing feature'`
8. **Push to branch**: `git push origin feature/amazing-feature`
9. **Open a Pull Request**

### 📝 Coding Standards

- **Python Style**: Follow PEP 8 (enforced by Black)
- **Type Hints**: Use type annotations (checked by mypy)
- **Documentation**: Comprehensive docstrings for all public APIs
- **Testing**: Maintain >90% test coverage
- **Commits**: Use conventional commit messages

### 🐛 Bug Reports

When reporting bugs, please include:

- **Environment details**: OS, Python version, package versions
- **Steps to reproduce**: Clear, numbered steps
- **Expected behavior**: What should happen
- **Actual behavior**: What actually happens
- **Screenshots/logs**: If applicable

### 💡 Feature Requests

For new features:

- **Use case**: Why is this feature needed?
- **Proposed solution**: How should it work?
- **Alternatives**: Other approaches considered
- **Implementation**: Technical considerations

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Pygame Community**: For the excellent game development framework
- **Python Community**: For the robust ecosystem and tools
- **Game Design Inspiration**: Classic kaiju films and cooperative games
- **Family Gaming**: Dedicated to creating positive gaming experiences

---

**🎮 Ready to protect Earth? Let's build something amazing together!**

For questions, suggestions, or support, please [open an issue](https://github.com/kaiju-guardians/earth-protectors/issues) or contact the development team.
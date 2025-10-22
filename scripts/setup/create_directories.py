#!/usr/bin/env python3
"""
Script to create the complete directory structure for the Kaiju Guardians project.
This script implements the comprehensive project structure audit and optimization plan.
"""

import os
from pathlib import Path


def create_directory_structure():
    """Create the complete directory structure."""

    # Define the complete directory structure
    directories = [
        # Documentation structure
        "docs/design/core",
        "docs/design/characters",
        "docs/design/zones",
        "docs/design/puzzles",
        "docs/design/combat",
        "docs/design/narrative",
        "docs/technical/architecture",
        "docs/technical/api",
        "docs/technical/deployment",
        "docs/development/setup",
        "docs/development/testing",
        "docs/development/contributing",
        "docs/assets/diagrams",
        "docs/assets/screenshots",
        "docs/assets/flowcharts",
        # Asset structure
        "assets/art/concept/characters",
        "assets/art/concept/zones",
        "assets/art/concept/puzzles",
        "assets/art/sprites/characters/godzilla",
        "assets/art/sprites/characters/kong",
        "assets/art/sprites/characters/suko",
        "assets/art/sprites/enemies",
        "assets/art/sprites/effects",
        "assets/art/sprites/environment",
        "assets/art/backgrounds/zones",
        "assets/art/backgrounds/menus",
        "assets/art/ui/hud",
        "assets/art/ui/menus",
        "assets/art/ui/buttons",
        "assets/art/ui/icons",
        "assets/audio/music/zones",
        "assets/audio/music/combat",
        "assets/audio/music/ui",
        "assets/audio/sfx/characters/godzilla",
        "assets/audio/sfx/characters/kong",
        "assets/audio/sfx/characters/suko",
        "assets/audio/sfx/environment",
        "assets/audio/sfx/ui",
        "assets/audio/sfx/combat",
        "assets/audio/voice/characters",
        "assets/audio/voice/npcs",
        "assets/audio/voice/narrator",
        "assets/data/zones",
        "assets/data/characters",
        "assets/data/puzzles",
        "assets/data/enemies",
        "assets/data/localization/en",
        "assets/data/localization/es",
        "assets/data/localization/fr",
        "assets/data/localization/de",
        "assets/fonts",
        # Source code structure
        "src/kaiju_guardians/core",
        "src/kaiju_guardians/characters/abilities",
        "src/kaiju_guardians/characters/progression",
        "src/kaiju_guardians/characters/factories",
        "src/kaiju_guardians/gameplay/puzzles",
        "src/kaiju_guardians/gameplay/combat/enemies",
        "src/kaiju_guardians/gameplay/combat/ai",
        "src/kaiju_guardians/gameplay/zones",
        "src/kaiju_guardians/gameplay/progression",
        "src/kaiju_guardians/multiplayer/protocols",
        "src/kaiju_guardians/multiplayer/security",
        "src/kaiju_guardians/ui/menus",
        "src/kaiju_guardians/ui/components",
        "src/kaiju_guardians/ui/widgets",
        "src/kaiju_guardians/ui/themes",
        "src/kaiju_guardians/graphics/effects",
        "src/kaiju_guardians/graphics/assets",
        "src/kaiju_guardians/graphics/shaders",
        "src/kaiju_guardians/audio/effects",
        "src/kaiju_guardians/audio/streaming",
        "src/kaiju_guardians/utils",
        # Test structure
        "tests/unit/p0/core",
        "tests/unit/p0/character_system",
        "tests/unit/p0/combat",
        "tests/unit/p0/save_system",
        "tests/unit/p1/multiplayer",
        "tests/unit/p1/rendering",
        "tests/unit/p1/zones",
        "tests/unit/p2/audio",
        "tests/unit/p2/puzzles",
        "tests/unit/p2/ui",
        "tests/integration/p0/combat",
        "tests/integration/p0/core",
        "tests/integration/p0/multiplayer",
        "tests/integration/p0/save_system",
        "tests/integration/p1/character_system",
        "tests/integration/p1/puzzles",
        "tests/integration/p1/zones",
        "tests/integration/p2/audio",
        "tests/performance/p0/events",
        "tests/performance/p1/combat",
        "tests/performance/p1/save_system",
        "tests/performance/p2/audio",
        "tests/performance/p2/zones",
        "tests/e2e/p0",
        "tests/fixtures/characters",
        "tests/fixtures/zones",
        "tests/fixtures/puzzles",
        "tests/fixtures/assets",
        "tests/utils",
        # Development tools
        "tools/build",
        "tools/deployment",
        "tools/asset_pipeline",
        "tools/dev_utils",
        # Scripts
        "scripts/setup",
        "scripts/testing",
        "scripts/build",
        "scripts/validation",
        "scripts/maintenance",
        # Configuration
        "config/environments/development",
        "config/environments/testing",
        "config/environments/staging",
        "config/environments/production",
        "config/game",
        "config/build",
        # GitHub workflows
        ".github/workflows",
        ".github/templates",
        # Reports directory
        "reports",
    ]

    print("🏗️ Creating directory structure...")
    created_count = 0

    for directory in directories:
        path = Path(directory)
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
            print(f"  ✅ Created: {directory}")
            created_count += 1
        else:
            print(f"  ⏭️ Exists: {directory}")

    print(f"\n📊 Summary: {created_count} directories created")
    return created_count


def create_readme_files():
    """Create README.md files for major directories."""

    readme_configs = {
        "docs/README.md": {
            "title": "Documentation",
            "description": "Comprehensive documentation for the Kaiju Guardians project",
            "sections": ["design/", "technical/", "development/", "assets/"],
        },
        "docs/design/README.md": {
            "title": "Game Design Documentation",
            "description": "Game design documents, character specs, and world building",
            "sections": [
                "core/",
                "characters/",
                "zones/",
                "puzzles/",
                "combat/",
                "narrative/",
            ],
        },
        "docs/technical/README.md": {
            "title": "Technical Documentation",
            "description": "System architecture, APIs, and deployment guides",
            "sections": ["architecture/", "api/", "deployment/"],
        },
        "docs/development/README.md": {
            "title": "Development Documentation",
            "description": "Setup guides, testing procedures, and contribution guidelines",
            "sections": ["setup/", "testing/", "contributing/"],
        },
        "assets/README.md": {
            "title": "Game Assets",
            "description": "Visual, audio, and data assets for the game",
            "sections": ["art/", "audio/", "data/", "fonts/"],
        },
        "src/kaiju_guardians/README.md": {
            "title": "Source Code",
            "description": "Main game source code package",
            "sections": [
                "core/",
                "characters/",
                "gameplay/",
                "multiplayer/",
                "ui/",
                "graphics/",
                "audio/",
                "utils/",
            ],
        },
        "tests/README.md": {
            "title": "Test Suite",
            "description": "Comprehensive test suite for the game",
            "sections": ["unit/", "integration/", "e2e/", "fixtures/", "utils/"],
        },
        "tools/README.md": {
            "title": "Development Tools",
            "description": "Build tools, deployment scripts, and development utilities",
            "sections": ["build/", "deployment/", "asset_pipeline/", "dev_utils/"],
        },
        "scripts/README.md": {
            "title": "Automation Scripts",
            "description": "Setup, testing, build, and maintenance scripts",
            "sections": ["setup/", "testing/", "build/", "validation/", "maintenance/"],
        },
        "config/README.md": {
            "title": "Configuration Files",
            "description": "Environment-specific and build configuration files",
            "sections": ["environments/", "game/", "build/"],
        },
    }

    print("\n📝 Creating README files...")
    created_count = 0

    for file_path, config in readme_configs.items():
        path = Path(file_path)
        if not path.exists():
            content = f"""# {config['title']}

{config['description']}

## 📁 Directory Structure

"""
            for section in config["sections"]:
                section_name = section.rstrip("/").replace("_", " ").title()
                content += f"- **{section}** - {section_name} related files\n"

            content += f"""
## 🔗 Related Documentation

- [Project Overview](../README.md)
- [Contributing Guidelines](../CONTRIBUTING.md)

## 📝 Guidelines

- Follow project naming conventions
- Maintain consistent file organization  
- Update this README when adding new content
- Reference related documentation appropriately

---

*This directory is part of the Kaiju Guardians: Earth's Protectors project structure.*
"""

            path.write_text(content)
            print(f"  ✅ Created: {file_path}")
            created_count += 1
        else:
            print(f"  ⏭️ Exists: {file_path}")

    print(f"\n📊 Summary: {created_count} README files created")
    return created_count


def create_init_files():
    """Create __init__.py files for Python packages."""

    init_configs = {
        "src/kaiju_guardians/__init__.py": '''"""
Kaiju Guardians: Earth's Protectors
A cooperative action-adventure game featuring heroic kaiju.
"""

__version__ = "0.1.0"
__author__ = "Kaiju Guardians Development Team"

# Public API exports
from .main import main

__all__ = [
    "main",
]
''',
        "src/kaiju_guardians/core/__init__.py": '''"""
Core game systems and utilities.
"""

from .game_loop import GameLoop
from .event_dispatcher import EventDispatcher
from .state_manager import StateManager

__all__ = [
    "GameLoop",
    "EventDispatcher", 
    "StateManager",
]
''',
        "src/kaiju_guardians/characters/__init__.py": '''"""
Character system including kaiju, abilities, and progression.
"""

from .base import KaijuBase
from .godzilla import Godzilla
from .kong import Kong
from .suko import Suko
from .controller import CharacterController

__all__ = [
    "KaijuBase",
    "Godzilla",
    "Kong", 
    "Suko",
    "CharacterController",
]
''',
        "src/kaiju_guardians/gameplay/__init__.py": '''"""
Gameplay systems including puzzles, combat, and zones.
"""

__all__ = []
''',
        "src/kaiju_guardians/multiplayer/__init__.py": '''"""
Multiplayer networking and synchronization systems.
"""

from .network_manager import NetworkManager
from .sync_handler import SyncHandler

__all__ = [
    "NetworkManager",
    "SyncHandler",
]
''',
        "src/kaiju_guardians/ui/__init__.py": '''"""
User interface systems and components.
"""

from .ui_manager import UIManager
from .hud import HUD

__all__ = [
    "UIManager",
    "HUD",
]
''',
        "src/kaiju_guardians/graphics/__init__.py": '''"""
Graphics and rendering systems.
"""

from .renderer import Renderer
from .sprite_manager import SpriteManager

__all__ = [
    "Renderer",
    "SpriteManager",
]
''',
        "src/kaiju_guardians/audio/__init__.py": '''"""
Audio management and playback systems.
"""

from .audio_manager import AudioManager
from .sound_manager import SoundManager
from .music_manager import MusicManager

__all__ = [
    "AudioManager",
    "SoundManager",
    "MusicManager",
]
''',
        "src/kaiju_guardians/utils/__init__.py": '''"""
Utility functions and helper classes.
"""

__all__ = []
''',
        "tests/__init__.py": '''"""
Test suite for Kaiju Guardians.
"""
''',
    }

    # Create __init__.py for all Python package directories
    src_path = Path("src/kaiju_guardians")
    tests_path = Path("tests")

    print("\n🐍 Creating __init__.py files...")
    created_count = 0

    # Create configured __init__.py files
    for file_path, content in init_configs.items():
        path = Path(file_path)
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
            print(f"  ✅ Created: {file_path}")
            created_count += 1
        else:
            print(f"  ⏭️ Exists: {file_path}")

    # Create empty __init__.py files for remaining directories
    for root_path in [src_path, tests_path]:
        if root_path.exists():
            for directory in root_path.rglob("*"):
                if directory.is_dir() and not (directory / "__init__.py").exists():
                    # Skip __pycache__ and other special directories
                    if (
                        directory.name.startswith(".")
                        or directory.name == "__pycache__"
                    ):
                        continue

                    init_file = directory / "__init__.py"
                    init_file.write_text(f'"""\n{directory.name} package.\n"""\n')
                    print(f"  ✅ Created: {init_file}")
                    created_count += 1

    print(f"\n📊 Summary: {created_count} __init__.py files created")
    return created_count


def main():
    """Main execution function."""
    print("🚀 Kaiju Guardians Project Structure Setup")
    print("=" * 60)

    try:
        # Create directory structure
        dir_count = create_directory_structure()

        # Create README files
        readme_count = create_readme_files()

        # Create Python package files
        init_count = create_init_files()

        print("\n" + "=" * 60)
        print("✅ PROJECT STRUCTURE SETUP COMPLETE")
        print("=" * 60)
        print(f"📁 Directories created: {dir_count}")
        print(f"📝 README files created: {readme_count}")
        print(f"🐍 __init__.py files created: {init_count}")
        print("\n🎉 The project structure is now ready for file migration!")

        return True

    except Exception as e:
        print(f"\n❌ Error during setup: {e}")
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)

#!/usr/bin/env python3
"""Create and harden the Kaiju Guardians project directory structure."""

from __future__ import annotations

import textwrap
from pathlib import Path
from typing import Iterable

from scripts.common.automation import (
    ScriptContext,
    ScriptError,
    StepDefinition,
    build_base_parser,
    run_script,
)

REPO_ROOT = Path(__file__).resolve().parents[2]

STEP_IDS = {
    "validate": "S-SETUP-CREATE-DIRS-01",
    "directories": "S-SETUP-CREATE-DIRS-02",
    "readmes": "S-SETUP-CREATE-DIRS-03",
    "packages": "S-SETUP-CREATE-DIRS-04",
}

EXIT_CODES = {
    "validate": 2,
    "directories": 3,
    "readmes": 4,
    "packages": 5,
}


DIRECTORIES: tuple[str, ...] = (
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
    "assets/audio/sfx/enemies",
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
    "tools/build",
    "tools/deployment",
    "tools/asset_pipeline",
    "tools/dev_utils",
    "scripts/setup",
    "scripts/testing",
    "scripts/build",
    "scripts/validation",
    "scripts/maintenance",
    "config/environments/development",
    "config/environments/testing",
    "config/environments/staging",
    "config/environments/production",
    "config/game",
    "config/build",
    "config/test_profiles",
    ".github/workflows",
    ".github/templates",
    "reports",
)


SECTION_BUILD = "build/"
SECTION_DEPLOYMENT = "deployment/"
SECTION_ASSET_PIPELINE = "asset_pipeline/"
SECTION_DEV_UTILS = "dev_utils/"
SECTION_SETUP = "setup/"
SECTION_TESTING = "testing/"
SECTION_VALIDATION = "validation/"
SECTION_MAINTENANCE = "maintenance/"


README_CONFIGS = {
    "docs/README.md": {
        "title": "Documentation",
        "description": ("Comprehensive documentation for the Kaiju Guardians project"),
        "sections": ("design/", "technical/", "development/", "assets/"),
    },
    "docs/design/README.md": {
        "title": "Game Design Documentation",
        "description": ("Game design documents, character specs, and world building"),
        "sections": (
            "core/",
            "characters/",
            "zones/",
            "puzzles/",
            "combat/",
            "narrative/",
        ),
    },
    "docs/technical/README.md": {
        "title": "Technical Documentation",
        "description": "System architecture, APIs, and deployment guides",
        "sections": ("architecture/", "api/", "deployment/"),
    },
    "docs/development/README.md": {
        "title": "Development Documentation",
        "description": (
            "Setup guides, testing procedures, and contribution guidelines"
        ),
        "sections": ("setup/", "testing/", "contributing/"),
    },
    "assets/README.md": {
        "title": "Game Assets",
        "description": "Visual, audio, and data assets for the game",
        "sections": ("art/", "audio/", "data/", "fonts/"),
    },
    "src/kaiju_guardians/README.md": {
        "title": "Source Code",
        "description": "Main game source code package",
        "sections": (
            "core/",
            "characters/",
            "gameplay/",
            "multiplayer/",
            "ui/",
            "graphics/",
            "audio/",
            "utils/",
        ),
    },
    "tests/README.md": {
        "title": "Test Suite",
        "description": "Comprehensive test suite for the game",
        "sections": ("unit/", "integration/", "e2e/", "fixtures/", "utils/"),
    },
    "tools/README.md": {
        "title": "Development Tools",
        "description": ("Build tools, deployment scripts, and development utilities"),
        "sections": (
            SECTION_BUILD,
            SECTION_DEPLOYMENT,
            SECTION_ASSET_PIPELINE,
            SECTION_DEV_UTILS,
        ),
    },
    "scripts/README.md": {
        "title": "Automation Scripts",
        "description": "Setup, testing, build, and maintenance scripts",
        "sections": (
            SECTION_SETUP,
            SECTION_TESTING,
            SECTION_BUILD,
            SECTION_VALIDATION,
            SECTION_MAINTENANCE,
        ),
    },
    "config/README.md": {
        "title": "Configuration Files",
        "description": ("Environment-specific and build configuration files"),
        "sections": ("environments/", "game/", "build/"),
    },
}


INIT_CONFIGS = {
    "src/kaiju_guardians/__init__.py": textwrap.dedent(
        '''\
        """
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
        '''
    ),
    "src/kaiju_guardians/core/__init__.py": textwrap.dedent(
        '''\
        """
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
        '''
    ),
    "src/kaiju_guardians/characters/__init__.py": textwrap.dedent(
        '''\
        """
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
        '''
    ),
    "src/kaiju_guardians/gameplay/__init__.py": textwrap.dedent(
        '''\
        """
        Gameplay systems including puzzles, combat, and zones.
        """

        __all__ = []
        '''
    ),
    "src/kaiju_guardians/multiplayer/__init__.py": textwrap.dedent(
        '''\
        """
        Multiplayer networking and synchronization systems.
        """

        from .network_manager import NetworkManager
        from .sync_handler import SyncHandler

        __all__ = [
            "NetworkManager",
            "SyncHandler",
        ]
        '''
    ),
    "src/kaiju_guardians/ui/__init__.py": textwrap.dedent(
        '''\
        """
        User interface systems and components.
        """

        from .ui_manager import UIManager
        from .hud import HUD

        __all__ = [
            "UIManager",
            "HUD",
        ]
        '''
    ),
    "src/kaiju_guardians/graphics/__init__.py": textwrap.dedent(
        '''\
        """
        Graphics and rendering systems.
        """

        from .renderer import Renderer
        from .sprite_manager import SpriteManager

        __all__ = [
            "Renderer",
            "SpriteManager",
        ]
        '''
    ),
    "src/kaiju_guardians/audio/__init__.py": textwrap.dedent(
        '''\
        """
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
        '''
    ),
    "src/kaiju_guardians/utils/__init__.py": textwrap.dedent(
        '''\
        """
        Utility functions and helper classes.
        """

        __all__ = []
        '''
    ),
    "tests/__init__.py": textwrap.dedent(
        '''\
        """
        Test suite for Kaiju Guardians.
        """
        '''
    ),
}


def _validate_environment(context: ScriptContext) -> None:
    repo_markers = (
        "pyproject.toml",
        "README.md",
    )
    missing = [name for name in repo_markers if not (REPO_ROOT / name).exists()]
    if missing:
        raise ScriptError(
            "Repository markers missing; run from project root",
            exit_code=EXIT_CODES["validate"],
        )
    context.logger.debug("Validated repository root: %s", REPO_ROOT)


def _create_directories(context: ScriptContext) -> None:
    created = []
    for directory in DIRECTORIES:
        path = REPO_ROOT / directory
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
            created.append(directory)
            context.logger.debug("Created directory %s", directory)
        else:
            context.logger.debug("Directory already present %s", directory)

    context.logger.info("Directories created: %s", len(created))


def _create_readmes(context: ScriptContext) -> None:
    created = []
    for file_path, config in README_CONFIGS.items():
        path = REPO_ROOT / file_path
        if path.exists():
            context.logger.debug("README already present %s", file_path)
            continue

        path.parent.mkdir(parents=True, exist_ok=True)
        description = str(config.get("description", ""))
        content_lines: list[str] = [
            f"# {config['title']}",
            "",
            description,
            "",
        ]
        content_lines.append("## Directory Structure")
        content_lines.append("")
        for section in config["sections"]:
            section_display = section.rstrip("/").replace("_", " ").title()
            content_lines.append(f"- **{section}** - {section_display} related files")

        content_lines.extend(
            [
                "",
                "## Related Documentation",
                "",
                "- [Project Overview](../README.md)",
                "- [Contributing Guidelines](../CONTRIBUTING.md)",
                "",
                "## Guidelines",
                "",
                "- Follow project naming conventions",
                "- Maintain consistent file organization",
                "- Update this README when adding new content",
                "- Reference related documentation appropriately",
                "",
                "---",
                "",
                (
                    "*This directory is part of the Kaiju Guardians: "
                    "Earth's Protectors project structure.*"
                ),
                "",
            ]
        )

        path.write_text("\n".join(content_lines), encoding="utf-8")
        created.append(file_path)
        context.logger.debug("Created README %s", file_path)

    context.logger.info("README files created: %s", len(created))


def _create_init_files(context: ScriptContext) -> None:
    created = _write_configured_init_files(context)
    created.extend(_ensure_package_markers(context))
    context.logger.info("__init__ files created: %s", len(created))


def _write_configured_init_files(context: ScriptContext) -> list[str]:
    created: list[str] = []
    for file_path, content in INIT_CONFIGS.items():
        path = REPO_ROOT / file_path
        if path.exists():
            context.logger.debug("__init__ already present %s", file_path)
            continue

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        created.append(file_path)
        context.logger.debug("Created configured __init__ %s", file_path)

    return created


def _ensure_package_markers(context: ScriptContext) -> list[str]:
    created: list[str] = []
    search_roots = (
        REPO_ROOT / "src/kaiju_guardians",
        REPO_ROOT / "tests",
    )

    for root_path in search_roots:
        if not root_path.exists():
            context.logger.debug("Skipping missing root %s", root_path)
            continue

        for directory in _iter_package_directories(root_path):
            init_file = directory / "__init__.py"
            if init_file.exists():
                continue

            init_file.write_text(
                f'"""\n{directory.name} package.\n"""\n',
                encoding="utf-8",
            )
            created.append(str(init_file.relative_to(REPO_ROOT)))
            context.logger.debug(
                "Created package marker %s", init_file.relative_to(REPO_ROOT)
            )

    return created


def _iter_package_directories(root_path: Path) -> Iterable[Path]:
    for directory in root_path.rglob("*"):
        if not directory.is_dir():
            continue
        if directory.name.startswith("."):
            continue
        if directory.name == "__pycache__":
            continue
        yield directory


def _build_steps() -> Iterable[StepDefinition]:
    return (
        StepDefinition(
            step_id=STEP_IDS["validate"],
            description="Validate repository root markers",
            action=_validate_environment,
            failure_exit_code=EXIT_CODES["validate"],
        ),
        StepDefinition(
            step_id=STEP_IDS["directories"],
            description="Create directory hierarchy",
            action=_create_directories,
            failure_exit_code=EXIT_CODES["directories"],
        ),
        StepDefinition(
            step_id=STEP_IDS["readmes"],
            description="Create documentation README files",
            action=_create_readmes,
            failure_exit_code=EXIT_CODES["readmes"],
        ),
        StepDefinition(
            step_id=STEP_IDS["packages"],
            description="Seed Python package __init__ files",
            action=_create_init_files,
            failure_exit_code=EXIT_CODES["packages"],
        ),
    )


def main() -> int:
    parser = build_base_parser(
        "Create the Kaiju Guardians project directories, READMEs, and packages"
    )
    args = parser.parse_args()
    return run_script(
        script_name="scripts.setup.create_directories",
        steps=list(_build_steps()),
        args=args,
    )


if __name__ == "__main__":
    raise SystemExit(main())

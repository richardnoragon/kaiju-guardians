#!/usr/bin/env python3
"""Migrate legacy assets into the current Kaiju Guardians structure."""

from __future__ import annotations

import shutil
import textwrap
from pathlib import Path
from typing import Dict

from scripts.common.automation import (
    ScriptContext,
    ScriptError,
    StepDefinition,
    build_base_parser,
    run_script,
)

REPO_ROOT = Path(__file__).resolve().parents[2]

STEP_IDS = {
    "validate": "S-SETUP-MIGRATE-FILES-01",
    "migrate": "S-SETUP-MIGRATE-FILES-02",
    "workspace": "S-SETUP-MIGRATE-FILES-03",
    "entrypoint": "S-SETUP-MIGRATE-FILES-04",
}

EXIT_CODES = {
    "validate": 11,
    "migrate": 12,
    "workspace": 13,
    "entrypoint": 14,
}


def get_file_migration_map() -> Dict[str, str]:
    """Return the mapping of legacy files to their new locations."""

    return {
        "00 Kaiju Guardians Earths Protectors – Game Design Document.md": (
            "docs/design/core/game_design_document.md"
        ),
        "00 PROJECT_OVERVIEW.md": "docs/design/core/project_overview.md",
        "00 gameplay loop explained.md": ("docs/design/core/gameplay_loop_design.md"),
        "00 Gameplay loop ideas.md": "docs/design/core/gameplay_ideas.md",
        "00 Sky Rift Game Development Checklist.md": (
            "docs/development/setup/development_checklist.md"
        ),
        "00 Main Character Bios and Backstories.md": (
            "docs/design/characters/character_bios.md"
        ),
        "00 Relationships Alliances and Rivalries.md": (
            "docs/design/characters/character_relationships.md"
        ),
        "00 Signature Abilities Combat Styles and Progression.md": (
            "docs/design/characters/character_abilities_progression.md"
        ),
        "00 Synergy Bonuses and Elemental Fusions.md": (
            "docs/design/characters/character_synergy_system.md"
        ),
        "00 Upgrade Trees and Ability Unlock Paths.md": (
            "docs/design/characters/character_upgrade_trees.md"
        ),
        "00 Zone Design Drafts.md": ("docs/design/zones/zone_design_overview.md"),
        "00 Level Map Concept.md": ("docs/design/zones/zone_level_map_concept.md"),
        "01 Temple of Titans Zone Design.md": (
            "docs/design/zones/zone_temple_of_titans.md"
        ),
        "02 Crystal Caverns Zone Design.md": (
            "docs/design/zones/zone_crystal_caverns.md"
        ),
        "03 Sukos Tunnel Run Zone Design.md": (
            "docs/design/zones/zone_sukos_tunnel_run.md"
        ),
        "04 Coastal City Zone Design.md": ("docs/design/zones/zone_coastal_city.md"),
        "05 Volcanic Ridge Zone Design.md": (
            "docs/design/zones/zone_volcanic_ridge.md"
        ),
        "06 Titan Arena Zone Design.md": ("docs/design/zones/zone_titan_arena.md"),
        "07 Sky Rift Zone Design.md": "docs/design/zones/zone_sky_rift.md",
        "00 Zone-Specific NPCs.md": "docs/design/zones/zone_npcs.md",
        "Puzzle Mechanics Sketches.md": (
            "docs/design/puzzles/puzzle_mechanics_overview.md"
        ),
        "00 Puzzle Factory Interface.md": (
            "docs/design/puzzles/puzzle_factory_interface.md"
        ),
        "00 puzzle_interaction_flow_diagram.md": (
            "docs/design/puzzles/puzzle_interaction_flow.md"
        ),
        "00 combat_instruction_flow_diagram.md": (
            "docs/design/combat/combat_instruction_flow.md"
        ),
        "08 Boss Encounter The Rift Sovereign.md": (
            "docs/design/combat/combat_boss_encounter_rift_sovereign.md"
        ),
        "08 Final Boss Battle The Rift Sovereign.md": (
            "docs/design/combat/combat_final_boss_battle.md"
        ),
        "08 Final Strike Player Abilities and Combos.md": (
            "docs/design/combat/combat_final_strike_abilities.md"
        ),
        "08 The Rift Sovereign Attack Patterns and Animations.md": (
            "docs/design/combat/combat_rift_sovereign_patterns.md"
        ),
        "00 Cutscene Dialogues 2nd try.md": (
            "docs/design/narrative/narrative_cutscene_dialogues_v2.md"
        ),
        "00 Cutscene Dialogues by Zone.md": (
            "docs/design/narrative/narrative_zone_dialogues.md"
        ),
        "00 Cutscene Enhancements by Zone.md": (
            "docs/design/narrative/narrative_cutscene_enhancements.md"
        ),
        "00 Zone-Specific NPC Dialogue Samples.md": (
            "docs/design/narrative/narrative_npc_dialogue_samples.md"
        ),
        "00 Storyboard with Missions Training Sequences.md": (
            "docs/design/narrative/narrative_storyboard_missions.md"
        ),
        "00 Class overview by module.md": (
            "docs/technical/architecture/tech_class_overview.md"
        ),
        "00 Class stubs with type hints and docstrings.md": (
            "docs/technical/architecture/tech_class_stubs.md"
        ),
        "00 Módule Overview.md": (
            "docs/technical/architecture/tech_module_overview.md"
        ),
        "00 inheritance logic.md": (
            "docs/technical/architecture/tech_inheritance_logic.md"
        ),
        "00 Instructions Code Generation  - Godzilla.md": (
            "docs/technical/architecture/tech_code_generation_instructions.md"
        ),
        "00 Enemy Factory Interface.md": (
            "docs/technical/architecture/tech_enemy_factory_interface.md"
        ),
        "00 Kaiju Factory Interface.md": (
            "docs/technical/architecture/tech_kaiju_factory_interface.md"
        ),
        "00 Testing Implementation Guidlines.md": (
            "docs/development/testing/dev_testing_guidelines.md"
        ),
        "GitHub_Repository_Setup_Guide.md": (
            "docs/development/setup/dev_github_setup_guide.md"
        ),
        "01 Temple of Titans.png": (
            "assets/art/concept/zones/concept_zone_temple_of_titans.png"
        ),
        "02 Crystal Caverns.png": (
            "assets/art/concept/zones/concept_zone_crystal_caverns.png"
        ),
        "03 Sukos Tunnel Run.png": (
            "assets/art/concept/zones/concept_zone_sukos_tunnel_run.png"
        ),
        "04 Coastal City.png": (
            "assets/art/concept/zones/concept_zone_coastal_city.png"
        ),
        "05 Volcanic Ridge.png": (
            "assets/art/concept/zones/concept_zone_volcanic_ridge.png"
        ),
        "06 Titan Arena.png": ("assets/art/concept/zones/concept_zone_titan_arena.png"),
        "07 Sky Rift.png": ("assets/art/concept/zones/concept_zone_sky_rift.png"),
        "08 The Rift Sovereign.png": (
            "assets/art/concept/characters/" "concept_character_rift_sovereign.png"
        ),
        "Puzzle 01 Gravity Collapse.png": (
            "assets/art/concept/puzzles/concept_puzzle_gravity_collapse.png"
        ),
        "Puzzle 02 Temporal Distortion.png": (
            "assets/art/concept/puzzles/concept_puzzle_temporal_distortion.png"
        ),
        "Puzzle 03 Light Singularity.png": (
            "assets/art/concept/puzzles/concept_puzzle_light_singularity.png"
        ),
        "Puzzle 04 Void Unleashed.png": (
            "assets/art/concept/puzzles/concept_puzzle_void_unleashed.png"
        ),
        "Puzzle 05 Celestial Harmony.png": (
            "assets/art/concept/puzzles/concept_puzzle_celestial_harmony.png"
        ),
        "00 Assests data flow.png": (
            "docs/assets/diagrams/diagram_assets_data_flow.png"
        ),
        "00 Game State data flow.png": (
            "docs/assets/diagrams/diagram_game_state_flow.png"
        ),
        "00 Player Input data flow.png": (
            "docs/assets/diagrams/diagram_player_input_flow.png"
        ),
        "00 game play loop explained.png": (
            "docs/assets/diagrams/diagram_gameplay_loop.png"
        ),
        "00 spiral prgression map.png": (
            "docs/assets/diagrams/diagram_progression_map.png"
        ),
        "00 UML diagram Modules.png": ("docs/assets/diagrams/diagram_uml_modules.md"),
        "00 Game play loop diagram.md": (
            "docs/assets/diagrams/diagram_gameplay_loop_description.md"
        ),
        "activate_env.bat": "scripts/setup/activate_environment.bat",
        "activate_env.ps1": "scripts/setup/activate_environment.ps1",
        "test_pygame_setup.py": "scripts/testing/test_pygame_setup.py",
        "Godzilla.code-workspace": "kaiju_guardians.code-workspace",
    }


def _validate_environment(context: ScriptContext) -> None:
    repo_markers = (
        REPO_ROOT / "assets",
        REPO_ROOT / "docs",
        REPO_ROOT / "src",
    )
    missing = [marker for marker in repo_markers if not marker.exists()]
    if missing:
        missing_names = ", ".join(path.name for path in missing)
        raise ScriptError(
            f"Missing repository directories: {missing_names}",
            exit_code=EXIT_CODES["validate"],
        )

    context.logger.debug("Environment validation passed at %s", REPO_ROOT)


def _migrate_files(context: ScriptContext) -> None:
    migration_map = get_file_migration_map()
    migrated = 0
    skipped = 0
    errors: list[str] = []

    for source_name, target_name in migration_map.items():
        source = REPO_ROOT / source_name
        target = REPO_ROOT / target_name

        if not source.exists():
            skipped += 1
            context.logger.warning("Source missing: %s", source_name)
            continue

        if target.exists():
            skipped += 1
            context.logger.info("Target already present: %s", target_name)
            continue

        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(source), str(target))
            migrated += 1
            context.logger.debug("Migrated %s -> %s", source_name, target_name)
        except Exception as exc:  # pylint: disable=broad-except
            message = f"{source_name} -> {target_name}: {exc}"
            errors.append(message)
            context.logger.error("Failed migration for %s: %s", source_name, exc)

    context.logger.info(
        "Migration summary | migrated=%s skipped=%s errors=%s",
        migrated,
        skipped,
        len(errors),
    )

    if errors:
        raise ScriptError(
            f"Encountered {len(errors)} migration errors",
            exit_code=EXIT_CODES["migrate"],
        )


def _update_workspace(context: ScriptContext) -> None:
    old_workspace = REPO_ROOT / "Godzilla.code-workspace"
    new_workspace = REPO_ROOT / "kaiju_guardians.code-workspace"

    if not old_workspace.exists():
        context.logger.info("Legacy workspace not found; no rename required")
        return

    if new_workspace.exists():
        context.logger.info("Workspace already renamed to %s", new_workspace)
        return

    try:
        content = old_workspace.read_text(encoding="utf-8")
        new_workspace.write_text(content, encoding="utf-8")
        old_workspace.unlink()
    except Exception as exc:  # pylint: disable=broad-except
        raise ScriptError(
            "Failed to rename workspace file",
            exit_code=EXIT_CODES["workspace"],
        ) from exc

    context.logger.info("Workspace renamed to %s", new_workspace.name)


def _ensure_main_entry_point(context: ScriptContext) -> None:
    main_file = REPO_ROOT / "src/kaiju_guardians/main.py"
    if main_file.exists():
        context.logger.info("Main entry point already present at %s", main_file)
        return

    main_file.parent.mkdir(parents=True, exist_ok=True)
    template = textwrap.dedent(
        '''\
        #!/usr/bin/env python3
        """
        Kaiju Guardians: Earth's Protectors - Main Entry Point
        A cooperative action-adventure game featuring heroic kaiju.
        """

        import argparse
        import sys
        from pathlib import Path


        SRC_DIR = Path(__file__).resolve().parents[2] / "src"
        if str(SRC_DIR) not in sys.path:
            sys.path.insert(0, str(SRC_DIR))


        def build_parser() -> argparse.ArgumentParser:
            parser = argparse.ArgumentParser(
                description="Kaiju Guardians: Earth's Protectors"
            )
            parser.add_argument(
                "--debug",
                action="store_true",
                help="Enable debug mode",
            )
            parser.add_argument(
                "--windowed",
                action="store_true",
                help="Run in windowed mode",
            )
            parser.add_argument(
                "--resolution",
                default="1280x720",
                help="Screen resolution (default: 1280x720)",
            )
            return parser


        def main() -> int:
            args = build_parser().parse_args()

            print("🦖 Kaiju Guardians: Earth's Protectors")
            print("=" * 50)
            if args.debug:
                print("🐛 Debug mode enabled")
            print(f"🖥️ Resolution: {args.resolution}")
            print(f"🪟 Windowed: {args.windowed}")
            print("🎮 Initializing game systems...")
            print("🚀 Game would start here!")
            print("📝 Note: Game systems not yet implemented")
            return 0


        if __name__ == "__main__":
            try:
                sys.exit(main())
            except KeyboardInterrupt:
                print("\n👋 Game interrupted by user")
                sys.exit(0)
        '''
    )

    try:
        main_file.write_text(template, encoding="utf-8")
    except Exception as exc:  # pylint: disable=broad-except
        raise ScriptError(
            "Failed to create main entry point",
            exit_code=EXIT_CODES["entrypoint"],
        ) from exc

    context.logger.info("Main entry point created at %s", main_file)


def _build_steps() -> list[StepDefinition]:
    return [
        StepDefinition(
            step_id=STEP_IDS["validate"],
            description="Validate repository prerequisites",
            action=_validate_environment,
            failure_exit_code=EXIT_CODES["validate"],
        ),
        StepDefinition(
            step_id=STEP_IDS["migrate"],
            description="Migrate legacy files",
            action=_migrate_files,
            failure_exit_code=EXIT_CODES["migrate"],
        ),
        StepDefinition(
            step_id=STEP_IDS["workspace"],
            description="Rename workspace configuration",
            action=_update_workspace,
            failure_exit_code=EXIT_CODES["workspace"],
        ),
        StepDefinition(
            step_id=STEP_IDS["entrypoint"],
            description="Ensure Python entry point exists",
            action=_ensure_main_entry_point,
            failure_exit_code=EXIT_CODES["entrypoint"],
        ),
    ]


def main() -> int:
    parser = build_base_parser("Migrate files into the UX beta directory layout")
    parser.add_argument(
        "--skip-migration",
        action="store_true",
        help="Skip moving files and only perform workspace/entry checks",
    )
    args = parser.parse_args()

    steps = _build_steps()
    if args.skip_migration:
        steps = [step for step in steps if step.step_id != STEP_IDS["migrate"]]

    return run_script(
        script_name="scripts.setup.migrate_files",
        steps=steps,
        args=args,
    )


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""
Script to migrate and rename existing files to the new project structure.
This implements the comprehensive file organization plan.
"""

import shutil
from pathlib import Path
from typing import Dict, List, Tuple


def get_file_migration_map() -> Dict[str, str]:
    """Get the complete file migration mapping."""
    
    migration_map = {
        # Core Design Documents -> docs/design/core/
        "00 Kaiju Guardians Earths Protectors – Game Design Document.md": 
            "docs/design/core/game_design_document.md",
        "00 PROJECT_OVERVIEW.md": 
            "docs/design/core/project_overview.md",
        "00 gameplay loop explained.md": 
            "docs/design/core/gameplay_loop_design.md",
        "00 Gameplay loop ideas.md": 
            "docs/design/core/gameplay_ideas.md",
        "00 Sky Rift Game Development Checklist.md": 
            "docs/development/setup/development_checklist.md",
        
        # Character Design -> docs/design/characters/
        "00 Main Character Bios and Backstories.md": 
            "docs/design/characters/character_bios.md",
        "00 Relationships Alliances and Rivalries.md": 
            "docs/design/characters/character_relationships.md",
        "00 Signature Abilities Combat Styles and Progression.md": 
            "docs/design/characters/character_abilities_progression.md",
        "00 Synergy Bonuses and Elemental Fusions.md": 
            "docs/design/characters/character_synergy_system.md",
        "00 Upgrade Trees and Ability Unlock Paths.md": 
            "docs/design/characters/character_upgrade_trees.md",
        
        # Zone Design -> docs/design/zones/
        "00 Zone Design Drafts.md": 
            "docs/design/zones/zone_design_overview.md",
        "00 Level Map Concept.md": 
            "docs/design/zones/zone_level_map_concept.md",
        "01 Temple of Titans Zone Design.md": 
            "docs/design/zones/zone_temple_of_titans.md",
        "02 Crystal Caverns Zone Design.md": 
            "docs/design/zones/zone_crystal_caverns.md",
        "03 Sukos Tunnel Run Zone Design.md": 
            "docs/design/zones/zone_sukos_tunnel_run.md",
        "04 Coastal City Zone Design.md": 
            "docs/design/zones/zone_coastal_city.md",
        "05 Volcanic Ridge Zone Design.md": 
            "docs/design/zones/zone_volcanic_ridge.md",
        "06 Titan Arena Zone Design.md": 
            "docs/design/zones/zone_titan_arena.md",
        "07 Sky Rift Zone Design.md": 
            "docs/design/zones/zone_sky_rift.md",
        "00 Zone-Specific NPCs.md": 
            "docs/design/zones/zone_npcs.md",
        
        # Puzzle Design -> docs/design/puzzles/
        "Puzzle Mechanics Sketches.md": 
            "docs/design/puzzles/puzzle_mechanics_overview.md",
        "00 Puzzle Factory Interface.md": 
            "docs/design/puzzles/puzzle_factory_interface.md",
        "00 puzzle_interaction_flow_diagram.md": 
            "docs/design/puzzles/puzzle_interaction_flow.md",
        
        # Combat Design -> docs/design/combat/
        "00 combat_instruction_flow_diagram.md": 
            "docs/design/combat/combat_instruction_flow.md",
        "08 Boss Encounter The Rift Sovereign.md": 
            "docs/design/combat/combat_boss_encounter_rift_sovereign.md",
        "08 Final Boss Battle The Rift Sovereign.md": 
            "docs/design/combat/combat_final_boss_battle.md",
        "08 Final Strike Player Abilities and Combos.md": 
            "docs/design/combat/combat_final_strike_abilities.md",
        "08 The Rift Sovereign Attack Patterns and Animations.md": 
            "docs/design/combat/combat_rift_sovereign_patterns.md",
        
        # Narrative Design -> docs/design/narrative/
        "00 Cutscene Dialogues 2nd try.md": 
            "docs/design/narrative/narrative_cutscene_dialogues_v2.md",
        "00 Cutscene Dialogues by Zone.md": 
            "docs/design/narrative/narrative_zone_dialogues.md",
        "00 Cutscene Enhancements by Zone.md": 
            "docs/design/narrative/narrative_cutscene_enhancements.md",
        "00 Zone-Specific NPC Dialogue Samples.md": 
            "docs/design/narrative/narrative_npc_dialogue_samples.md",
        "00 Storyboard with Missions Training Sequences.md": 
            "docs/design/narrative/narrative_storyboard_missions.md",
        
        # Technical Documentation -> docs/technical/architecture/
        "00 Class overview by module.md": 
            "docs/technical/architecture/tech_class_overview.md",
        "00 Class stubs with type hints and docstrings.md": 
            "docs/technical/architecture/tech_class_stubs.md",
        "00 Módule Overview.md": 
            "docs/technical/architecture/tech_module_overview.md",
        "00 inheritance logic.md": 
            "docs/technical/architecture/tech_inheritance_logic.md",
        "00 Instructions Code Generation  - Godzilla.md": 
            "docs/technical/architecture/tech_code_generation_instructions.md",
        "00 Enemy Factory Interface.md": 
            "docs/technical/architecture/tech_enemy_factory_interface.md",
        "00 Kaiju Factory Interface.md": 
            "docs/technical/architecture/tech_kaiju_factory_interface.md",
        
        # Development Documentation -> docs/development/
        "00 Testing Implementation Guidlines.md": 
            "docs/development/testing/dev_testing_guidelines.md",
        "GitHub_Repository_Setup_Guide.md": 
            "docs/development/setup/dev_github_setup_guide.md",
        
        # Concept Art -> assets/art/concept/
        "01 Temple of Titans.png": 
            "assets/art/concept/zones/concept_zone_temple_of_titans.png",
        "02 Crystal Caverns.png": 
            "assets/art/concept/zones/concept_zone_crystal_caverns.png",
        "03 Sukos Tunnel Run.png": 
            "assets/art/concept/zones/concept_zone_sukos_tunnel_run.png",
        "04 Coastal City.png": 
            "assets/art/concept/zones/concept_zone_coastal_city.png",
        "05 Volcanic Ridge.png": 
            "assets/art/concept/zones/concept_zone_volcanic_ridge.png",
        "06 Titan Arena.png": 
            "assets/art/concept/zones/concept_zone_titan_arena.png",
        "07 Sky Rift.png": 
            "assets/art/concept/zones/concept_zone_sky_rift.png",
        "08 The Rift Sovereign.png": 
            "assets/art/concept/characters/concept_character_rift_sovereign.png",
        
        # Puzzle Diagrams -> assets/art/concept/puzzles/
        "Puzzle 01 Gravity Collapse.png": 
            "assets/art/concept/puzzles/concept_puzzle_gravity_collapse.png",
        "Puzzle 02 Temporal Distortion.png": 
            "assets/art/concept/puzzles/concept_puzzle_temporal_distortion.png",
        "Puzzle 03 Light Singularity.png": 
            "assets/art/concept/puzzles/concept_puzzle_light_singularity.png",
        "Puzzle 04 Void Unleashed.png": 
            "assets/art/concept/puzzles/concept_puzzle_void_unleashed.png",
        "Puzzle 05 Celestial Harmony.png": 
            "assets/art/concept/puzzles/concept_puzzle_celestial_harmony.png",
        
        # Technical Diagrams -> docs/assets/diagrams/
        "00 Assests data flow.png": 
            "docs/assets/diagrams/diagram_assets_data_flow.png",
        "00 Game State data flow.png": 
            "docs/assets/diagrams/diagram_game_state_flow.png",
        "00 Player Input data flow.png": 
            "docs/assets/diagrams/diagram_player_input_flow.png",
        "00 game play loop explained.png": 
            "docs/assets/diagrams/diagram_gameplay_loop.png",
        "00 spiral prgression map.png": 
            "docs/assets/diagrams/diagram_progression_map.png",
        "00 UML diagram Modules.png": 
            "docs/assets/diagrams/diagram_uml_modules.png",
        "00 Game play loop diagram.md": 
            "docs/assets/diagrams/diagram_gameplay_loop_description.md",
        
        # Development Scripts -> scripts/
        "activate_env.bat": 
            "scripts/setup/activate_environment.bat",
        "activate_env.ps1": 
            "scripts/setup/activate_environment.ps1",
        "test_pygame_setup.py": 
            "scripts/testing/test_pygame_setup.py",
        
        # Configuration Files (rename)
        "Godzilla.code-workspace": 
            "kaiju_guardians.code-workspace",
    }
    
    return migration_map


def migrate_files() -> Tuple[int, int, List[str]]:
    """Migrate files according to the migration map."""
    
    migration_map = get_file_migration_map()
    migrated_count = 0
    skipped_count = 0
    errors = []
    
    print("📦 Starting file migration...")
    
    for source_path, target_path in migration_map.items():
        source = Path(source_path)
        target = Path(target_path)
        
        # Check if source file exists
        if not source.exists():
            print(f"  ⚠️ Source not found: {source_path}")
            skipped_count += 1
            continue
        
        # Check if target already exists
        if target.exists():
            print(f"  ⚠️ Target exists: {target_path}")
            skipped_count += 1
            continue
        
        try:
            # Ensure target directory exists
            target.parent.mkdir(parents=True, exist_ok=True)
            
            # Move the file
            shutil.move(str(source), str(target))
            print(f"  ✅ Moved: {source_path} -> {target_path}")
            migrated_count += 1
            
        except Exception as e:
            error_msg = f"Failed to move {source_path}: {e}"
            errors.append(error_msg)
            print(f"  ❌ {error_msg}")
    
    return migrated_count, skipped_count, errors


def update_workspace_file():
    """Update the workspace file name and configuration."""
    
    old_workspace = Path("Godzilla.code-workspace")
    new_workspace = Path("kaiju_guardians.code-workspace")
    
    if old_workspace.exists() and not new_workspace.exists():
        try:
            # Read the old workspace content
            content = old_workspace.read_text()
            
            # Update any paths in the content if needed
            # (The content should already be updated from our architecture phase)
            
            # Write to new location
            new_workspace.write_text(content)
            
            # Remove old file
            old_workspace.unlink()
            
            print(f"  ✅ Renamed workspace: {old_workspace} -> {new_workspace}")
            return True
            
        except Exception as e:
            print(f"  ❌ Failed to rename workspace: {e}")
            return False
    else:
        print(f"  ⏭️ Workspace already renamed or doesn't exist")
        return True


def create_main_entry_point():
    """Create the main entry point for the game."""
    
    main_file = Path("src/kaiju_guardians/main.py")
    
    if not main_file.exists():
        content = '''#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Main Entry Point
A cooperative action-adventure game featuring heroic kaiju.
"""

import sys
import argparse
from pathlib import Path

# Add src to path for development
src_path = Path(__file__).parent.parent.parent / "src"
sys.path.insert(0, str(src_path))


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Kaiju Guardians: Earth's Protectors"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug mode"
    )
    parser.add_argument(
        "--windowed",
        action="store_true", 
        help="Run in windowed mode"
    )
    parser.add_argument(
        "--resolution",
        default="1280x720",
        help="Screen resolution (default: 1280x720)"
    )
    
    return parser.parse_args()


def main():
    """Main entry point for the game."""
    args = parse_arguments()
    
    print("🦖 Kaiju Guardians: Earth's Protectors")
    print("=" * 50)
    
    if args.debug:
        print("🐛 Debug mode enabled")
    
    print(f"🖥️ Resolution: {args.resolution}")
    print(f"🪟 Windowed: {args.windowed}")
    
    try:
        # Import game systems (will be implemented later)
        # from kaiju_guardians.core import GameLoop
        # from kaiju_guardians.core import StateManager
        
        print("🎮 Initializing game systems...")
        
        # TODO: Initialize pygame
        # TODO: Initialize game systems
        # TODO: Start main game loop
        
        print("🚀 Game would start here!")
        print("📝 Note: Game systems not yet implemented")
        
        return 0
        
    except KeyboardInterrupt:
        print("\n👋 Game interrupted by user")
        return 0
    except Exception as e:
        print(f"\n❌ Game crashed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
'''
        
        main_file.write_text(content)
        print(f"  ✅ Created main entry point: {main_file}")
        return True
    else:
        print(f"  ⏭️ Main entry point already exists: {main_file}")
        return True


def main():
    """Main execution function."""
    print("🚀 Kaiju Guardians File Migration")
    print("=" * 60)
    
    try:
        # Migrate files
        migrated, skipped, errors = migrate_files()
        
        # Update workspace file
        workspace_updated = update_workspace_file()
        
        # Create main entry point
        main_created = create_main_entry_point()
        
        print("\n" + "=" * 60)
        print("📊 MIGRATION SUMMARY")
        print("=" * 60)
        print(f"✅ Files migrated: {migrated}")
        print(f"⏭️ Files skipped: {skipped}")
        print(f"❌ Errors: {len(errors)}")
        
        if errors:
            print("\n❌ ERRORS:")
            for error in errors:
                print(f"  • {error}")
        
        if migrated > 0 or workspace_updated or main_created:
            print("\n🎉 File migration completed successfully!")
            print("📝 Next steps:")
            print("  1. Review migrated files in their new locations")
            print("  2. Update any remaining file references")
            print("  3. Run validation scripts")
        else:
            print("\n⚠️ No files were migrated. Check if migration was already done.")
        
        return len(errors) == 0
        
    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
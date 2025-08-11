#!/usr/bin/env python3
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
    parser = argparse.ArgumentParser(description="Kaiju Guardians: Earth's Protectors")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    parser.add_argument("--windowed", action="store_true", help="Run in windowed mode")
    parser.add_argument(
        "--resolution", default="1280x720", help="Screen resolution (default: 1280x720)"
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
        print("📁 Project structure has been successfully reorganized!")

        return 0

    except KeyboardInterrupt:
        print("\n👋 Game interrupted by user")
        return 0
    except Exception as e:
        print(f"\n❌ Game crashed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())

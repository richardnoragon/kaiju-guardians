#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Main Entry Point
A cooperative action-adventure game featuring heroic kaiju.
"""

import argparse
import logging
import sys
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
        "--legacy", action="store_true", help="Launch the previous game framework"
    )
    parser.add_argument(
        "--resolution", default="1280x720", help="Screen resolution (default: 1280x720)"
    )

    return parser.parse_args()


def main():
    """Main entry point for the game."""
    args = parse_arguments()

    # Configure logging
    log_level = logging.DEBUG if args.debug else logging.INFO
    logging.basicConfig(
        level=log_level, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    print("[*] Kaiju Guardians: Earth's Protectors")
    print("=" * 50)

    if args.debug:
        print("[DEBUG] Debug mode enabled")

    # Parse resolution
    try:
        width, height = map(int, args.resolution.split("x"))
        if width < 320 or height < 240:
            raise ValueError("Resolution is too small")
        resolution = (width, height)
    except ValueError:
        print(f"[ERROR] Invalid resolution format: {args.resolution}")
        print("   Use format: WIDTHxHEIGHT (e.g., 1280x720)")
        return 1

    print(f"[*] Resolution: {resolution[0]}x{resolution[1]}")
    print(f"[*] Windowed: {args.windowed}")

    try:
        if not args.legacy:
            from kaiju_guardians.gameplay.first_playable import run

            return run(resolution)

        from kaiju_guardians.core.gameloop.game_application import GameApplication

        print("[*] Initializing game systems...")

        # Create and initialize game application
        app = GameApplication(
            title="Kaiju Guardians: Earth's Protectors",
            resolution=resolution,
            target_fps=60,
            enable_vsync=True,
            fullscreen=not args.windowed,
        )

        # Initialize all game systems
        app.initialize()

        print("[*] Starting game...")

        # Run the game (blocking call)
        app.run()

        # Clean shutdown
        app.shutdown()

        print("[*] Thanks for playing!")
        return 0

    except KeyboardInterrupt:
        print("\n[*] Game interrupted by user")
        return 0
    except Exception as e:
        print(f"\n[ERROR] Game crashed: {e}")
        if args.debug:
            import traceback

            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

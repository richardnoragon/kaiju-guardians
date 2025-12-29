#!/usr/bin/env python3
"""
SVG to PNG Export Script for Kaiju Guardians Icon Library

This script converts all SVG icons to PNG format at multiple densities
and with color variants for game-ready assets.

Usage:
    python export_icons_png.py [--category CATEGORY] [--size SIZE] [--color COLOR]

Requirements:
    - cairosvg (pip install cairosvg)
    - Pillow (pip install Pillow)
"""

import argparse
import os
import re
import sys
from pathlib import Path

try:
    import cairosvg

    HAS_CAIROSVG = True
except ImportError:
    HAS_CAIROSVG = False
    print("Warning: cairosvg not installed. Install with: pip install cairosvg")

try:
    from PIL import Image

    HAS_PIL = True
except ImportError:
    HAS_PIL = False
    print("Warning: Pillow not installed. Install with: pip install Pillow")


# Configuration
ICON_BASE_DIR = Path(__file__).parent.parent.parent / "assets" / "art" / "ui" / "icons"
CATEGORIES = ["navigation", "actions", "status", "game", "characters", "items", "misc"]

# Export sizes (base size * density multiplier)
BASE_SIZES = [12, 16, 24, 32, 48, 64, 128]
DENSITIES = {"1x": 1, "2x": 2, "4x": 4}

# Color variants
COLOR_VARIANTS = {
    "default": "#FFFFFF",
    "light": "#101820",
    "disabled": "#B8C4D0",
    "high_contrast": "#FFD700",
}


def recolor_svg(svg_content: str, new_color: str) -> str:
    """Replace stroke color in SVG content with new color."""
    # Replace stroke="#FFFFFF" or stroke='#FFFFFF' with new color
    recolored = re.sub(
        r'stroke=["\']#[A-Fa-f0-9]{6}["\']', f'stroke="{new_color}"', svg_content
    )
    return recolored


def export_svg_to_png(
    svg_path: Path, output_path: Path, size: int, color: str = None
) -> bool:
    """Export an SVG file to PNG at specified size."""
    if not HAS_CAIROSVG:
        print(f"Skipping {svg_path}: cairosvg not available")
        return False

    try:
        # Read SVG content
        with open(svg_path, "r", encoding="utf-8") as f:
            svg_content = f.read()

        # Apply color variant if specified
        if color and color != "#FFFFFF":
            svg_content = recolor_svg(svg_content, color)

        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Convert to PNG
        cairosvg.svg2png(
            bytestring=svg_content.encode("utf-8"),
            write_to=str(output_path),
            output_width=size,
            output_height=size,
        )

        return True

    except Exception as e:
        print(f"Error exporting {svg_path}: {e}")
        return False


def export_category(
    category: str, sizes: list = None, densities: dict = None, colors: dict = None
) -> dict:
    """Export all icons in a category to PNG."""
    if sizes is None:
        sizes = BASE_SIZES
    if densities is None:
        densities = DENSITIES
    if colors is None:
        colors = {"default": "#FFFFFF"}

    svg_dir = ICON_BASE_DIR / category / "svg"
    results = {
        "category": category,
        "processed": 0,
        "exported": 0,
        "failed": 0,
        "files": [],
    }

    if not svg_dir.exists():
        print(f"Warning: SVG directory not found: {svg_dir}")
        return results

    svg_files = list(svg_dir.glob("*.svg"))
    print(f"\nExporting {len(svg_files)} icons from {category}...")

    for svg_file in svg_files:
        results["processed"] += 1
        icon_name = svg_file.stem

        for color_name, color_value in colors.items():
            for size in sizes:
                for density_name, density_mult in densities.items():
                    # Calculate actual pixel size
                    actual_size = size * density_mult

                    # Build output path
                    if color_name == "default":
                        output_dir = (
                            ICON_BASE_DIR
                            / category
                            / "png"
                            / density_name
                            / f"{size}px"
                        )
                    else:
                        output_dir = (
                            ICON_BASE_DIR
                            / category
                            / "png"
                            / color_name
                            / density_name
                            / f"{size}px"
                        )

                    output_file = output_dir / f"{icon_name}.png"

                    if export_svg_to_png(
                        svg_file, output_file, actual_size, color_value
                    ):
                        results["exported"] += 1
                        results["files"].append(str(output_file))
                    else:
                        results["failed"] += 1

    return results


def export_all(
    categories: list = None,
    sizes: list = None,
    densities: dict = None,
    colors: dict = None,
) -> dict:
    """Export all icons from all categories."""
    if categories is None:
        categories = CATEGORIES

    total_results = {
        "categories_processed": 0,
        "total_processed": 0,
        "total_exported": 0,
        "total_failed": 0,
        "by_category": {},
    }

    for category in categories:
        results = export_category(category, sizes, densities, colors)
        total_results["categories_processed"] += 1
        total_results["total_processed"] += results["processed"]
        total_results["total_exported"] += results["exported"]
        total_results["total_failed"] += results["failed"]
        total_results["by_category"][category] = results

    return total_results


def main():
    """Main entry point for CLI."""
    parser = argparse.ArgumentParser(
        description="Export SVG icons to PNG at multiple sizes and densities"
    )
    parser.add_argument(
        "--category",
        "-c",
        choices=CATEGORIES + ["all"],
        default="all",
        help="Category to export (default: all)",
    )
    parser.add_argument(
        "--size",
        "-s",
        type=int,
        choices=BASE_SIZES,
        help="Specific size to export (default: all sizes)",
    )
    parser.add_argument(
        "--density",
        "-d",
        choices=list(DENSITIES.keys()),
        help="Specific density to export (default: all densities)",
    )
    parser.add_argument(
        "--color",
        choices=list(COLOR_VARIANTS.keys()),
        help="Specific color variant to export (default: all colors)",
    )
    parser.add_argument(
        "--default-only",
        action="store_true",
        help="Export only default color (skip variants)",
    )

    args = parser.parse_args()

    # Check dependencies
    if not HAS_CAIROSVG:
        print("Error: cairosvg is required for PNG export.")
        print("Install with: pip install cairosvg")
        sys.exit(1)

    # Build export configuration
    categories = CATEGORIES if args.category == "all" else [args.category]
    sizes = BASE_SIZES if args.size is None else [args.size]
    densities = (
        DENSITIES if args.density is None else {args.density: DENSITIES[args.density]}
    )

    if args.default_only:
        colors = {"default": "#FFFFFF"}
    elif args.color:
        colors = {args.color: COLOR_VARIANTS[args.color]}
    else:
        colors = COLOR_VARIANTS

    print("=" * 60)
    print("Kaiju Guardians Icon Library - PNG Export")
    print("=" * 60)
    print(f"Categories: {', '.join(categories)}")
    print(f"Sizes: {sizes}")
    print(f"Densities: {list(densities.keys())}")
    print(f"Colors: {list(colors.keys())}")
    print("=" * 60)

    # Run export
    results = export_all(categories, sizes, densities, colors)

    # Print summary
    print("\n" + "=" * 60)
    print("Export Summary")
    print("=" * 60)
    print(f"Categories processed: {results['categories_processed']}")
    print(f"SVG files processed: {results['total_processed']}")
    print(f"PNG files exported: {results['total_exported']}")
    print(f"Failed exports: {results['total_failed']}")

    if results["total_failed"] > 0:
        sys.exit(1)

    print("\nExport complete!")
    return 0


if __name__ == "__main__":
    sys.exit(main())

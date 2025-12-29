#!/usr/bin/env python3
"""
Update Icon Manifest Status Script

This script scans the icon directories and updates the manifest JSON
with the current status of all icons based on existing SVG files.

Usage:
    python update_icon_manifest.py
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path


def get_icon_base_dir():
    """Get the icon base directory."""
    script_dir = Path(__file__).parent
    return script_dir.parent / "assets" / "art" / "ui" / "icons"


def count_svg_files(category_dir: Path) -> dict:
    """Count SVG files in a category directory."""
    svg_dir = category_dir / "svg"
    if not svg_dir.exists():
        return {"count": 0, "files": []}

    svg_files = list(svg_dir.glob("*.svg"))
    return {"count": len(svg_files), "files": [f.stem for f in svg_files]}


def update_manifest():
    """Update the manifest with current file status."""
    icon_dir = get_icon_base_dir()
    manifest_path = icon_dir / "icon_manifest.json"

    if not manifest_path.exists():
        print(f"Error: Manifest not found at {manifest_path}")
        return False

    # Load manifest
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    total_icons = 0
    total_completed = 0

    # Update each category
    for cat_name, cat_data in manifest.get("categories", {}).items():
        cat_dir = icon_dir / cat_data.get("directory", cat_name)
        svg_info = count_svg_files(cat_dir)

        # Update completed count
        cat_data["completed_count"] = svg_info["count"]
        total_icons += cat_data.get("icon_count", 0)
        total_completed += svg_info["count"]

        # Update individual icon status
        for icon in cat_data.get("icons", []):
            filename = icon.get("filename", "")
            if filename in svg_info["files"]:
                icon["status"] = "placeholder_complete"
            else:
                icon["status"] = "not_started"

    # Update top-level stats
    manifest["last_updated"] = datetime.now(timezone.utc).isoformat()
    manifest["completion_percentage"] = round(
        (total_completed / total_icons * 100) if total_icons > 0 else 0, 1
    )
    manifest["status"] = "placeholder_phase"

    # Write updated manifest
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    # Print summary
    print("=" * 60)
    print("Icon Manifest Update Summary")
    print("=" * 60)
    print(f"Total icons defined: {total_icons}")
    print(f"SVG placeholders created: {total_completed}")
    print(f"Completion: {manifest['completion_percentage']}%")
    print()

    print("By Category:")
    for cat_name, cat_data in manifest.get("categories", {}).items():
        icon_count = cat_data.get("icon_count", 0)
        completed = cat_data.get("completed_count", 0)
        pct = (completed / icon_count * 100) if icon_count > 0 else 0
        print(f"  {cat_name}: {completed}/{icon_count} ({pct:.0f}%)")

    print()
    print(f"Manifest updated: {manifest_path}")
    return True


if __name__ == "__main__":
    update_manifest()

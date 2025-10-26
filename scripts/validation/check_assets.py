#!/usr/bin/env python3
"""
Validate asset organization and naming conventions.
"""

import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Set


class AssetValidator:
    """Validates asset organization and naming."""

    VALID_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".svg"}
    VALID_AUDIO_EXTENSIONS = {".wav", ".ogg", ".mp3", ".flac", ".aiff"}
    VALID_DATA_EXTENSIONS = {".json", ".yaml", ".yml", ".xml", ".csv"}

    NAMING_PATTERNS = {
        "concept": r"^concept_[a-z]+_[a-z_]+\.(png|jpg|jpeg)$",
        "sprite": r"^sprite_[a-z]+_[a-z_]+_[a-z0-9]+\.(png|gif)$",
        "background": r"^bg_[a-z]+_[a-z_]+\.(png|jpg|jpeg)$",
        "ui": r"^ui_[a-z]+_[a-z_]+\.(png|svg)$",
        "music": r"^music_[a-z]+_[a-z_]+\.(ogg|mp3)$",
        "sfx": r"^sfx_[a-z]+_[a-z_]+\.(wav|ogg)$",
        "data": r"^[a-z_]+\.(json|yaml|yml)$",
    }

    def __init__(self, project_root: Path = None):
        self.project_root = project_root or Path.cwd()
        self.assets_path = self.project_root / "assets"
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def validate_asset_structure(self) -> bool:
        """Validate asset directory structure."""
        print("[assets] Validating asset structure...")

        if not self.assets_path.exists():
            self.errors.append("Assets directory does not exist")
            return False

        required_subdirs = [
            "art/concept",
            "art/sprites",
            "art/backgrounds",
            "art/ui",
            "audio/music",
            "audio/sfx",
            "data",
        ]

        for subdir in required_subdirs:
            path = self.assets_path / subdir
            if not path.exists():
                self.errors.append(f"Missing asset directory: assets/{subdir}")

        return len(self.errors) == 0

    def validate_asset_naming(self) -> bool:
        """Validate asset naming conventions."""
        print("[assets] Validating asset naming...")

        for root, dirs, files in os.walk(self.assets_path):
            root_path = Path(root)
            category = self._get_asset_category(root_path)

            for file in files:
                if file.startswith("."):
                    continue

                file_path = root_path / file
                relative_path = file_path.relative_to(self.assets_path)

                if file == "README.md":
                    continue

                # Check file extension
                if not self._validate_file_extension(file, category):
                    self.warnings.append(f"Unexpected file type: {relative_path}")

                # Check naming pattern
                if category in self.NAMING_PATTERNS:
                    pattern = self.NAMING_PATTERNS[category]
                    if not re.match(pattern, file):
                        self.warnings.append(
                            f"Naming convention issue: {relative_path}"
                        )

        return True

    def validate_asset_sizes(self) -> bool:
        """Validate asset file sizes."""
        print("[assets] Validating asset sizes...")

        size_limits = {
            "image": 5 * 1024 * 1024,  # 5MB
            "audio": 10 * 1024 * 1024,  # 10MB
            "data": 1 * 1024 * 1024,  # 1MB
        }

        for root, dirs, files in os.walk(self.assets_path):
            for file in files:
                file_path = Path(root) / file
                file_size = file_path.stat().st_size

                file_type = self._get_file_type(file)
                if file == "README.md":
                    continue
                if file_type in size_limits:
                    if file_size > size_limits[file_type]:
                        relative_path = file_path.relative_to(self.assets_path)
                        size_mb = file_size / (1024 * 1024)
                        self.warnings.append(
                            f"Large file ({size_mb:.1f}MB): {relative_path}"
                        )

        return True

    def _get_asset_category(self, path: Path) -> str:
        """Determine asset category from path."""
        parts = path.relative_to(self.assets_path).parts

        if "concept" in parts:
            return "concept"
        elif "sprites" in parts:
            return "sprite"
        elif "backgrounds" in parts:
            return "background"
        elif "ui" in parts:
            return "ui"
        elif "music" in parts:
            return "music"
        elif "sfx" in parts:
            return "sfx"
        elif "data" in parts:
            return "data"
        else:
            return "unknown"

    def _validate_file_extension(self, filename: str, category: str) -> bool:
        """Validate file extension for category."""
        ext = Path(filename).suffix.lower()

        if category in ["concept", "sprite", "background", "ui"]:
            return ext in self.VALID_IMAGE_EXTENSIONS
        elif category in ["music", "sfx"]:
            return ext in self.VALID_AUDIO_EXTENSIONS
        elif category == "data":
            return ext in self.VALID_DATA_EXTENSIONS
        else:
            return True  # Unknown category, allow any extension

    def _get_file_type(self, filename: str) -> str:
        """Get file type category."""
        ext = Path(filename).suffix.lower()

        if ext in self.VALID_IMAGE_EXTENSIONS:
            return "image"
        elif ext in self.VALID_AUDIO_EXTENSIONS:
            return "audio"
        elif ext in self.VALID_DATA_EXTENSIONS:
            return "data"
        else:
            return "other"

    def run_validation(self) -> bool:
        """Run complete asset validation."""
        print("[assets] Starting asset validation...\n")

        success = True
        success &= self.validate_asset_structure()
        success &= self.validate_asset_naming()
        success &= self.validate_asset_sizes()

        self.print_results()
        return success

    def print_results(self) -> None:
        """Print validation results."""
        print("\n" + "=" * 60)
        print("ASSET VALIDATION RESULTS")
        print("=" * 60)

        if self.errors:
            print(f"\nERRORS ({len(self.errors)}):")
            for error in self.errors:
                print(f"  - {error}")

        if self.warnings:
            print(f"\nWARNINGS ({len(self.warnings)}):")
            for warning in self.warnings:
                print(f"  - {warning}")

        if not self.errors and not self.warnings:
            print("\nOK: All asset validations passed.")
        elif not self.errors:
            print(
                "\nOK: Asset validation passed with "
                f"{len(self.warnings)} warning(s)."
            )
        else:
            print(
                "\nFAIL: Asset validation failed with " f"{len(self.errors)} error(s)."
            )


if __name__ == "__main__":
    validator = AssetValidator()
    success = validator.run_validation()
    sys.exit(0 if success else 1)

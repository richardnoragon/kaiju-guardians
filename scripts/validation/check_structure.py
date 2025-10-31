#!/usr/bin/env python3
"""
Validate the project structure against the defined standards.
"""

import os
import sys
from pathlib import Path
from typing import Dict, List, Set


class StructureValidator:
    """Validates project directory structure."""

    REQUIRED_DIRECTORIES = {
        "docs": [
            "design/core",
            "design/characters",
            "design/zones",
            "design/puzzles",
            "design/combat",
            "design/narrative",
            "technical/architecture",
            "technical/api",
            "technical/deployment",
            "development/setup",
            "development/testing",
            "development/contributing",
            "assets/diagrams",
            "assets/screenshots",
            "assets/flowcharts",
        ],
        "assets": [
            "art/concept/characters",
            "art/concept/zones",
            "art/concept/puzzles",
            "art/sprites/characters",
            "art/backgrounds/zones",
            "art/ui/hud",
            "audio/music/zones",
            "audio/sfx/characters",
            "data/zones",
            "data/characters",
            "data/localization/en",
        ],
        "src/kaiju_guardians": [
            "core",
            "characters/abilities",
            "gameplay/puzzles",
            "gameplay/combat/enemies",
            "multiplayer/protocols",
            "ui/menus",
            "graphics/effects",
            "audio/effects",
            "utils",
        ],
        "tests": [
            "unit/core",
            "unit/characters",
            "integration/gameplay",
            "e2e",
            "fixtures",
            "utils",
        ],
        "tools": ["build", "deployment", "asset_pipeline", "dev_utils"],
        "scripts": ["setup", "testing", "build", "validation"],
        "config": [
            "environments/development",
            "environments/production",
            "game",
            "build",
        ],
    }

    REQUIRED_FILES = [
        "pyproject.toml",
        "README.md",
        "LICENSE",
        "CONTRIBUTING.md",
        ".gitignore",
        ".pre-commit-config.yaml",
        "Makefile",
        "src/kaiju_guardians/__init__.py",
        "src/kaiju_guardians/main.py",
    ]

    def __init__(self, project_root: Path = None):
        self.project_root = project_root or Path.cwd()
        self.errors: List[str] = []
        self.warnings: List[str] = []

    @staticmethod
    def _should_skip_naming(
        relative_path: Path, naming_roots: Set[str], skip_dirs: Set[str]
    ) -> bool:
        """Return True if the naming check should skip this path."""

        if not relative_path.parts:
            return True

        if relative_path.parts[0] not in naming_roots:
            return True

        if any(skip in relative_path.parts for skip in skip_dirs):
            return True

        return False

    def validate_directories(self) -> bool:
        """Validate that all required directories exist."""
        print("[structure] Validating directory layout...")

        for base_dir, subdirs in self.REQUIRED_DIRECTORIES.items():
            base_path = self.project_root / base_dir

            if not base_path.exists():
                self.errors.append(f"Missing base directory: {base_dir}")
                continue

            for subdir in subdirs:
                subdir_path = base_path / subdir
                if not subdir_path.exists():
                    self.errors.append(f"Missing directory: {base_dir}/{subdir}")
                elif not (subdir_path / "README.md").exists():
                    self.warnings.append(f"Missing README.md in: {base_dir}/{subdir}")

        return len(self.errors) == 0

    def validate_files(self) -> bool:
        """Validate that all required files exist."""
        print("[structure] Validating required files...")

        for file_path in self.REQUIRED_FILES:
            full_path = self.project_root / file_path
            if not full_path.exists():
                self.errors.append(f"Missing required file: {file_path}")

        return len(self.errors) == 0

    def validate_python_packages(self) -> bool:
        """Validate Python package structure."""
        print("[structure] Validating Python packages...")

        src_path = self.project_root / "src" / "kaiju_guardians"

        for root, dirs, files in os.walk(src_path):
            root_path = Path(root)

            # Skip __pycache__ directories
            if "__pycache__" in root_path.parts:
                continue

            # Check for __init__.py in Python packages
            if any(f.endswith(".py") for f in files):
                init_file = root_path / "__init__.py"
                if not init_file.exists():
                    relative_path = root_path.relative_to(self.project_root)
                    self.errors.append(f"Missing __init__.py in: {relative_path}")

        return len(self.errors) == 0

    def validate_naming_conventions(self) -> bool:
        """Validate naming conventions."""
        print("[structure] Validating naming conventions...")

        # Check for files with invalid naming
        invalid_patterns = [
            r".*\s.*",  # Files with spaces
            r".*[A-Z].*\.py$",  # Python files with uppercase
            r"^\d+\s.*",  # Files starting with numbers and spaces
        ]

        import re

        naming_roots = {"src", "tests", "scripts", "tools"}
        skip_dirs = {".git", "__pycache__", ".pytest_cache"}

        for root, dirs, files in os.walk(self.project_root):
            for file in files:
                file_path = Path(root) / file
                relative_path = file_path.relative_to(self.project_root)

                if self._should_skip_naming(relative_path, naming_roots, skip_dirs):
                    continue

                for pattern in invalid_patterns:
                    if re.match(pattern, file):
                        self.warnings.append(
                            f"Naming convention issue: {relative_path}"
                        )

        return True  # Warnings don't fail validation

    def run_validation(self) -> bool:
        """Run complete validation suite."""
        print("[structure] Starting project structure validation...\n")

        success = True
        success &= self.validate_directories()
        success &= self.validate_files()
        success &= self.validate_python_packages()
        success &= self.validate_naming_conventions()

        self.print_results()
        return success

    def print_results(self) -> None:
        """Print validation results."""
        print("\n" + "=" * 60)
        print("VALIDATION RESULTS")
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
            print("\nOK: All validations passed. Structure looks good.")
        elif not self.errors:
            print(
                "\nOK: Structure validation passed with "
                f"{len(self.warnings)} warning(s)."
            )
        else:
            print(
                "\nFAIL: Structure validation failed with "
                f"{len(self.errors)} error(s)."
            )


if __name__ == "__main__":
    validator = StructureValidator()
    success = validator.run_validation()
    sys.exit(0 if success else 1)

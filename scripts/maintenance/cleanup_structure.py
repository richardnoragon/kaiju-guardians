#!/usr/bin/env python3
"""
Automated cleanup of project structure issues.
"""

import os
import shutil
from pathlib import Path
from typing import List, Dict


class StructureCleanup:
    """Automated cleanup of structure issues."""

    def __init__(self, project_root: Path = None):
        self.project_root = project_root or Path.cwd()
        self.cleanup_log = []

    def cleanup_temp_files(self) -> int:
        """Remove temporary files and directories."""
        temp_patterns = [
            "**/*.tmp",
            "**/*.temp",
            "**/temp_*",
            "**/__pycache__",
            "**/.pytest_cache",
            "**/*.pyc",
        ]

        removed_count = 0

        for pattern in temp_patterns:
            for path in self.project_root.glob(pattern):
                try:
                    if path.is_file():
                        path.unlink()
                        self.cleanup_log.append(f"Removed file: {path}")
                        removed_count += 1
                    elif path.is_dir():
                        shutil.rmtree(path)
                        self.cleanup_log.append(f"Removed directory: {path}")
                        removed_count += 1
                except Exception as e:
                    self.cleanup_log.append(f"Failed to remove {path}: {e}")

        return removed_count

    def fix_empty_directories(self) -> int:
        """Remove empty directories or add README files."""
        fixed_count = 0

        for root, dirs, files in os.walk(self.project_root, topdown=False):
            root_path = Path(root)

            # Skip root and hidden directories
            if root_path == self.project_root or any(
                part.startswith(".") for part in root_path.parts
            ):
                continue

            # If directory is empty, add README
            if not dirs and not files:
                readme_path = root_path / "README.md"
                readme_content = f"""# {root_path.name.replace('_', ' ').title()}

This directory is part of the Kaiju Guardians project structure.

## Purpose
Add description of this directory's purpose here.

## Contents
This directory is currently empty. Add files as needed.
"""
                readme_path.write_text(readme_content)
                self.cleanup_log.append(f"Added README to empty directory: {root_path}")
                fixed_count += 1

        return fixed_count

    def organize_misplaced_files(self) -> int:
        """Move misplaced files to correct locations."""
        moved_count = 0

        # Define file type mappings
        file_mappings = {
            ".png": "assets/art/concept",
            ".jpg": "assets/art/concept",
            ".wav": "assets/audio/sfx",
            ".ogg": "assets/audio/music",
            ".json": "assets/data",
            ".md": "docs",
        }

        # Check root directory for misplaced files
        for file_path in self.project_root.iterdir():
            if (
                file_path.is_file()
                and file_path.suffix in file_mappings
                and file_path.name not in ["README.md", "CONTRIBUTING.md"]
            ):

                target_dir = self.project_root / file_mappings[file_path.suffix]
                target_dir.mkdir(parents=True, exist_ok=True)

                target_path = target_dir / file_path.name
                if not target_path.exists():
                    shutil.move(str(file_path), str(target_path))
                    self.cleanup_log.append(f"Moved {file_path.name} to {target_dir}")
                    moved_count += 1

        return moved_count

    def run_full_cleanup(self) -> Dict[str, int]:
        """Run complete cleanup process."""
        print("🧹 Starting structure cleanup...")

        results = {
            "temp_files_removed": self.cleanup_temp_files(),
            "empty_dirs_fixed": self.fix_empty_directories(),
            "files_moved": self.organize_misplaced_files(),
        }

        print(f"✅ Cleanup completed:")
        print(f"  • Temp files removed: {results['temp_files_removed']}")
        print(f"  • Empty directories fixed: {results['empty_dirs_fixed']}")
        print(f"  • Files moved: {results['files_moved']}")

        # Save cleanup log
        log_file = self.project_root / "reports" / "cleanup_log.txt"
        log_file.parent.mkdir(parents=True, exist_ok=True)
        log_file.write_text("\n".join(self.cleanup_log))

        return results


if __name__ == "__main__":
    cleanup = StructureCleanup()
    cleanup.run_full_cleanup()

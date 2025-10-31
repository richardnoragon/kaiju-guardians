"""
Save file version management and migration system.
"""

import re
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class SaveMigrator(ABC):
    """Base class for save file version migrators."""

    @abstractmethod
    def get_source_version(self) -> str:
        """Get the source version this migrator handles."""
        pass

    @abstractmethod
    def get_target_version(self) -> str:
        """Get the target version this migrator produces."""
        pass

    @abstractmethod
    def migrate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Migrate save data from source to target version.

        Args:
            data: Save data in source version format

        Returns:
            Migrated save data in target version format
        """
        pass

    @abstractmethod
    def can_migrate(self, data: Dict[str, Any]) -> bool:
        """Check if this migrator can handle the given data."""
        pass


class Version:
    """Semantic version parser and comparator."""

    def __init__(self, version_string: str):
        """
        Initialize version from string.

        Args:
            version_string: Version in format "major.minor.patch"
        """
        match = re.match(r"^(\d+)\.(\d+)\.(\d+)(?:-(.+))?$", version_string)
        if not match:
            raise ValueError(f"Invalid version string: {version_string}")

        self.major = int(match.group(1))
        self.minor = int(match.group(2))
        self.patch = int(match.group(3))
        self.prerelease = match.group(4) or ""

    def __str__(self) -> str:
        """Convert version to string."""
        version = f"{self.major}.{self.minor}.{self.patch}"
        if self.prerelease:
            version += f"-{self.prerelease}"
        return version

    def __eq__(self, other: object) -> bool:
        """Check if versions are equal."""
        if not isinstance(other, Version):
            return NotImplemented
        return (
            self.major == other.major
            and self.minor == other.minor
            and self.patch == other.patch
        )

    def __lt__(self, other: object) -> bool:
        """Check if this version is less than other."""
        if not isinstance(other, Version):
            return NotImplemented

        if self.major != other.major:
            return self.major < other.major
        if self.minor != other.minor:
            return self.minor < other.minor
        return self.patch < other.patch

    def __le__(self, other: object) -> bool:
        """Check if this version is less than or equal to other."""
        return self == other or self < other

    def __gt__(self, other: object) -> bool:
        """Check if this version is greater than other."""
        if not isinstance(other, Version):
            return NotImplemented
        return not self <= other

    def __ge__(self, other: object) -> bool:
        """Check if this version is greater than or equal to other."""
        return not self < other

    def is_compatible_with(self, other: "Version") -> bool:
        """
        Check if versions are compatible (same major version).

        Args:
            other: Version to compare with

        Returns:
            True if compatible
        """
        return self.major == other.major


class MigrationManager:
    """Manages save file migrations between versions."""

    def __init__(self):
        """Initialize migration manager."""
        self._migrators: Dict[str, List[SaveMigrator]] = {}
        self._register_builtin_migrators()

    def register_migrator(self, migrator: SaveMigrator) -> None:
        """
        Register a migrator.

        Args:
            migrator: Migrator to register
        """
        source = migrator.get_source_version()
        if source not in self._migrators:
            self._migrators[source] = []
        self._migrators[source].append(migrator)

    def can_migrate(self, source_version: str, target_version: str) -> bool:
        """
        Check if migration is possible.

        Args:
            source_version: Current version
            target_version: Target version

        Returns:
            True if migration path exists
        """
        try:
            self._find_migration_path(source_version, target_version)
            return True
        except ValueError:
            return False

    def migrate(self, data: Dict[str, Any], target_version: str) -> Dict[str, Any]:
        """
        Migrate save data to target version.

        Args:
            data: Save data to migrate
            target_version: Target version string

        Returns:
            Migrated save data

        Raises:
            ValueError: If migration path not found
        """
        source_version = data.get("version", "1.0.0")

        if source_version == target_version:
            return data

        # Find migration path
        path = self._find_migration_path(source_version, target_version)

        # Apply migrations in sequence
        current_data = data.copy()
        for migrator in path:
            current_data = migrator.migrate(current_data)
            current_data["version"] = migrator.get_target_version()

        return current_data

    def _find_migration_path(self, source: str, target: str) -> List[SaveMigrator]:
        """
        Find migration path from source to target version.

        Args:
            source: Source version
            target: Target version

        Returns:
            List of migrators to apply in sequence

        Raises:
            ValueError: If no migration path exists
        """
        # BFS to find shortest migration path
        from collections import deque

        queue = deque([(source, [])])
        visited = {source}

        while queue:
            current_version, path = queue.popleft()

            if current_version == target:
                return path

            if current_version not in self._migrators:
                continue

            for migrator in self._migrators[current_version]:
                next_version = migrator.get_target_version()

                if next_version not in visited:
                    visited.add(next_version)
                    new_path = path + [migrator]
                    queue.append((next_version, new_path))

        raise ValueError(f"No migration path from {source} to {target}")

    def _register_builtin_migrators(self) -> None:
        """Register built-in migrators."""
        # Example: Migrator from 1.0.0 to 1.1.0
        # self.register_migrator(Migrator_1_0_0_to_1_1_0())
        pass


# Example migrator implementation
class ExampleMigrator_1_0_0_to_1_1_0(SaveMigrator):
    """Example migrator from version 1.0.0 to 1.1.0."""

    def get_source_version(self) -> str:
        """Get source version."""
        return "1.0.0"

    def get_target_version(self) -> str:
        """Get target version."""
        return "1.1.0"

    def can_migrate(self, data: Dict[str, Any]) -> bool:
        """Check if can migrate this data."""
        return data.get("version") == self.get_source_version()

    def migrate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Migrate data from 1.0.0 to 1.1.0.

        Example changes:
        - Add new 'achievements' field
        - Rename 'score' to 'total_score'
        """
        migrated = data.copy()

        # Add new fields with defaults
        if "achievements" not in migrated:
            migrated["achievements"] = []

        # Rename fields
        if "score" in migrated:
            migrated["total_score"] = migrated.pop("score")

        return migrated

"""JSON Feature Flag Repository for accounts system.

This module provides the JSON implementation of the feature flag repository.

The JSONFeatureFlagRepository inherits from both IFeatureFlagRepository (interface)
and BaseJSONRepository (implementation). Due to Python's MRO, super() calls
would go to IFeatureFlagRepository first (abstract), so we explicitly call
BaseJSONRepository methods instead.

Features:
    - Name-based index for O(1) lookups
    - Case-insensitive name matching
    - Duplicate name prevention
    - Toggle operation with audit tracking
    - Role-based feature access
    - Enabled/disabled filtering

Implementation Notes (2025-12-26):
    - Uses explicit BaseJSONRepository calls to avoid MRO issues
    - Name index maps lowercase names to flag IDs for fast lookups
    - All name operations are case-insensitive using .lower() normalization
    - Toggle tracks modified_by for audit purposes
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from kaiju_guardians.accounts.models import FeatureFlag
from kaiju_guardians.accounts.repositories.base_repository import BaseJSONRepository
from kaiju_guardians.accounts.repositories.interfaces import IFeatureFlagRepository


def _utcnow() -> datetime:
    """Get current UTC time with timezone info.

    Returns:
        Current datetime in UTC timezone.

    Note:
        This helper function replaces deprecated datetime.utcnow()
        with datetime.now(timezone.utc) for Python 3.12+ compatibility.
    """
    return datetime.now(timezone.utc)


class DuplicateFeatureFlagNameError(Exception):
    """Raised when attempting to create a feature flag with a name that already exists.

    Attributes:
        name: The duplicate feature flag name.
    """

    def __init__(self, name: str):
        """Initialize the exception.

        Args:
            name: The duplicate feature flag name.
        """
        self.name = name
        super().__init__(f"Feature flag with name '{name}' already exists")


class FeatureFlagNotFoundError(Exception):
    """Raised when a feature flag is not found.

    Attributes:
        identifier: The feature flag identifier (ID or name).
    """

    def __init__(self, identifier: str):
        """Initialize the exception.

        Args:
            identifier: The feature flag identifier.
        """
        self.identifier = identifier
        super().__init__(f"Feature flag not found: {identifier}")


class JSONFeatureFlagRepository(IFeatureFlagRepository, BaseJSONRepository):
    """JSON file-based feature flag repository implementation.

    This repository stores feature flag data in a JSON file and provides CRUD
    operations with additional features like name indexing, toggle operations,
    and role-based access checks.

    Attributes:
        file_path: Path to the feature flags JSON file.
        _name_cache: Index mapping lowercase names to flag IDs.

    Example:
        ```python
        repo = JSONFeatureFlagRepository(
            file_path=Path("data/feature_flags.json"),
            schema_name="feature_flag",
        )
        await repo.ensure_file_exists()

        # Create a flag
        flag = FeatureFlag(
            name="new_ui",
            description="Enable new UI features",
            is_enabled=False,
        )
        await repo.create(flag)

        # Toggle the flag
        await repo.toggle(flag.id, modified_by="user-123")

        # Check if enabled
        if await repo.is_enabled(flag.id):
            print("New UI is enabled!")
        ```
    """

    def __init__(
        self,
        file_path: Path,
        schema_name: Optional[str] = "feature_flag",
        backup_count: int = 5,
    ):
        """Initialize the repository.

        Args:
            file_path: Path to the feature flags JSON file.
            schema_name: Name of the JSON schema for validation.
                Set to None to disable validation.
            backup_count: Number of backup files to keep.
        """
        # Call BaseJSONRepository.__init__ directly to avoid MRO issues
        BaseJSONRepository.__init__(self, file_path, schema_name, backup_count)
        self._name_cache: dict[str, str] = {}

    async def ensure_file_exists(self) -> None:
        """Ensure the data file exists, creating it if necessary.

        Also builds the name index after ensuring the file exists.
        """
        await BaseJSONRepository.ensure_file_exists(self)
        await self._build_name_index()

    async def _build_name_index(self) -> None:
        """Build the name to ID index for fast lookups.

        Maps lowercase flag names to their IDs. Called after file load
        and after operations that may change flag names.
        """
        await self._ensure_cache()
        self._name_cache = {
            item.get("name", "").lower(): item.get("id", "")
            for item in self._cache
            if item.get("name")
        }

    # =========================================================================
    # Interface Implementation (IFeatureFlagRepository)
    # =========================================================================

    async def get_by_id(self, flag_id: str) -> Optional[FeatureFlag]:
        """Get feature flag by ID.

        Args:
            flag_id: Flag's unique identifier.

        Returns:
            FeatureFlag if found, None otherwise.
        """
        # Call BaseJSONRepository.get_by_id explicitly to avoid MRO issues
        data = await BaseJSONRepository.get_by_id(self, flag_id)
        if data:
            return FeatureFlag.from_dict(data)
        return None

    async def get_by_name(self, name: str) -> Optional[FeatureFlag]:
        """Get feature flag by name (case-insensitive).

        Uses the name index for O(1) lookups.

        Args:
            name: Flag name to search for.

        Returns:
            FeatureFlag if found, None otherwise.
        """
        await self._ensure_cache()
        name_lower = name.lower()
        flag_id = self._name_cache.get(name_lower)
        if flag_id:
            return await self.get_by_id(flag_id)
        return None

    async def create(self, flag: FeatureFlag) -> FeatureFlag:
        """Create a new feature flag.

        Validates that the flag name is unique (case-insensitive)
        before creating.

        Args:
            flag: Feature flag to create.

        Returns:
            Created feature flag.

        Raises:
            DuplicateFeatureFlagNameError: If a flag with the same name exists.
        """
        # Check for duplicate name
        existing = await self.get_by_name(flag.name)
        if existing:
            raise DuplicateFeatureFlagNameError(flag.name)

        await self._ensure_cache()
        flag_dict = flag.to_dict()
        # Call BaseJSONRepository.create explicitly
        await BaseJSONRepository.create(self, flag_dict)
        # Update name index
        self._name_cache[flag.name.lower()] = flag.id
        return flag

    async def update(self, flag: FeatureFlag) -> FeatureFlag:
        """Update an existing feature flag.

        Rebuilds the name index after update to account for
        potential name changes.

        Args:
            flag: Feature flag with updated data.

        Returns:
            Updated feature flag.

        Raises:
            FeatureFlagNotFoundError: If the flag doesn't exist.
        """
        # Check if flag exists
        existing = await self.get_by_id(flag.id)
        if not existing:
            raise FeatureFlagNotFoundError(flag.id)

        # Check for duplicate name if name changed
        if flag.name.lower() != existing.name.lower():
            name_exists = await self.get_by_name(flag.name)
            if name_exists:
                raise DuplicateFeatureFlagNameError(flag.name)

        flag_dict = flag.to_dict()
        # Call BaseJSONRepository.update explicitly
        result = await BaseJSONRepository.update(self, flag_dict)
        if result:
            await self._build_name_index()
            return FeatureFlag.from_dict(result)
        raise FeatureFlagNotFoundError(flag.id)

    async def delete(self, flag_id: str) -> bool:
        """Delete a feature flag.

        Args:
            flag_id: Flag to delete.

        Returns:
            True if deleted, False if not found.
        """
        # Get flag for name cache cleanup
        flag = await self.get_by_id(flag_id)
        if flag:
            # Remove from name cache
            self._name_cache.pop(flag.name.lower(), None)

        # Call BaseJSONRepository.delete explicitly
        return await BaseJSONRepository.delete(self, flag_id)

    async def list_all(self) -> list[FeatureFlag]:
        """List all feature flags.

        Returns:
            List of all feature flags.
        """
        # Call BaseJSONRepository.list_all explicitly
        data_list = await BaseJSONRepository.list_all(self)
        return [FeatureFlag.from_dict(data) for data in data_list]

    async def is_enabled(self, flag_id: str) -> bool:
        """Check if a feature flag is enabled.

        Args:
            flag_id: Flag's unique identifier.

        Returns:
            True if enabled, False if not found or disabled.
        """
        flag = await self.get_by_id(flag_id)
        if flag:
            return flag.is_enabled
        return False

    async def toggle(
        self, flag_id: str, modified_by: Optional[str] = None
    ) -> Optional[FeatureFlag]:
        """Toggle a feature flag.

        Flips the is_enabled state and updates the modified_by and
        updated_at fields for audit tracking.

        Args:
            flag_id: Flag to toggle.
            modified_by: User who toggled the flag.

        Returns:
            Toggled flag if found, None otherwise.
        """
        flag = await self.get_by_id(flag_id)
        if not flag:
            return None

        # Toggle the flag
        flag.toggle(modified_by=modified_by)

        # Save the update
        flag_dict = flag.to_dict()
        await BaseJSONRepository.update(self, flag_dict)
        return flag

    # =========================================================================
    # Additional Helper Methods
    # =========================================================================

    async def exists(self, flag_id: str) -> bool:
        """Check if a feature flag exists.

        Args:
            flag_id: Flag's unique identifier.

        Returns:
            True if flag exists, False otherwise.
        """
        flag = await self.get_by_id(flag_id)
        return flag is not None

    async def name_exists(self, name: str) -> bool:
        """Check if a feature flag name already exists (case-insensitive).

        Args:
            name: Flag name to check.

        Returns:
            True if name exists, False otherwise.
        """
        await self._ensure_cache()
        return name.lower() in self._name_cache

    async def count(self) -> int:
        """Get total number of feature flags.

        Returns:
            Total flag count.
        """
        await self._ensure_cache()
        return len(self._cache)

    async def get_enabled(self) -> list[FeatureFlag]:
        """Get all enabled feature flags.

        Returns:
            List of flags where is_enabled is True.
        """
        await self._ensure_cache()
        enabled_flags = [item for item in self._cache if item.get("is_enabled", False)]
        return [FeatureFlag.from_dict(data) for data in enabled_flags]

    async def get_disabled(self) -> list[FeatureFlag]:
        """Get all disabled feature flags.

        Returns:
            List of flags where is_enabled is False.
        """
        await self._ensure_cache()
        disabled_flags = [
            item for item in self._cache if not item.get("is_enabled", False)
        ]
        return [FeatureFlag.from_dict(data) for data in disabled_flags]

    async def enable(
        self, flag_id: str, modified_by: Optional[str] = None
    ) -> Optional[FeatureFlag]:
        """Enable a feature flag.

        Args:
            flag_id: Flag to enable.
            modified_by: User who enabled the flag.

        Returns:
            Enabled flag if found, None otherwise.
        """
        flag = await self.get_by_id(flag_id)
        if not flag:
            return None

        flag.enable(modified_by=modified_by)
        flag_dict = flag.to_dict()
        await BaseJSONRepository.update(self, flag_dict)
        return flag

    async def disable(
        self, flag_id: str, modified_by: Optional[str] = None
    ) -> Optional[FeatureFlag]:
        """Disable a feature flag.

        Args:
            flag_id: Flag to disable.
            modified_by: User who disabled the flag.

        Returns:
            Disabled flag if found, None otherwise.
        """
        flag = await self.get_by_id(flag_id)
        if not flag:
            return None

        flag.disable(modified_by=modified_by)
        flag_dict = flag.to_dict()
        await BaseJSONRepository.update(self, flag_dict)
        return flag

    async def search(self, query: str) -> list[FeatureFlag]:
        """Search feature flags by name or description (case-insensitive).

        Args:
            query: Search query.

        Returns:
            List of flags whose name or description contains the query.
        """
        await self._ensure_cache()
        query_lower = query.lower()
        matches = [
            item
            for item in self._cache
            if query_lower in item.get("name", "").lower()
            or query_lower in item.get("description", "").lower()
        ]
        return [FeatureFlag.from_dict(data) for data in matches]

    async def get_by_role_override(self, role_id: str) -> list[FeatureFlag]:
        """Get all feature flags with a specific role override.

        Args:
            role_id: Role ID to search for.

        Returns:
            List of flags with the specified role override.
        """
        await self._ensure_cache()
        matching = [item for item in self._cache if item.get("role_override") == role_id]
        return [FeatureFlag.from_dict(data) for data in matching]

    async def is_accessible_by_role(self, flag_id: str, role_id: Optional[str]) -> bool:
        """Check if a feature is accessible by a specific role.

        A feature is accessible if:
        - The feature is enabled, OR
        - The role matches the role_override

        Args:
            flag_id: Flag's unique identifier.
            role_id: Role ID to check access for.

        Returns:
            True if accessible, False otherwise.
        """
        flag = await self.get_by_id(flag_id)
        if not flag:
            return False
        return flag.is_accessible_by_role(role_id)

    async def is_enabled_by_name(self, name: str) -> bool:
        """Check if a feature flag is enabled by name (case-insensitive).

        Args:
            name: Flag name to check.

        Returns:
            True if enabled, False if not found or disabled.
        """
        flag = await self.get_by_name(name)
        if flag:
            return flag.is_enabled
        return False

    async def toggle_by_name(
        self, name: str, modified_by: Optional[str] = None
    ) -> Optional[FeatureFlag]:
        """Toggle a feature flag by name (case-insensitive).

        Args:
            name: Flag name to toggle.
            modified_by: User who toggled the flag.

        Returns:
            Toggled flag if found, None otherwise.
        """
        flag = await self.get_by_name(name)
        if not flag:
            return None
        return await self.toggle(flag.id, modified_by)

    async def get_flags_with_metadata(self, key: str, value: Any = None) -> list[FeatureFlag]:
        """Get flags with specific metadata.

        Args:
            key: Metadata key to search for.
            value: Optional metadata value to match. If None, matches any value.

        Returns:
            List of flags with matching metadata.
        """
        await self._ensure_cache()
        matches = []
        for item in self._cache:
            metadata = item.get("metadata", {})
            if key in metadata:
                if value is None or metadata[key] == value:
                    matches.append(item)
        return [FeatureFlag.from_dict(data) for data in matches]

    async def get_recently_modified(
        self, limit: int = 10, since: Optional[datetime] = None
    ) -> list[FeatureFlag]:
        """Get recently modified feature flags.

        Args:
            limit: Maximum number of flags to return.
            since: Only include flags modified after this time.

        Returns:
            List of recently modified flags, sorted by updated_at descending.
        """
        await self._ensure_cache()

        # Filter by since if provided
        items = self._cache.copy()
        if since:
            since_iso = since.isoformat() if since.tzinfo else since.replace(
                tzinfo=timezone.utc
            ).isoformat()
            items = [
                item for item in items if item.get("updated_at", "") > since_iso
            ]

        # Sort by updated_at descending
        items.sort(key=lambda x: x.get("updated_at", ""), reverse=True)

        # Apply limit
        items = items[:limit]

        return [FeatureFlag.from_dict(data) for data in items]

    async def get_flags_by_modified_by(self, user_id: str) -> list[FeatureFlag]:
        """Get all flags modified by a specific user.

        Args:
            user_id: User ID who modified the flags.

        Returns:
            List of flags modified by the user.
        """
        await self._ensure_cache()
        matching = [item for item in self._cache if item.get("modified_by") == user_id]
        return [FeatureFlag.from_dict(data) for data in matching]

    async def enable_all(self, modified_by: Optional[str] = None) -> int:
        """Enable all feature flags.

        Args:
            modified_by: User who enabled the flags.

        Returns:
            Number of flags that were enabled (changed from disabled).
        """
        await self._ensure_cache()
        count = 0
        now = _utcnow().isoformat()

        async with self._async_lock:
            for item in self._cache:
                if not item.get("is_enabled", False):
                    item["is_enabled"] = True
                    item["updated_at"] = now
                    item["modified_by"] = modified_by
                    count += 1

            if count > 0:
                self._mark_dirty()

        await self.save_cache()
        return count

    async def disable_all(self, modified_by: Optional[str] = None) -> int:
        """Disable all feature flags.

        Args:
            modified_by: User who disabled the flags.

        Returns:
            Number of flags that were disabled (changed from enabled).
        """
        await self._ensure_cache()
        count = 0
        now = _utcnow().isoformat()

        async with self._async_lock:
            for item in self._cache:
                if item.get("is_enabled", False):
                    item["is_enabled"] = False
                    item["updated_at"] = now
                    item["modified_by"] = modified_by
                    count += 1

            if count > 0:
                self._mark_dirty()

        await self.save_cache()
        return count

    async def get_statistics(self) -> dict[str, Any]:
        """Get feature flag statistics.

        Returns:
            Dictionary with statistics including:
                - total: Total number of flags
                - enabled: Number of enabled flags
                - disabled: Number of disabled flags
                - with_role_override: Number of flags with role override
        """
        await self._ensure_cache()
        total = len(self._cache)
        enabled = sum(1 for item in self._cache if item.get("is_enabled", False))
        disabled = total - enabled
        with_role_override = sum(
            1 for item in self._cache if item.get("role_override") is not None
        )

        return {
            "total": total,
            "enabled": enabled,
            "disabled": disabled,
            "with_role_override": with_role_override,
        }

    async def clear_all_flags(self) -> int:
        """Remove all feature flags.

        Returns:
            Number of flags removed.
        """
        await self._ensure_cache()
        count = len(self._cache)

        async with self._async_lock:
            self._cache = []
            self._cache_by_id = {}
            self._name_cache = {}
            self._mark_dirty()

        await self.save_cache()
        return count

    def __repr__(self) -> str:
        """Return string representation."""
        return (
            f"JSONFeatureFlagRepository("
            f"file_path={self.file_path!r}, "
            f"schema_name={self.schema_name!r})"
        )

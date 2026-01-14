"""Feature Flag Service for accounts system.

This module provides the FeatureFlagService class for managing feature flags
in the Kaiju Guardians system.

The FeatureFlagService provides methods for checking feature availability,
toggling features, and enforcing feature-based access control with role
overrides and audit logging.

Features:
    - Feature flag CRUD operations
    - Role-based feature access (developer bypass)
    - Decorator for feature gating on functions
    - Caching support for performance
    - Comprehensive audit logging

Implementation Notes (2025-12-29):
    - Uses asyncio for async compatibility with repository layer
    - Developer role can always access all features
    - Audit logging for all state changes
    - Decorator supports both sync and async functions
"""

import asyncio
import functools
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Set, TypeVar

from kaiju_guardians.accounts.models import FeatureFlag
from kaiju_guardians.accounts.models.audit import AuditAction, AuditEventType
from kaiju_guardians.accounts.repositories.interfaces import (
    IAuditRepository,
    IFeatureFlagRepository,
    IUserRoleRepository,
)


def _utcnow() -> datetime:
    """Get current UTC time with timezone info.

    Returns:
        Current datetime in UTC timezone.

    Note:
        This helper function replaces deprecated datetime.utcnow()
        with datetime.now(timezone.utc) for Python 3.12+ compatibility.
    """
    return datetime.now(timezone.utc)


# Type variable for generic function decorators
F = TypeVar("F", bound=Callable[..., Any])


class FeatureFlagServiceError(Exception):
    """Base exception for Feature Flag Service errors."""

    pass


class FeatureNotFoundError(FeatureFlagServiceError):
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


class FeatureDisabledError(FeatureFlagServiceError):
    """Raised when attempting to access a disabled feature.

    Attributes:
        feature_name: The name of the disabled feature.
        user_id: The user who attempted access.
    """

    def __init__(self, feature_name: str, user_id: Optional[str] = None):
        """Initialize the exception.

        Args:
            feature_name: The name of the disabled feature.
            user_id: The user who attempted access.
        """
        self.feature_name = feature_name
        self.user_id = user_id
        if user_id:
            super().__init__(
                f"Feature '{feature_name}' is disabled for user '{user_id}'"
            )
        else:
            super().__init__(f"Feature '{feature_name}' is disabled")


@dataclass
class CachedFeatureFlags:
    """Cached feature flag data.

    Attributes:
        flags: Dictionary mapping flag names (lowercase) to FeatureFlag objects.
        flags_by_id: Dictionary mapping flag IDs to FeatureFlag objects.
        cached_at: Timestamp when flags were cached.
    """

    flags: Dict[str, FeatureFlag] = field(default_factory=dict)
    flags_by_id: Dict[str, FeatureFlag] = field(default_factory=dict)
    cached_at: float = field(default_factory=time.time)


@dataclass
class FeatureToggleResult:
    """Result of a feature flag toggle operation.

    Attributes:
        success: Whether the toggle was successful.
        flag: The updated feature flag.
        previous_state: The previous enabled state.
        new_state: The new enabled state.
        audit_entry_id: ID of the audit entry created (if audit enabled).
        message: Optional message describing the result.
    """

    success: bool
    flag: Optional[FeatureFlag] = None
    previous_state: Optional[bool] = None
    new_state: Optional[bool] = None
    audit_entry_id: Optional[str] = None
    message: Optional[str] = None


@dataclass
class FeatureAccessResult:
    """Result of a feature access check.

    Attributes:
        is_accessible: Whether the feature is accessible.
        feature: The feature flag (if found).
        reason: Reason for the access decision.
        checked_by_role: Whether role override was used.
    """

    is_accessible: bool
    feature: Optional[FeatureFlag] = None
    reason: str = ""
    checked_by_role: bool = False


@dataclass
class FeatureFlagStatistics:
    """Statistics for feature flags.

    Attributes:
        total: Total number of feature flags.
        enabled: Number of enabled flags.
        disabled: Number of disabled flags.
        with_role_override: Number of flags with role override.
        recently_modified: Number of flags modified in last 24 hours.
        by_category: Dictionary of counts by metadata category (if set).
    """

    total: int
    enabled: int
    disabled: int
    with_role_override: int
    recently_modified: int
    by_category: Dict[str, int] = field(default_factory=dict)

    def __getitem__(self, key: str) -> Any:
        """Support dictionary-style access."""
        if hasattr(self, key):
            return getattr(self, key)
        raise KeyError(key)

    def __contains__(self, key: str) -> bool:
        """Support 'in' operator."""
        return hasattr(self, key)

    def keys(self) -> List[str]:
        """Return list of attribute names."""
        return list(self.__dataclass_fields__.keys())


class FeatureFlagService:
    """Service for managing feature flags.

    The FeatureFlagService provides methods for checking feature availability,
    toggling features, and enforcing feature-based access control with role
    overrides and comprehensive audit logging.

    Attributes:
        _repository: Repository for feature flag data.
        _audit_repository: Optional repository for audit logging.
        _user_role_repository: Optional repository for role checks.
        _cache: Cached feature flag data.
        _cache_ttl: Time-to-live for cached data in seconds.

    Example:
        ```python
        service = FeatureFlagService(
            repository=feature_flag_repo,
            audit_repository=audit_repo,
            user_role_repository=user_role_repo,
            cache_ttl=60,  # 1 minute
        )

        # Check if a feature is enabled
        is_enabled = await service.is_enabled("new_ui")

        # Check access for a specific user (with role bypass)
        can_access = await service.is_accessible("beta_features", user_id)

        # Toggle a feature
        result = await service.toggle("new_ui", modified_by="admin-123")

        # Use decorator for feature gating
        @service.require_feature("new_combat_system")
        async def use_new_combat(user_id: str):
            ...
        ```
    """

    # Special role IDs for bypass
    DEVELOPER_ROLE_ID = "developer"
    ADMIN_ROLE_ID = "admin"

    def __init__(
        self,
        repository: IFeatureFlagRepository,
        audit_repository: Optional[IAuditRepository] = None,
        user_role_repository: Optional[IUserRoleRepository] = None,
        cache_ttl: float = 60.0,  # 1 minute default
    ):
        """Initialize the feature flag service.

        Args:
            repository: Repository for feature flag data.
            audit_repository: Optional repository for audit logging.
            user_role_repository: Optional repository for role checks.
            cache_ttl: Time-to-live for cached data in seconds.
                Set to 0 to disable caching.
        """
        self._repository = repository
        self._audit_repository = audit_repository
        self._user_role_repository = user_role_repository
        self._cache: Optional[CachedFeatureFlags] = None
        self._cache_ttl = cache_ttl

    # =========================================================================
    # Core Feature Flag Operations
    # =========================================================================

    async def is_enabled(self, flag_id_or_name: str, use_cache: bool = True) -> bool:
        """Check if a feature flag is enabled.

        Args:
            flag_id_or_name: Flag ID or name to check.
            use_cache: Whether to use cached data if available.

        Returns:
            True if enabled, False if not found or disabled.
        """
        flag = await self._get_flag(flag_id_or_name, use_cache)
        return flag.is_enabled if flag else False

    async def is_accessible(
        self,
        flag_id_or_name: str,
        user_id: Optional[str] = None,
        use_cache: bool = True,
    ) -> bool:
        """Check if a feature is accessible to a user.

        A feature is accessible if:
        - The feature is enabled, OR
        - The user has the developer role (bypasses all flags), OR
        - The user's role matches the flag's role_override

        Args:
            flag_id_or_name: Flag ID or name to check.
            user_id: Optional user ID for role-based access.
            use_cache: Whether to use cached data if available.

        Returns:
            True if accessible, False otherwise.
        """
        result = await self.check_access(flag_id_or_name, user_id, use_cache)
        return result.is_accessible

    async def check_access(
        self,
        flag_id_or_name: str,
        user_id: Optional[str] = None,
        use_cache: bool = True,
    ) -> FeatureAccessResult:
        """Check feature access with detailed result.

        Args:
            flag_id_or_name: Flag ID or name to check.
            user_id: Optional user ID for role-based access.
            use_cache: Whether to use cached data if available.

        Returns:
            FeatureAccessResult with access decision and details.
        """
        flag = await self._get_flag(flag_id_or_name, use_cache)

        # Feature not found
        if not flag:
            return FeatureAccessResult(
                is_accessible=False,
                feature=None,
                reason="Feature not found",
            )

        # Feature enabled - accessible to all
        if flag.is_enabled:
            return FeatureAccessResult(
                is_accessible=True,
                feature=flag,
                reason="Feature is enabled",
            )

        # Check developer bypass if user_id provided
        if user_id and self._user_role_repository:
            is_developer = await self._user_role_repository.has_role(
                user_id, self.DEVELOPER_ROLE_ID
            )
            if is_developer:
                return FeatureAccessResult(
                    is_accessible=True,
                    feature=flag,
                    reason="Developer role bypasses all flags",
                    checked_by_role=True,
                )

            # Check role override
            if flag.role_override:
                has_override_role = await self._user_role_repository.has_role(
                    user_id, flag.role_override
                )
                if has_override_role:
                    return FeatureAccessResult(
                        is_accessible=True,
                        feature=flag,
                        reason=f"User has role override: {flag.role_override}",
                        checked_by_role=True,
                    )

        # Feature is disabled and no bypass applies
        return FeatureAccessResult(
            is_accessible=False,
            feature=flag,
            reason="Feature is disabled",
        )

    async def toggle(
        self,
        flag_id_or_name: str,
        modified_by: Optional[str] = None,
    ) -> FeatureToggleResult:
        """Toggle a feature flag.

        Args:
            flag_id_or_name: Flag ID or name to toggle.
            modified_by: User ID who toggled the flag.

        Returns:
            FeatureToggleResult with operation result.
        """
        flag = await self._get_flag(flag_id_or_name, use_cache=False)

        if not flag:
            return FeatureToggleResult(
                success=False,
                message=f"Feature flag not found: {flag_id_or_name}",
            )

        previous_state = flag.is_enabled

        # Toggle via repository
        toggled_flag = await self._repository.toggle(flag.id, modified_by)

        if not toggled_flag:
            return FeatureToggleResult(
                success=False,
                flag=flag,
                message="Failed to toggle feature flag",
            )

        # Invalidate cache
        self.invalidate_cache()

        # Create audit entry
        audit_entry_id = None
        if self._audit_repository:
            audit_entry = await self._audit_repository.log_event(
                event_type=AuditEventType.FEATURE_TOGGLED,
                action=AuditAction.UPDATE,
                actor_id=modified_by,
                target_id=toggled_flag.id,
                target_type="feature_flag",
                details={
                    "flag_name": toggled_flag.name,
                    "previous_state": previous_state,
                    "new_state": toggled_flag.is_enabled,
                },
                old_value={"is_enabled": previous_state},
                new_value={"is_enabled": toggled_flag.is_enabled},
            )
            audit_entry_id = audit_entry.id if audit_entry else None

        return FeatureToggleResult(
            success=True,
            flag=toggled_flag,
            previous_state=previous_state,
            new_state=toggled_flag.is_enabled,
            audit_entry_id=audit_entry_id,
            message=f"Feature '{toggled_flag.name}' toggled from "
            f"{'enabled' if previous_state else 'disabled'} to "
            f"{'enabled' if toggled_flag.is_enabled else 'disabled'}",
        )

    async def enable(
        self,
        flag_id_or_name: str,
        modified_by: Optional[str] = None,
    ) -> FeatureToggleResult:
        """Enable a feature flag.

        Args:
            flag_id_or_name: Flag ID or name to enable.
            modified_by: User ID who enabled the flag.

        Returns:
            FeatureToggleResult with operation result.
        """
        flag = await self._get_flag(flag_id_or_name, use_cache=False)

        if not flag:
            return FeatureToggleResult(
                success=False,
                message=f"Feature flag not found: {flag_id_or_name}",
            )

        previous_state = flag.is_enabled

        # Already enabled - no change
        if previous_state:
            return FeatureToggleResult(
                success=True,
                flag=flag,
                previous_state=previous_state,
                new_state=True,
                message=f"Feature '{flag.name}' is already enabled",
            )

        # Enable via repository
        enabled_flag = await self._repository.enable(flag.id, modified_by)

        if not enabled_flag:
            return FeatureToggleResult(
                success=False,
                flag=flag,
                message="Failed to enable feature flag",
            )

        # Invalidate cache
        self.invalidate_cache()

        # Create audit entry
        audit_entry_id = None
        if self._audit_repository:
            audit_entry = await self._audit_repository.log_event(
                event_type=AuditEventType.FEATURE_TOGGLED,
                action=AuditAction.UPDATE,
                actor_id=modified_by,
                target_id=enabled_flag.id,
                target_type="feature_flag",
                details={
                    "flag_name": enabled_flag.name,
                    "action": "enable",
                    "previous_state": previous_state,
                    "new_state": True,
                },
                old_value={"is_enabled": previous_state},
                new_value={"is_enabled": True},
            )
            audit_entry_id = audit_entry.id if audit_entry else None

        return FeatureToggleResult(
            success=True,
            flag=enabled_flag,
            previous_state=previous_state,
            new_state=True,
            audit_entry_id=audit_entry_id,
            message=f"Feature '{enabled_flag.name}' enabled",
        )

    async def disable(
        self,
        flag_id_or_name: str,
        modified_by: Optional[str] = None,
    ) -> FeatureToggleResult:
        """Disable a feature flag.

        Args:
            flag_id_or_name: Flag ID or name to disable.
            modified_by: User ID who disabled the flag.

        Returns:
            FeatureToggleResult with operation result.
        """
        flag = await self._get_flag(flag_id_or_name, use_cache=False)

        if not flag:
            return FeatureToggleResult(
                success=False,
                message=f"Feature flag not found: {flag_id_or_name}",
            )

        previous_state = flag.is_enabled

        # Already disabled - no change
        if not previous_state:
            return FeatureToggleResult(
                success=True,
                flag=flag,
                previous_state=previous_state,
                new_state=False,
                message=f"Feature '{flag.name}' is already disabled",
            )

        # Disable via repository
        disabled_flag = await self._repository.disable(flag.id, modified_by)

        if not disabled_flag:
            return FeatureToggleResult(
                success=False,
                flag=flag,
                message="Failed to disable feature flag",
            )

        # Invalidate cache
        self.invalidate_cache()

        # Create audit entry
        audit_entry_id = None
        if self._audit_repository:
            audit_entry = await self._audit_repository.log_event(
                event_type=AuditEventType.FEATURE_TOGGLED,
                action=AuditAction.UPDATE,
                actor_id=modified_by,
                target_id=disabled_flag.id,
                target_type="feature_flag",
                details={
                    "flag_name": disabled_flag.name,
                    "action": "disable",
                    "previous_state": previous_state,
                    "new_state": False,
                },
                old_value={"is_enabled": previous_state},
                new_value={"is_enabled": False},
            )
            audit_entry_id = audit_entry.id if audit_entry else None

        return FeatureToggleResult(
            success=True,
            flag=disabled_flag,
            previous_state=previous_state,
            new_state=False,
            audit_entry_id=audit_entry_id,
            message=f"Feature '{disabled_flag.name}' disabled",
        )

    # =========================================================================
    # Feature Flag CRUD Operations
    # =========================================================================

    async def create_flag(
        self,
        name: str,
        description: str = "",
        is_enabled: bool = False,
        role_override: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        created_by: Optional[str] = None,
    ) -> FeatureFlag:
        """Create a new feature flag.

        Args:
            name: Display name for the flag.
            description: Description of the feature.
            is_enabled: Initial enabled state.
            role_override: Optional role that can always access.
            metadata: Additional metadata.
            created_by: User who created the flag.

        Returns:
            Created feature flag.

        Raises:
            FeatureFlagServiceError: If creation fails.
        """
        flag = FeatureFlag(
            name=name,
            description=description,
            is_enabled=is_enabled,
            role_override=role_override,
            metadata=metadata or {},
            modified_by=created_by,
        )

        try:
            created_flag = await self._repository.create(flag)
        except Exception as e:
            raise FeatureFlagServiceError(f"Failed to create feature flag: {e}") from e

        # Invalidate cache
        self.invalidate_cache()

        # Create audit entry
        if self._audit_repository:
            await self._audit_repository.log_event(
                event_type=AuditEventType.FEATURE_CREATED,
                action=AuditAction.CREATE,
                actor_id=created_by,
                target_id=created_flag.id,
                target_type="feature_flag",
                details={
                    "flag_name": created_flag.name,
                    "is_enabled": created_flag.is_enabled,
                    "role_override": created_flag.role_override,
                },
                new_value=created_flag.to_dict(),
            )

        return created_flag

    async def get_flag(self, flag_id_or_name: str) -> Optional[FeatureFlag]:
        """Get a feature flag by ID or name.

        Args:
            flag_id_or_name: Flag ID or name.

        Returns:
            FeatureFlag if found, None otherwise.
        """
        return await self._get_flag(flag_id_or_name, use_cache=True)

    async def require_flag(self, flag_id_or_name: str) -> FeatureFlag:
        """Get a feature flag by ID or name, raising if not found.

        Args:
            flag_id_or_name: Flag ID or name.

        Returns:
            FeatureFlag if found.

        Raises:
            FeatureNotFoundError: If flag not found.
        """
        flag = await self._get_flag(flag_id_or_name, use_cache=True)
        if not flag:
            raise FeatureNotFoundError(flag_id_or_name)
        return flag

    async def update_flag(
        self,
        flag_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        role_override: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        modified_by: Optional[str] = None,
    ) -> FeatureFlag:
        """Update a feature flag (non-state fields).

        Use enable(), disable(), or toggle() to change is_enabled state.

        Args:
            flag_id: ID of flag to update.
            name: New name (optional).
            description: New description (optional).
            role_override: New role override (optional, use "" to clear).
            metadata: New metadata (optional).
            modified_by: User who modified the flag.

        Returns:
            Updated feature flag.

        Raises:
            FeatureNotFoundError: If flag not found.
            FeatureFlagServiceError: If update fails.
        """
        flag = await self._repository.get_by_id(flag_id)
        if not flag:
            raise FeatureNotFoundError(flag_id)

        old_value = flag.to_dict()

        # Apply updates
        if name is not None:
            flag.name = name
        if description is not None:
            flag.description = description
        if role_override is not None:
            flag.role_override = role_override if role_override else None
        if metadata is not None:
            flag.metadata = metadata

        # Update timestamp and modifier
        flag.updated_at = _utcnow()
        flag.modified_by = modified_by

        try:
            updated_flag = await self._repository.update(flag)
        except Exception as e:
            raise FeatureFlagServiceError(f"Failed to update feature flag: {e}") from e

        # Invalidate cache
        self.invalidate_cache()

        # Create audit entry
        if self._audit_repository:
            await self._audit_repository.log_event(
                event_type=AuditEventType.FEATURE_TOGGLED,  # Using TOGGLED for updates
                action=AuditAction.UPDATE,
                actor_id=modified_by,
                target_id=updated_flag.id,
                target_type="feature_flag",
                details={
                    "flag_name": updated_flag.name,
                    "fields_updated": [
                        k
                        for k, v in [
                            ("name", name),
                            ("description", description),
                            ("role_override", role_override),
                            ("metadata", metadata),
                        ]
                        if v is not None
                    ],
                },
                old_value=old_value,
                new_value=updated_flag.to_dict(),
            )

        return updated_flag

    async def delete_flag(
        self,
        flag_id_or_name: str,
        deleted_by: Optional[str] = None,
    ) -> bool:
        """Delete a feature flag.

        Args:
            flag_id_or_name: Flag ID or name to delete.
            deleted_by: User who deleted the flag.

        Returns:
            True if deleted, False if not found.
        """
        flag = await self._get_flag(flag_id_or_name, use_cache=False)
        if not flag:
            return False

        old_value = flag.to_dict()
        deleted = await self._repository.delete(flag.id)

        if deleted:
            # Invalidate cache
            self.invalidate_cache()

            # Create audit entry
            if self._audit_repository:
                await self._audit_repository.log_event(
                    event_type=AuditEventType.FEATURE_DELETED,
                    action=AuditAction.DELETE,
                    actor_id=deleted_by,
                    target_id=flag.id,
                    target_type="feature_flag",
                    details={
                        "flag_name": flag.name,
                    },
                    old_value=old_value,
                )

        return deleted

    # =========================================================================
    # Query Operations
    # =========================================================================

    async def list_all(self, use_cache: bool = True) -> List[FeatureFlag]:
        """Get all feature flags.

        Args:
            use_cache: Whether to use cached data if available.

        Returns:
            List of all feature flags.
        """
        if use_cache and self._is_cache_valid():
            return list(self._cache.flags_by_id.values())  # type: ignore

        return await self._repository.list_all()

    async def get_enabled_flags(self) -> List[FeatureFlag]:
        """Get all enabled feature flags.

        Returns:
            List of enabled flags.
        """
        return await self._repository.get_enabled()

    async def get_disabled_flags(self) -> List[FeatureFlag]:
        """Get all disabled feature flags.

        Returns:
            List of disabled flags.
        """
        return await self._repository.get_disabled()

    async def search(self, query: str) -> List[FeatureFlag]:
        """Search feature flags by name or description.

        Args:
            query: Search query.

        Returns:
            List of matching flags.
        """
        return await self._repository.search(query)

    async def get_flags_by_category(self, category: str) -> List[FeatureFlag]:
        """Get flags by metadata category.

        Args:
            category: Category to filter by.

        Returns:
            List of flags with matching category.
        """
        return await self._repository.get_flags_with_metadata("category", category)

    async def get_recently_modified(
        self, limit: int = 10, hours: int = 24
    ) -> List[FeatureFlag]:
        """Get recently modified flags.

        Args:
            limit: Maximum number of flags to return.
            hours: Time window in hours.

        Returns:
            List of recently modified flags.
        """
        from datetime import timedelta

        since = _utcnow() - timedelta(hours=hours)
        return await self._repository.get_recently_modified(limit=limit, since=since)

    async def get_statistics(self) -> FeatureFlagStatistics:
        """Get feature flag statistics.

        Returns:
            FeatureFlagStatistics with counts and breakdowns.
        """
        from datetime import timedelta

        all_flags = await self._repository.list_all()

        total = len(all_flags)
        enabled = sum(1 for f in all_flags if f.is_enabled)
        disabled = total - enabled
        with_role_override = sum(1 for f in all_flags if f.role_override)

        # Count recently modified (last 24 hours)
        cutoff = _utcnow() - timedelta(hours=24)
        recently_modified = sum(1 for f in all_flags if f.updated_at >= cutoff)

        # Count by category (from metadata)
        by_category: Dict[str, int] = {}
        for flag in all_flags:
            category = flag.metadata.get("category", "uncategorized")
            by_category[category] = by_category.get(category, 0) + 1

        return FeatureFlagStatistics(
            total=total,
            enabled=enabled,
            disabled=disabled,
            with_role_override=with_role_override,
            recently_modified=recently_modified,
            by_category=by_category,
        )

    # =========================================================================
    # Bulk Operations
    # =========================================================================

    async def enable_all(self, modified_by: Optional[str] = None) -> int:
        """Enable all feature flags.

        Args:
            modified_by: User who enabled the flags.

        Returns:
            Number of flags that were enabled.
        """
        count = await self._repository.enable_all(modified_by)

        if count > 0:
            self.invalidate_cache()

            if self._audit_repository:
                await self._audit_repository.log_event(
                    event_type=AuditEventType.FEATURE_TOGGLED,
                    action=AuditAction.UPDATE,
                    actor_id=modified_by,
                    target_id=None,
                    target_type="feature_flag",
                    details={
                        "action": "enable_all",
                        "flags_enabled": count,
                    },
                )

        return count

    async def disable_all(self, modified_by: Optional[str] = None) -> int:
        """Disable all feature flags.

        Args:
            modified_by: User who disabled the flags.

        Returns:
            Number of flags that were disabled.
        """
        count = await self._repository.disable_all(modified_by)

        if count > 0:
            self.invalidate_cache()

            if self._audit_repository:
                await self._audit_repository.log_event(
                    event_type=AuditEventType.FEATURE_TOGGLED,
                    action=AuditAction.UPDATE,
                    actor_id=modified_by,
                    target_id=None,
                    target_type="feature_flag",
                    details={
                        "action": "disable_all",
                        "flags_disabled": count,
                    },
                )

        return count

    # =========================================================================
    # Decorator for Feature Gating
    # =========================================================================

    def require_feature(
        self,
        feature_name: str,
        user_id_param: str = "user_id",
        check_role: bool = True,
    ) -> Callable[[F], F]:
        """Decorator to enforce feature flag requirements on a function.

        The decorated function will only execute if the feature is enabled
        or the user has the appropriate role override.

        Args:
            feature_name: Name of the required feature flag.
            user_id_param: Name of the parameter containing the user_id.
                Used for role-based access checks.
            check_role: Whether to check role overrides.

        Returns:
            Decorator function.

        Example:
            ```python
            @service.require_feature("new_combat_system")
            async def use_new_combat(user_id: str, target: str):
                ...

            @service.require_feature("beta_features", check_role=False)
            async def use_beta(user_id: str):
                # Won't check role override, only is_enabled
                ...
            ```

        Raises:
            FeatureDisabledError: If feature is disabled and user has no override.
        """

        def decorator(func: F) -> F:
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                # Get user_id from kwargs or args
                user_id = None
                if check_role:
                    user_id = kwargs.get(user_id_param)

                    if user_id is None:
                        import inspect

                        sig = inspect.signature(func)
                        params = list(sig.parameters.keys())
                        if user_id_param in params:
                            idx = params.index(user_id_param)
                            if idx < len(args):
                                user_id = args[idx]

                # Check feature access
                is_accessible = await self.is_accessible(
                    feature_name, user_id, use_cache=True
                )

                if not is_accessible:
                    raise FeatureDisabledError(feature_name, user_id)

                return await func(*args, **kwargs)

            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                # Get user_id from kwargs or args
                user_id = None
                if check_role:
                    user_id = kwargs.get(user_id_param)

                    if user_id is None:
                        import inspect

                        sig = inspect.signature(func)
                        params = list(sig.parameters.keys())
                        if user_id_param in params:
                            idx = params.index(user_id_param)
                            if idx < len(args):
                                user_id = args[idx]

                # Check feature access using asyncio
                loop = asyncio.get_event_loop()
                is_accessible = loop.run_until_complete(
                    self.is_accessible(feature_name, user_id, use_cache=True)
                )

                if not is_accessible:
                    raise FeatureDisabledError(feature_name, user_id)

                return func(*args, **kwargs)

            if asyncio.iscoroutinefunction(func):
                return async_wrapper  # type: ignore
            else:
                return sync_wrapper  # type: ignore

        return decorator

    # =========================================================================
    # Cache Management
    # =========================================================================

    def invalidate_cache(self) -> None:
        """Invalidate the feature flag cache."""
        self._cache = None

    async def warm_cache(self) -> None:
        """Pre-populate the cache with all feature flags.

        Useful during application startup to avoid first-request latency.
        """
        await self._load_cache()

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get statistics about the cache.

        Returns:
            Dictionary containing:
            - 'is_valid': Whether cache is valid
            - 'ttl': Cache TTL in seconds
            - 'size': Number of cached flags
            - 'age': Age of cache in seconds (if valid)
        """
        is_valid = self._is_cache_valid()
        stats: Dict[str, Any] = {
            "is_valid": is_valid,
            "ttl": self._cache_ttl,
            "size": 0,
            "age": 0,
        }

        if is_valid and self._cache:
            stats["size"] = len(self._cache.flags)
            stats["age"] = time.time() - self._cache.cached_at

        return stats

    # =========================================================================
    # Private Helper Methods
    # =========================================================================

    async def _get_flag(
        self, flag_id_or_name: str, use_cache: bool = True
    ) -> Optional[FeatureFlag]:
        """Get a flag by ID or name.

        Tries ID lookup first, then falls back to name lookup.

        Args:
            flag_id_or_name: Flag ID or name.
            use_cache: Whether to use cached data if available.

        Returns:
            FeatureFlag if found, None otherwise.
        """
        # Try cache first
        if use_cache and self._is_cache_valid() and self._cache:
            # Try by ID
            if flag_id_or_name in self._cache.flags_by_id:
                return self._cache.flags_by_id[flag_id_or_name]
            # Try by name (case-insensitive)
            name_lower = flag_id_or_name.lower()
            if name_lower in self._cache.flags:
                return self._cache.flags[name_lower]

        # Try repository by ID
        flag = await self._repository.get_by_id(flag_id_or_name)
        if flag:
            return flag

        # Try repository by name
        return await self._repository.get_by_name(flag_id_or_name)

    async def _load_cache(self) -> None:
        """Load all flags into cache."""
        all_flags = await self._repository.list_all()

        self._cache = CachedFeatureFlags(
            flags={f.name.lower(): f for f in all_flags},
            flags_by_id={f.id: f for f in all_flags},
            cached_at=time.time(),
        )

    async def _ensure_cache(self) -> None:
        """Ensure cache is loaded and valid."""
        if not self._is_cache_valid():
            await self._load_cache()

    def _is_cache_valid(self) -> bool:
        """Check if cache is valid.

        Returns:
            True if cache exists and hasn't expired.
        """
        if self._cache is None:
            return False

        if self._cache_ttl <= 0:
            return False

        age = time.time() - self._cache.cached_at
        return age < self._cache_ttl

    def __repr__(self) -> str:
        """Return string representation."""
        return (
            f"FeatureFlagService("
            f"repository={self._repository!r}, "
            f"cache_ttl={self._cache_ttl})"
        )

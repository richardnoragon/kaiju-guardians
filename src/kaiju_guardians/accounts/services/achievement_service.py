"""Achievement Service for accounts system.

This module provides the AchievementService class for managing achievements
in the Kaiju Guardians system.

The AchievementService handles achievement unlocking, progress tracking,
condition checking, and observer notifications for achievement events.

Features:
    - Achievement unlock with condition checking
    - Progress tracking for multi-stage achievements
    - Observer pattern for achievement unlock notifications
    - User achievement queries and statistics
    - Audit logging for all operations

Implementation Notes (2025-12-27):
    - Uses asyncio for async compatibility with repository layer
    - Observer pattern allows UI/audio notifications on unlock
    - Condition checking supports various unlock criteria
    - Points calculation for user achievement totals
"""

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Protocol, Set

from kaiju_guardians.accounts.models import (
    AchievementCategory,
    AchievementDefinition,
    AuditAction,
    AuditEntry,
    AuditEventType,
    UserAchievement,
)
from kaiju_guardians.accounts.repositories.interfaces import (
    IAchievementRepository,
    IAuditRepository,
    IUserAchievementRepository,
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


class AchievementObserver(Protocol):
    """Protocol for achievement unlock observers.

    Observers are notified when achievements are unlocked, allowing
    for UI updates, audio feedback, or other side effects.
    """

    async def on_achievement_unlocked(
        self,
        user_id: str,
        achievement: AchievementDefinition,
        user_achievement: UserAchievement,
    ) -> None:
        """Called when an achievement is unlocked.

        Args:
            user_id: User who unlocked the achievement.
            achievement: The achievement definition that was unlocked.
            user_achievement: The unlock record.
        """
        ...


class IAchievementObserver(ABC):
    """Abstract base class for achievement unlock observers.

    Provides an alternative to the Protocol for observers that need
    a more traditional inheritance-based approach.
    """

    @abstractmethod
    async def on_achievement_unlocked(
        self,
        user_id: str,
        achievement: AchievementDefinition,
        user_achievement: UserAchievement,
    ) -> None:
        """Called when an achievement is unlocked.

        Args:
            user_id: User who unlocked the achievement.
            achievement: The achievement definition that was unlocked.
            user_achievement: The unlock record.
        """
        pass


@dataclass
class AchievementUnlockResult:
    """Result of an achievement unlock operation.

    Attributes:
        success: Whether the unlock was successful.
        user_achievement: The unlock record (if successful).
        achievement: The achievement definition (if successful).
        message: Status message.
        already_unlocked: Whether achievement was already unlocked.
        audit_entry_id: ID of the audit entry for this operation.
    """

    success: bool
    user_achievement: Optional[UserAchievement] = None
    achievement: Optional[AchievementDefinition] = None
    message: str = ""
    already_unlocked: bool = False
    audit_entry_id: Optional[str] = None


@dataclass
class AchievementProgressResult:
    """Result of an achievement progress update.

    Attributes:
        user_achievement: The updated unlock record.
        progress: Current progress value.
        is_complete: Whether the achievement is now complete.
        newly_unlocked: Whether this update caused the achievement to unlock.
    """

    user_achievement: Optional[UserAchievement] = None
    progress: int = 0
    is_complete: bool = False
    newly_unlocked: bool = False


@dataclass
class UserAchievementStats:
    """Statistics about a user's achievements.

    Attributes:
        total_unlocked: Total achievements unlocked.
        total_available: Total achievements available.
        total_points: Points from unlocked achievements.
        max_points: Maximum possible points.
        completion_percentage: Percentage of achievements unlocked.
        unlocked_by_category: Counts by category.
        recent_unlocks: Most recent unlock records.
    """

    total_unlocked: int = 0
    total_available: int = 0
    total_points: int = 0
    max_points: int = 0
    completion_percentage: float = 0.0
    unlocked_by_category: Dict[str, int] = field(default_factory=dict)
    recent_unlocks: List[UserAchievement] = field(default_factory=list)


class AchievementNotFoundError(Exception):
    """Raised when an achievement definition is not found."""

    def __init__(self, achievement_id: str):
        """Initialize the exception.

        Args:
            achievement_id: The achievement ID that was not found.
        """
        self.achievement_id = achievement_id
        super().__init__(f"Achievement not found: {achievement_id}")


class AchievementInactiveError(Exception):
    """Raised when attempting to unlock an inactive achievement."""

    def __init__(self, achievement_id: str):
        """Initialize the exception.

        Args:
            achievement_id: The inactive achievement ID.
        """
        self.achievement_id = achievement_id
        super().__init__(f"Achievement is inactive: {achievement_id}")


class AchievementConditionNotMetError(Exception):
    """Raised when unlock conditions are not met."""

    def __init__(self, achievement_id: str, reason: str = ""):
        """Initialize the exception.

        Args:
            achievement_id: The achievement ID.
            reason: Reason why conditions were not met.
        """
        self.achievement_id = achievement_id
        self.reason = reason
        message = f"Achievement conditions not met: {achievement_id}"
        if reason:
            message += f" ({reason})"
        super().__init__(message)


class AchievementService:
    """Service for managing achievements.

    The AchievementService provides methods for unlocking achievements,
    tracking progress, checking unlock conditions, and notifying observers.

    Attributes:
        _achievement_repository: Repository for achievement definitions.
        _user_achievement_repository: Repository for user achievement records.
        _audit_repository: Repository for audit logging (optional).
        _observers: List of observers to notify on unlock.
        _condition_handlers: Map of condition type to handler function.

    Example:
        ```python
        service = AchievementService(
            achievement_repository=achievement_repo,
            user_achievement_repository=user_achievement_repo,
            audit_repository=audit_repo,
        )

        # Add observer for UI notifications
        service.add_observer(ui_notification_observer)

        # Unlock an achievement
        result = await service.unlock_achievement(
            user_id="user-123",
            achievement_id="first-blood",
        )

        # Check unlock conditions
        can_unlock = await service.check_unlock_conditions(
            user_id="user-123",
            achievement_id="combo-master",
            context={"combo_count": 10},
        )

        # Get user achievements
        achievements = await service.get_user_achievements("user-123")
        ```
    """

    def __init__(
        self,
        achievement_repository: IAchievementRepository,
        user_achievement_repository: IUserAchievementRepository,
        audit_repository: Optional[IAuditRepository] = None,
    ):
        """Initialize the achievement service.

        Args:
            achievement_repository: Repository for achievement definitions.
            user_achievement_repository: Repository for user achievement records.
            audit_repository: Repository for audit logging (optional).
        """
        self._achievement_repository = achievement_repository
        self._user_achievement_repository = user_achievement_repository
        self._audit_repository = audit_repository
        self._observers: List[AchievementObserver] = []
        self._condition_handlers: Dict[str, Callable[..., bool]] = {}

        # Register default condition handlers
        self._register_default_handlers()

    # =========================================================================
    # Observer Management
    # =========================================================================

    def add_observer(self, observer: AchievementObserver) -> None:
        """Add an observer to be notified on achievement unlocks.

        Args:
            observer: Observer implementing AchievementObserver protocol.
        """
        if observer not in self._observers:
            self._observers.append(observer)

    def remove_observer(self, observer: AchievementObserver) -> None:
        """Remove an observer.

        Args:
            observer: Observer to remove.
        """
        if observer in self._observers:
            self._observers.remove(observer)

    def clear_observers(self) -> None:
        """Remove all observers."""
        self._observers.clear()

    def get_observer_count(self) -> int:
        """Get the number of registered observers.

        Returns:
            Number of observers.
        """
        return len(self._observers)

    async def _notify_observers(
        self,
        user_id: str,
        achievement: AchievementDefinition,
        user_achievement: UserAchievement,
    ) -> None:
        """Notify all observers of an achievement unlock.

        Args:
            user_id: User who unlocked the achievement.
            achievement: The achievement definition.
            user_achievement: The unlock record.
        """
        for observer in self._observers:
            try:
                await observer.on_achievement_unlocked(
                    user_id, achievement, user_achievement
                )
            except Exception:
                # Don't let observer errors break the unlock flow
                pass

    # =========================================================================
    # Achievement Unlocking
    # =========================================================================

    async def unlock_achievement(
        self,
        user_id: str,
        achievement_id: str,
        skip_condition_check: bool = False,
        context: Optional[Dict[str, Any]] = None,
        actor_id: Optional[str] = None,
    ) -> AchievementUnlockResult:
        """Unlock an achievement for a user.

        Args:
            user_id: User's unique identifier.
            achievement_id: Achievement's unique identifier.
            skip_condition_check: Skip unlock condition validation.
            context: Context data for condition checking.
            actor_id: ID of user performing the action (for audit).

        Returns:
            AchievementUnlockResult with unlock status.
        """
        # Check if already unlocked
        if await self._user_achievement_repository.has_unlocked(
            user_id, achievement_id
        ):
            achievement = await self._achievement_repository.get_by_id(achievement_id)
            return AchievementUnlockResult(
                success=False,
                achievement=achievement,
                message="Achievement already unlocked",
                already_unlocked=True,
            )

        # Get achievement definition
        achievement = await self._achievement_repository.get_by_id(achievement_id)
        if achievement is None:
            return AchievementUnlockResult(
                success=False,
                message=f"Achievement not found: {achievement_id}",
            )

        # Check if achievement is active
        if not achievement.is_active:
            return AchievementUnlockResult(
                success=False,
                achievement=achievement,
                message="Achievement is inactive",
            )

        # Check unlock conditions
        if not skip_condition_check:
            conditions_met, reason = await self.check_unlock_conditions(
                user_id=user_id,
                achievement_id=achievement_id,
                context=context or {},
            )
            if not conditions_met:
                return AchievementUnlockResult(
                    success=False,
                    achievement=achievement,
                    message=f"Unlock conditions not met: {reason}",
                )

        # Create unlock record
        try:
            user_achievement = (
                await self._user_achievement_repository.unlock_achievement(
                    user_id=user_id,
                    achievement_id=achievement_id,
                )
            )
        except Exception as e:
            return AchievementUnlockResult(
                success=False,
                achievement=achievement,
                message=f"Failed to unlock: {str(e)}",
            )

        # Log audit event
        audit_entry_id = await self._log_audit_event(
            event_type=AuditEventType.ACHIEVEMENT_UNLOCKED,
            action=AuditAction.CREATE,
            actor_id=actor_id or user_id,
            target_id=user_achievement.id,
            target_type="user_achievement",
            details={
                "user_id": user_id,
                "achievement_id": achievement_id,
                "achievement_name": achievement.name,
                "points": achievement.points,
            },
            new_value=user_achievement.to_dict(),
        )

        # Notify observers
        await self._notify_observers(user_id, achievement, user_achievement)

        return AchievementUnlockResult(
            success=True,
            user_achievement=user_achievement,
            achievement=achievement,
            message="Achievement unlocked successfully",
            audit_entry_id=audit_entry_id,
        )

    async def try_unlock_achievement(
        self,
        user_id: str,
        achievement_id: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> AchievementUnlockResult:
        """Try to unlock an achievement, silently ignoring if already unlocked.

        This is a convenience method that doesn't require handling the
        "already unlocked" case separately.

        Args:
            user_id: User's unique identifier.
            achievement_id: Achievement's unique identifier.
            context: Context data for condition checking.

        Returns:
            AchievementUnlockResult with unlock status.
        """
        result = await self.unlock_achievement(
            user_id=user_id,
            achievement_id=achievement_id,
            context=context,
        )
        return result

    async def force_unlock_achievement(
        self,
        user_id: str,
        achievement_id: str,
        actor_id: Optional[str] = None,
    ) -> AchievementUnlockResult:
        """Force unlock an achievement, bypassing all checks.

        This is an administrative function that should only be used
        by developers or admins.

        Args:
            user_id: User's unique identifier.
            achievement_id: Achievement's unique identifier.
            actor_id: ID of user performing the action (for audit).

        Returns:
            AchievementUnlockResult with unlock status.
        """
        return await self.unlock_achievement(
            user_id=user_id,
            achievement_id=achievement_id,
            skip_condition_check=True,
            actor_id=actor_id,
        )

    # =========================================================================
    # Condition Checking
    # =========================================================================

    async def check_unlock_conditions(
        self,
        user_id: str,
        achievement_id: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> tuple[bool, str]:
        """Check if unlock conditions are met for an achievement.

        Args:
            user_id: User's unique identifier.
            achievement_id: Achievement's unique identifier.
            context: Context data (game state, stats, etc.).

        Returns:
            Tuple of (conditions_met, reason).
            If conditions_met is False, reason explains why.
        """
        # Get achievement definition
        achievement = await self._achievement_repository.get_by_id(achievement_id)
        if achievement is None:
            return False, "Achievement not found"

        # No conditions means always unlockable
        if not achievement.unlock_condition:
            return True, ""

        context = context or {}

        # Process conditions
        conditions = achievement.unlock_condition
        condition_type = conditions.get("type", "")

        # Check if we have a handler for this condition type
        if condition_type in self._condition_handlers:
            handler = self._condition_handlers[condition_type]
            try:
                result = handler(conditions, context, user_id)
                if asyncio.iscoroutine(result):
                    result = await result
                if result:
                    return True, ""
                return False, f"Condition '{condition_type}' not satisfied"
            except Exception as e:
                return False, f"Condition check error: {str(e)}"

        # Default handling for common condition types
        return self._evaluate_default_conditions(conditions, context)

    def _evaluate_default_conditions(
        self,
        conditions: Dict[str, Any],
        context: Dict[str, Any],
    ) -> tuple[bool, str]:
        """Evaluate default condition types.

        Args:
            conditions: Condition dictionary from achievement.
            context: Context data.

        Returns:
            Tuple of (conditions_met, reason).
        """
        condition_type = conditions.get("type", "")

        # Threshold condition: value >= threshold
        if condition_type == "threshold":
            field = conditions.get("field", "")
            threshold = conditions.get("threshold", 0)
            value = context.get(field, 0)
            if value >= threshold:
                return True, ""
            return False, f"{field} ({value}) < threshold ({threshold})"

        # Count condition: count >= required
        if condition_type == "count":
            field = conditions.get("field", "")
            required = conditions.get("required", 1)
            count = context.get(field, 0)
            if count >= required:
                return True, ""
            return False, f"{field} count ({count}) < required ({required})"

        # Boolean condition: field is truthy
        if condition_type == "boolean":
            field = conditions.get("field", "")
            value = context.get(field, False)
            if value:
                return True, ""
            return False, f"{field} is not true"

        # All conditions: all sub-conditions must be true
        if condition_type == "all":
            sub_conditions = conditions.get("conditions", [])
            for sub in sub_conditions:
                met, reason = self._evaluate_default_conditions(sub, context)
                if not met:
                    return False, reason
            return True, ""

        # Any condition: at least one sub-condition must be true
        if condition_type == "any":
            sub_conditions = conditions.get("conditions", [])
            if not sub_conditions:
                return True, ""
            for sub in sub_conditions:
                met, _ = self._evaluate_default_conditions(sub, context)
                if met:
                    return True, ""
            return False, "No sub-conditions satisfied"

        # Unknown condition type - default to not met
        if condition_type:
            return False, f"Unknown condition type: {condition_type}"

        # No type specified - check if empty conditions
        return True, ""

    def register_condition_handler(
        self,
        condition_type: str,
        handler: Callable[..., bool],
    ) -> None:
        """Register a custom condition handler.

        Args:
            condition_type: The condition type string.
            handler: Function(conditions, context, user_id) -> bool.
        """
        self._condition_handlers[condition_type] = handler

    def unregister_condition_handler(self, condition_type: str) -> None:
        """Unregister a condition handler.

        Args:
            condition_type: The condition type to unregister.
        """
        self._condition_handlers.pop(condition_type, None)

    def _register_default_handlers(self) -> None:
        """Register default condition handlers."""
        # Default handlers are implemented in _evaluate_default_conditions
        pass

    # =========================================================================
    # User Achievement Queries
    # =========================================================================

    async def get_user_achievements(
        self,
        user_id: str,
    ) -> List[UserAchievement]:
        """Get all achievements unlocked by a user.

        Args:
            user_id: User's unique identifier.

        Returns:
            List of UserAchievement records.
        """
        return await self._user_achievement_repository.get_user_achievements(user_id)

    async def get_user_achievements_with_definitions(
        self,
        user_id: str,
    ) -> List[tuple[UserAchievement, AchievementDefinition]]:
        """Get user achievements with their definitions.

        Args:
            user_id: User's unique identifier.

        Returns:
            List of (UserAchievement, AchievementDefinition) tuples.
        """
        user_achievements = await self.get_user_achievements(user_id)
        results = []

        for ua in user_achievements:
            definition = await self._achievement_repository.get_by_id(ua.achievement_id)
            if definition:
                results.append((ua, definition))

        return results

    async def has_unlocked(
        self,
        user_id: str,
        achievement_id: str,
    ) -> bool:
        """Check if a user has unlocked a specific achievement.

        Args:
            user_id: User's unique identifier.
            achievement_id: Achievement's unique identifier.

        Returns:
            True if unlocked, False otherwise.
        """
        return await self._user_achievement_repository.has_unlocked(
            user_id, achievement_id
        )

    async def get_user_achievement_stats(
        self,
        user_id: str,
        include_hidden: bool = False,
    ) -> UserAchievementStats:
        """Get achievement statistics for a user.

        Args:
            user_id: User's unique identifier.
            include_hidden: Whether to include hidden achievements in totals.

        Returns:
            UserAchievementStats with user's achievement data.
        """
        # Get all achievements
        all_achievements = await self._achievement_repository.list_all()
        active_achievements = [a for a in all_achievements if a.is_active]

        if not include_hidden:
            active_achievements = [a for a in active_achievements if not a.is_hidden]

        # Get user's achievements
        user_achievements = await self.get_user_achievements(user_id)
        unlocked_ids = {ua.achievement_id for ua in user_achievements}

        # Calculate totals
        total_available = len(active_achievements)
        total_unlocked = sum(1 for a in active_achievements if a.id in unlocked_ids)

        # Calculate points
        total_points = sum(
            a.points for a in active_achievements if a.id in unlocked_ids
        )
        max_points = sum(a.points for a in active_achievements)

        # Calculate completion percentage
        completion_percentage = (
            (total_unlocked / total_available * 100) if total_available > 0 else 0.0
        )

        # Count by category
        unlocked_by_category: Dict[str, int] = {}
        for achievement in active_achievements:
            if achievement.id in unlocked_ids:
                category = (
                    achievement.category.value
                    if isinstance(achievement.category, AchievementCategory)
                    else str(achievement.category)
                )
                unlocked_by_category[category] = (
                    unlocked_by_category.get(category, 0) + 1
                )

        # Get recent unlocks
        sorted_achievements = sorted(
            user_achievements,
            key=lambda x: x.unlocked_at,
            reverse=True,
        )
        recent_unlocks = sorted_achievements[:5]

        return UserAchievementStats(
            total_unlocked=total_unlocked,
            total_available=total_available,
            total_points=total_points,
            max_points=max_points,
            completion_percentage=round(completion_percentage, 2),
            unlocked_by_category=unlocked_by_category,
            recent_unlocks=recent_unlocks,
        )

    async def get_user_points(self, user_id: str) -> int:
        """Get total achievement points for a user.

        Args:
            user_id: User's unique identifier.

        Returns:
            Total points from unlocked achievements.
        """
        stats = await self.get_user_achievement_stats(user_id, include_hidden=True)
        return stats.total_points

    # =========================================================================
    # Available Achievements
    # =========================================================================

    async def get_available_achievements(
        self,
        user_id: str,
        include_hidden: bool = False,
        category: Optional[str] = None,
    ) -> List[AchievementDefinition]:
        """Get achievements available for a user to unlock.

        Args:
            user_id: User's unique identifier.
            include_hidden: Whether to include hidden achievements.
            category: Filter by category (optional).

        Returns:
            List of achievements the user hasn't unlocked yet.
        """
        # Get user's unlocked achievements
        user_achievements = await self.get_user_achievements(user_id)
        unlocked_ids = {ua.achievement_id for ua in user_achievements}

        # Get all active achievements
        if category:
            all_achievements = await self._achievement_repository.get_by_category(
                category
            )
        else:
            all_achievements = await self._achievement_repository.list_all()

        # Filter to available achievements
        available = []
        for achievement in all_achievements:
            if not achievement.is_active:
                continue
            if achievement.id in unlocked_ids:
                continue
            if not include_hidden and achievement.is_hidden:
                continue
            available.append(achievement)

        return available

    async def get_all_achievements(
        self,
        include_hidden: bool = False,
        include_inactive: bool = False,
    ) -> List[AchievementDefinition]:
        """Get all achievement definitions.

        Args:
            include_hidden: Whether to include hidden achievements.
            include_inactive: Whether to include inactive achievements.

        Returns:
            List of achievement definitions.
        """
        all_achievements = await self._achievement_repository.list_all()

        filtered = all_achievements
        if not include_inactive:
            filtered = [a for a in filtered if a.is_active]
        if not include_hidden:
            filtered = [a for a in filtered if not a.is_hidden]

        return filtered

    async def get_achievement(
        self,
        achievement_id: str,
    ) -> Optional[AchievementDefinition]:
        """Get an achievement definition by ID.

        Args:
            achievement_id: Achievement's unique identifier.

        Returns:
            AchievementDefinition if found, None otherwise.
        """
        return await self._achievement_repository.get_by_id(achievement_id)

    async def require_achievement(
        self,
        achievement_id: str,
    ) -> AchievementDefinition:
        """Get an achievement definition, raising error if not found.

        Args:
            achievement_id: Achievement's unique identifier.

        Returns:
            AchievementDefinition.

        Raises:
            AchievementNotFoundError: If achievement doesn't exist.
        """
        achievement = await self.get_achievement(achievement_id)
        if achievement is None:
            raise AchievementNotFoundError(achievement_id)
        return achievement

    # =========================================================================
    # Progress Tracking
    # =========================================================================

    async def update_progress(
        self,
        user_id: str,
        achievement_id: str,
        progress: int,
        auto_unlock: bool = True,
        context: Optional[Dict[str, Any]] = None,
    ) -> AchievementProgressResult:
        """Update progress for an achievement.

        Some achievements require multiple steps to complete. This method
        allows tracking progress toward those achievements.

        Args:
            user_id: User's unique identifier.
            achievement_id: Achievement's unique identifier.
            progress: New progress value.
            auto_unlock: Automatically unlock if conditions are met.
            context: Context for condition checking.

        Returns:
            AchievementProgressResult with progress status.
        """
        # Check if already unlocked (completed)
        if await self.has_unlocked(user_id, achievement_id):
            ua = await self._user_achievement_repository.get_unlock_record(
                user_id, achievement_id
            )
            return AchievementProgressResult(
                user_achievement=ua,
                progress=progress,
                is_complete=True,
                newly_unlocked=False,
            )

        # Get achievement to check completion threshold
        achievement = await self.get_achievement(achievement_id)
        if achievement is None:
            return AchievementProgressResult(
                progress=progress,
                is_complete=False,
            )

        # Check if progress meets completion threshold
        threshold = achievement.unlock_condition.get("threshold", 0)
        is_complete = threshold > 0 and progress >= threshold

        # Auto-unlock if complete and enabled
        newly_unlocked = False
        user_achievement = None

        if is_complete and auto_unlock:
            result = await self.unlock_achievement(
                user_id=user_id,
                achievement_id=achievement_id,
                context=context,
            )
            if result.success:
                newly_unlocked = True
                user_achievement = result.user_achievement

                # Update progress on the record
                if user_achievement:
                    await self._user_achievement_repository.update_progress(
                        user_id, achievement_id, progress
                    )

        return AchievementProgressResult(
            user_achievement=user_achievement,
            progress=progress,
            is_complete=is_complete,
            newly_unlocked=newly_unlocked,
        )

    async def increment_progress(
        self,
        user_id: str,
        achievement_id: str,
        amount: int = 1,
        auto_unlock: bool = True,
        context: Optional[Dict[str, Any]] = None,
    ) -> AchievementProgressResult:
        """Increment progress for an achievement.

        Args:
            user_id: User's unique identifier.
            achievement_id: Achievement's unique identifier.
            amount: Amount to increment by.
            auto_unlock: Automatically unlock if conditions are met.
            context: Context for condition checking.

        Returns:
            AchievementProgressResult with progress status.
        """
        # Get current progress
        current_progress = await self.get_progress(user_id, achievement_id)
        new_progress = current_progress + amount

        return await self.update_progress(
            user_id=user_id,
            achievement_id=achievement_id,
            progress=new_progress,
            auto_unlock=auto_unlock,
            context=context,
        )

    async def get_progress(
        self,
        user_id: str,
        achievement_id: str,
    ) -> int:
        """Get current progress for an achievement.

        Args:
            user_id: User's unique identifier.
            achievement_id: Achievement's unique identifier.

        Returns:
            Current progress value (0 if not started).
        """
        record = await self._user_achievement_repository.get_unlock_record(
            user_id, achievement_id
        )
        if record and record.progress is not None:
            return record.progress
        return 0

    # =========================================================================
    # Bulk Operations
    # =========================================================================

    async def unlock_all_achievements(
        self,
        user_id: str,
        actor_id: Optional[str] = None,
    ) -> List[AchievementUnlockResult]:
        """Unlock all achievements for a user.

        This is an administrative function for developer use.

        Args:
            user_id: User's unique identifier.
            actor_id: ID of user performing the action (for audit).

        Returns:
            List of AchievementUnlockResult for each achievement.
        """
        all_achievements = await self._achievement_repository.list_all()
        results = []

        for achievement in all_achievements:
            if achievement.is_active:
                result = await self.force_unlock_achievement(
                    user_id=user_id,
                    achievement_id=achievement.id,
                    actor_id=actor_id,
                )
                results.append(result)

        return results

    async def revoke_achievement(
        self,
        user_id: str,
        achievement_id: str,
        actor_id: Optional[str] = None,
    ) -> bool:
        """Revoke an achievement from a user.

        This is an administrative function for developer use.

        Args:
            user_id: User's unique identifier.
            achievement_id: Achievement's unique identifier.
            actor_id: ID of user performing the action (for audit).

        Returns:
            True if revoked, False if not unlocked.
        """
        # Check if unlocked
        if not await self.has_unlocked(user_id, achievement_id):
            return False

        # Get record for audit
        record = await self._user_achievement_repository.get_unlock_record(
            user_id, achievement_id
        )
        if not record:
            return False

        # Delete the unlock record
        deleted = await self._user_achievement_repository.delete(record.id)

        if deleted:
            # Log audit event
            achievement = await self.get_achievement(achievement_id)
            await self._log_audit_event(
                event_type=AuditEventType.ACHIEVEMENT_REVOKED,
                action=AuditAction.DELETE,
                actor_id=actor_id,
                target_id=record.id,
                target_type="user_achievement",
                details={
                    "user_id": user_id,
                    "achievement_id": achievement_id,
                    "achievement_name": achievement.name if achievement else "",
                },
                old_value=record.to_dict(),
            )

        return deleted

    async def revoke_all_achievements(
        self,
        user_id: str,
        actor_id: Optional[str] = None,
    ) -> int:
        """Revoke all achievements from a user.

        Args:
            user_id: User's unique identifier.
            actor_id: ID of user performing the action (for audit).

        Returns:
            Number of achievements revoked.
        """
        user_achievements = await self.get_user_achievements(user_id)
        revoked_count = 0

        for ua in user_achievements:
            if await self.revoke_achievement(
                user_id=user_id,
                achievement_id=ua.achievement_id,
                actor_id=actor_id,
            ):
                revoked_count += 1

        return revoked_count

    # =========================================================================
    # Statistics
    # =========================================================================

    async def get_global_statistics(self) -> Dict[str, Any]:
        """Get global achievement statistics.

        Returns:
            Dictionary containing:
            - total_achievements: Total achievement definitions
            - active_achievements: Active achievement definitions
            - total_unlocks: Total unlock records
            - unique_users: Users with at least one unlock
            - most_unlocked: Most commonly unlocked achievement
            - least_unlocked: Least commonly unlocked achievement
            - total_points_available: Total points possible
        """
        all_achievements = await self._achievement_repository.list_all()
        all_unlocks = await self._user_achievement_repository.list_all()

        active_achievements = [a for a in all_achievements if a.is_active]

        # Count unlocks per achievement
        unlock_counts: Dict[str, int] = {}
        unique_users: Set[str] = set()

        for unlock in all_unlocks:
            unlock_counts[unlock.achievement_id] = (
                unlock_counts.get(unlock.achievement_id, 0) + 1
            )
            unique_users.add(unlock.user_id)

        # Find most and least unlocked
        most_unlocked = None
        least_unlocked = None

        if unlock_counts:
            most_unlocked_id = max(unlock_counts, key=unlock_counts.get)  # type: ignore
            least_unlocked_id = min(unlock_counts, key=unlock_counts.get)  # type: ignore
            most_unlocked = await self.get_achievement(most_unlocked_id)
            least_unlocked = await self.get_achievement(least_unlocked_id)

        total_points = sum(a.points for a in active_achievements)

        return {
            "total_achievements": len(all_achievements),
            "active_achievements": len(active_achievements),
            "total_unlocks": len(all_unlocks),
            "unique_users": len(unique_users),
            "most_unlocked": most_unlocked.name if most_unlocked else None,
            "most_unlocked_count": max(unlock_counts.values()) if unlock_counts else 0,
            "least_unlocked": least_unlocked.name if least_unlocked else None,
            "least_unlocked_count": min(unlock_counts.values()) if unlock_counts else 0,
            "total_points_available": total_points,
        }

    async def get_achievement_leaderboard(
        self,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Get leaderboard of users with most achievements.

        Args:
            limit: Maximum number of users to return.

        Returns:
            List of dicts with user_id, count, and points.
        """
        all_achievements = await self._achievement_repository.list_all()
        achievement_points = {a.id: a.points for a in all_achievements}

        all_unlocks = await self._user_achievement_repository.list_all()

        # Calculate per-user stats
        user_stats: Dict[str, Dict[str, int]] = {}
        for unlock in all_unlocks:
            if unlock.user_id not in user_stats:
                user_stats[unlock.user_id] = {"count": 0, "points": 0}
            user_stats[unlock.user_id]["count"] += 1
            user_stats[unlock.user_id]["points"] += achievement_points.get(
                unlock.achievement_id, 0
            )

        # Sort by points, then count
        leaderboard = [
            {"user_id": user_id, **stats} for user_id, stats in user_stats.items()
        ]
        leaderboard.sort(key=lambda x: (-x["points"], -x["count"]))

        return leaderboard[:limit]

    # =========================================================================
    # Audit Logging
    # =========================================================================

    async def _log_audit_event(
        self,
        event_type: str,
        action: str,
        actor_id: Optional[str],
        target_id: Optional[str],
        target_type: str,
        details: Optional[Dict[str, Any]] = None,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
    ) -> Optional[str]:
        """Log an audit event.

        Args:
            event_type: Type of event.
            action: Action performed.
            actor_id: ID of user who performed the action.
            target_id: ID of affected entity.
            target_type: Type of affected entity.
            details: Additional event details.
            old_value: Previous state (for updates).
            new_value: New state (for updates).

        Returns:
            Audit entry ID if logged, None if audit repository not available.
        """
        if self._audit_repository is None:
            return None

        entry = AuditEntry.create(
            event_type=event_type,
            action=action,
            actor_id=actor_id,
            target_id=target_id,
            target_type=target_type,
            details=details,
            old_value=old_value,
            new_value=new_value,
        )

        logged_entry = await self._audit_repository.log_event(entry)
        return logged_entry.id

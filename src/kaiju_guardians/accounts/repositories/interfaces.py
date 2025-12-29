"""Repository interfaces for accounts system.

This module defines abstract base classes for repository implementations.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional

from kaiju_guardians.accounts.models import (
    AchievementDefinition,
    AuditEntry,
    FeatureFlag,
    Role,
    Session,
    User,
    UserAchievement,
    UserRole,
)


class IUserRepository(ABC):
    """Abstract interface for user repository."""

    @abstractmethod
    async def get_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID.

        Args:
            user_id: User's unique identifier.

        Returns:
            User if found, None otherwise.
        """
        pass

    @abstractmethod
    async def get_by_username(self, username: str) -> Optional[User]:
        """Get user by username.

        Args:
            username: Username to search for.

        Returns:
            User if found, None otherwise.
        """
        pass

    @abstractmethod
    async def create(self, user: User) -> User:
        """Create a new user.

        Args:
            user: User to create.

        Returns:
            Created user.
        """
        pass

    @abstractmethod
    async def update(self, user: User) -> User:
        """Update an existing user.

        Args:
            user: User with updated data.

        Returns:
            Updated user.
        """
        pass

    @abstractmethod
    async def delete(self, user_id: str) -> bool:
        """Delete a user.

        Args:
            user_id: User to delete.

        Returns:
            True if deleted, False if not found.
        """
        pass

    @abstractmethod
    async def list_all(self) -> List[User]:
        """List all users.

        Returns:
            List of all users.
        """
        pass

    @abstractmethod
    async def search(self, query: str) -> List[User]:
        """Search users by username.

        Args:
            query: Search query.

        Returns:
            List of matching users.
        """
        pass

    @abstractmethod
    async def exists(self, user_id: str) -> bool:
        """Check if a user exists.

        Args:
            user_id: User's unique identifier.

        Returns:
            True if user exists, False otherwise.
        """
        pass

    @abstractmethod
    async def count(self) -> int:
        """Get total number of users.

        Returns:
            Total user count.
        """
        pass


class IRoleRepository(ABC):
    """Abstract interface for role repository."""

    @abstractmethod
    async def get_by_id(self, role_id: str) -> Optional[Role]:
        """Get role by ID.

        Args:
            role_id: Role's unique identifier.

        Returns:
            Role if found, None otherwise.
        """
        pass

    @abstractmethod
    async def get_by_name(self, name: str) -> Optional[Role]:
        """Get role by name.

        Args:
            name: Role name to search for.

        Returns:
            Role if found, None otherwise.
        """
        pass

    @abstractmethod
    async def create(self, role: Role) -> Role:
        """Create a new role.

        Args:
            role: Role to create.

        Returns:
            Created role.
        """
        pass

    @abstractmethod
    async def update(self, role: Role) -> Role:
        """Update an existing role.

        Args:
            role: Role with updated data.

        Returns:
            Updated role.
        """
        pass

    @abstractmethod
    async def delete(self, role_id: str) -> bool:
        """Delete a role.

        Args:
            role_id: Role to delete.

        Returns:
            True if deleted, False if not found or protected.
        """
        pass

    @abstractmethod
    async def list_all(self) -> List[Role]:
        """List all roles.

        Returns:
            List of all roles.
        """
        pass

    @abstractmethod
    async def exists(self, role_id: str) -> bool:
        """Check if a role exists.

        Args:
            role_id: Role's unique identifier.

        Returns:
            True if role exists, False otherwise.
        """
        pass


class IUserRoleRepository(ABC):
    """Abstract interface for user-role repository."""

    @abstractmethod
    async def assign_role(
        self, user_id: str, role_id: str, assigned_by: Optional[str] = None
    ) -> UserRole:
        """Assign a role to a user.

        Args:
            user_id: User's unique identifier.
            role_id: Role's unique identifier.
            assigned_by: User who assigned the role.

        Returns:
            UserRole assignment.
        """
        pass

    @abstractmethod
    async def remove_role(self, user_id: str, role_id: str) -> bool:
        """Remove a role from a user.

        Args:
            user_id: User's unique identifier.
            role_id: Role's unique identifier.

        Returns:
            True if removed, False if not found.
        """
        pass

    @abstractmethod
    async def get_user_roles(self, user_id: str) -> List[Role]:
        """Get all roles for a user.

        Args:
            user_id: User's unique identifier.

        Returns:
            List of roles.
        """
        pass

    @abstractmethod
    async def get_users_with_role(self, role_id: str) -> List[User]:
        """Get all users with a specific role.

        Args:
            role_id: Role's unique identifier.

        Returns:
            List of users.
        """
        pass

    @abstractmethod
    async def list_all(self) -> List[UserRole]:
        """List all user-role assignments.

        Returns:
            List of all assignments.
        """
        pass

    @abstractmethod
    async def has_role(self, user_id: str, role_id: str) -> bool:
        """Check if a user has a specific role.

        Args:
            user_id: User's unique identifier.
            role_id: Role's unique identifier.

        Returns:
            True if user has the role, False otherwise.
        """
        pass


class IAchievementRepository(ABC):
    """Abstract interface for achievement definition repository."""

    @abstractmethod
    async def get_by_id(self, achievement_id: str) -> Optional[AchievementDefinition]:
        """Get achievement by ID.

        Args:
            achievement_id: Achievement's unique identifier.

        Returns:
            Achievement if found, None otherwise.
        """
        pass

    @abstractmethod
    async def create(self, achievement: AchievementDefinition) -> AchievementDefinition:
        """Create a new achievement.

        Args:
            achievement: Achievement to create.

        Returns:
            Created achievement.
        """
        pass

    @abstractmethod
    async def update(self, achievement: AchievementDefinition) -> AchievementDefinition:
        """Update an existing achievement.

        Args:
            achievement: Achievement with updated data.

        Returns:
            Updated achievement.
        """
        pass

    @abstractmethod
    async def delete(self, achievement_id: str) -> bool:
        """Delete an achievement.

        Args:
            achievement_id: Achievement to delete.

        Returns:
            True if deleted, False if not found.
        """
        pass

    @abstractmethod
    async def list_all(self) -> List[AchievementDefinition]:
        """List all achievements.

        Returns:
            List of all achievements.
        """
        pass

    @abstractmethod
    async def get_by_category(self, category: str) -> List[AchievementDefinition]:
        """Get achievements by category.

        Args:
            category: Achievement category.

        Returns:
            List of achievements in the category.
        """
        pass


class IUserAchievementRepository(ABC):
    """Abstract interface for user achievement repository."""

    @abstractmethod
    async def unlock_achievement(
        self,
        user_id: str,
        achievement_id: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> UserAchievement:
        """Unlock an achievement for a user.

        Args:
            user_id: User's unique identifier.
            achievement_id: Achievement's unique identifier.
            metadata: Additional unlock data.

        Returns:
            UserAchievement record.
        """
        pass

    @abstractmethod
    async def get_user_achievements(self, user_id: str) -> List[UserAchievement]:
        """Get all achievements for a user.

        Args:
            user_id: User's unique identifier.

        Returns:
            List of user achievements.
        """
        pass

    @abstractmethod
    async def has_unlocked(self, user_id: str, achievement_id: str) -> bool:
        """Check if user has unlocked an achievement.

        Args:
            user_id: User's unique identifier.
            achievement_id: Achievement's unique identifier.

        Returns:
            True if unlocked, False otherwise.
        """
        pass

    @abstractmethod
    async def list_all(self) -> List[UserAchievement]:
        """List all user achievements.

        Returns:
            List of all user achievements.
        """
        pass


class ISessionRepository(ABC):
    """Abstract interface for session repository."""

    @abstractmethod
    async def get_by_id(self, session_id: str) -> Optional[Session]:
        """Get session by ID.

        Args:
            session_id: Session's unique identifier.

        Returns:
            Session if found, None otherwise.
        """
        pass

    @abstractmethod
    async def create_session(
        self, user_id: str, metadata: Optional[Dict[str, Any]] = None
    ) -> Session:
        """Create a new session.

        Args:
            user_id: User's unique identifier.
            metadata: Session metadata.

        Returns:
            Created session.
        """
        pass

    @abstractmethod
    async def end_session(self, session_id: str) -> Optional[Session]:
        """End a session.

        Args:
            session_id: Session to end.

        Returns:
            Ended session if found, None otherwise.
        """
        pass

    @abstractmethod
    async def get_active_session(self, user_id: str) -> Optional[Session]:
        """Get user's active session.

        Args:
            user_id: User's unique identifier.

        Returns:
            Active session if found, None otherwise.
        """
        pass

    @abstractmethod
    async def get_user_sessions(self, user_id: str) -> List[Session]:
        """Get all sessions for a user.

        Args:
            user_id: User's unique identifier.

        Returns:
            List of sessions.
        """
        pass

    @abstractmethod
    async def list_all(self) -> List[Session]:
        """List all sessions.

        Returns:
            List of all sessions.
        """
        pass


class IFeatureFlagRepository(ABC):
    """Abstract interface for feature flag repository."""

    @abstractmethod
    async def get_by_id(self, flag_id: str) -> Optional[FeatureFlag]:
        """Get feature flag by ID.

        Args:
            flag_id: Flag's unique identifier.

        Returns:
            Feature flag if found, None otherwise.
        """
        pass

    @abstractmethod
    async def get_by_name(self, name: str) -> Optional[FeatureFlag]:
        """Get feature flag by name.

        Args:
            name: Flag name to search for.

        Returns:
            Feature flag if found, None otherwise.
        """
        pass

    @abstractmethod
    async def create(self, flag: FeatureFlag) -> FeatureFlag:
        """Create a new feature flag.

        Args:
            flag: Feature flag to create.

        Returns:
            Created flag.
        """
        pass

    @abstractmethod
    async def update(self, flag: FeatureFlag) -> FeatureFlag:
        """Update an existing feature flag.

        Args:
            flag: Feature flag with updated data.

        Returns:
            Updated flag.
        """
        pass

    @abstractmethod
    async def delete(self, flag_id: str) -> bool:
        """Delete a feature flag.

        Args:
            flag_id: Flag to delete.

        Returns:
            True if deleted, False if not found.
        """
        pass

    @abstractmethod
    async def list_all(self) -> List[FeatureFlag]:
        """List all feature flags.

        Returns:
            List of all flags.
        """
        pass

    @abstractmethod
    async def is_enabled(self, flag_id: str) -> bool:
        """Check if a feature flag is enabled.

        Args:
            flag_id: Flag's unique identifier.

        Returns:
            True if enabled, False if not found or disabled.
        """
        pass

    @abstractmethod
    async def toggle(
        self, flag_id: str, modified_by: Optional[str] = None
    ) -> Optional[FeatureFlag]:
        """Toggle a feature flag.

        Args:
            flag_id: Flag to toggle.
            modified_by: User who toggled the flag.

        Returns:
            Toggled flag if found, None otherwise.
        """
        pass


class IAuditRepository(ABC):
    """Abstract interface for audit repository."""

    @abstractmethod
    async def log_event(self, entry: AuditEntry) -> AuditEntry:
        """Log an audit event.

        Args:
            entry: Audit entry to log.

        Returns:
            Logged entry.
        """
        pass

    @abstractmethod
    async def get_entries(
        self, filters: Optional[Dict[str, Any]] = None, limit: int = 100
    ) -> List[AuditEntry]:
        """Get audit entries with optional filters.

        Args:
            filters: Optional filters (actor_id, target_type, event_type, etc.).
            limit: Maximum number of entries to return.

        Returns:
            List of audit entries.
        """
        pass

    @abstractmethod
    async def get_by_actor(self, actor_id: str, limit: int = 100) -> List[AuditEntry]:
        """Get audit entries by actor.

        Args:
            actor_id: Actor's unique identifier.
            limit: Maximum number of entries.

        Returns:
            List of audit entries.
        """
        pass

    @abstractmethod
    async def get_by_target(self, target_id: str, limit: int = 100) -> List[AuditEntry]:
        """Get audit entries by target.

        Args:
            target_id: Target's unique identifier.
            limit: Maximum number of entries.

        Returns:
            List of audit entries.
        """
        pass

    @abstractmethod
    async def get_user_activity(
        self, user_id: str, limit: int = 50
    ) -> List[AuditEntry]:
        """Get audit entries for a user (as actor).

        Args:
            user_id: User's unique identifier.
            limit: Maximum number of entries.

        Returns:
            List of audit entries.
        """
        pass

    @abstractmethod
    async def count(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """Get total number of audit entries.

        Args:
            filters: Optional filters to apply.

        Returns:
            Total entry count matching filters.
        """
        pass

    @abstractmethod
    async def get_by_event_type(
        self, event_type: str, limit: int = 100
    ) -> List[AuditEntry]:
        """Get audit entries by event type.

        Args:
            event_type: Type of audit event.
            limit: Maximum number of entries.

        Returns:
            List of audit entries.
        """
        pass

    @abstractmethod
    async def get_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
        limit: int = 100,
    ) -> List[AuditEntry]:
        """Get audit entries within a date range.

        Args:
            start_date: Start of date range (inclusive).
            end_date: End of date range (inclusive).
            limit: Maximum number of entries.

        Returns:
            List of audit entries within the date range.
        """
        pass

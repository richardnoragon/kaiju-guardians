"""Tests for AuditService.

This module tests the AuditService class which provides audit logging
functionality for the Kaiju Guardians accounts system.

Test Categories:
    - Initialization tests
    - Event logging tests (log_event and specific log methods)
    - Query tests (get_by_id, get_by_actor, get_by_target, etc.)
    - Statistics tests
    - Cleanup/maintenance tests

Implementation Notes (2025-01-14):
    - Tests use standard pytest fixtures
    - Uses Mock repository to test service in isolation
    - Validates both happy path and error handling
    - Test file aligned with actual audit_service.py implementation
    - Uses valid UUID format for actor_id and target_id (36 characters)
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from unittest.mock import MagicMock, Mock, patch

import pytest

from kaiju_guardians.accounts.exceptions import (
    AuditLogError,
    AuditQueryError,
    AuditValidationError,
)
from kaiju_guardians.accounts.models.audit import (
    AuditAction,
    AuditEntry,
    AuditEventType,
)
from kaiju_guardians.accounts.services.audit_service import (
    AuditQueryResult,
    AuditService,
    AuditServiceError,
    AuditStatistics,
)


def _utcnow() -> datetime:
    """Get current UTC time with timezone info."""
    return datetime.now(timezone.utc)


# Valid UUID format constants for testing (36 characters each)
ADMIN_ID = "admin-00-00-00-00-00-00-00-00-00"  # 36 chars
USER_ID = "user0-00-00-00-00-00-00-00-00-00"  # 36 chars
USER_001 = "user1-00-00-00-00-00-00-00-00-00"  # 36 chars
ROLE_ID = "role0-00-00-00-00-00-00-00-00-00"  # 36 chars
FEATURE_ID = "feat0-00-00-00-00-00-00-00-00-00"  # 36 chars
ACHIEV_ID = "achiv-00-00-00-00-00-00-00-00-00"  # 36 chars
SESSION_ID = "sess0-00-00-00-00-00-00-00-00-00"  # 36 chars


# =============================================================================
# Fixtures
# =============================================================================


@pytest.fixture
def mock_repository():
    """Create a mock audit repository with all required methods."""
    repo = MagicMock()

    # Set up default return values for all repository methods
    repo.save = MagicMock(side_effect=lambda entry: entry)
    repo.find_by_id = MagicMock(return_value=None)
    repo.find_by_actor = MagicMock(return_value=[])
    repo.find_by_target = MagicMock(return_value=[])
    repo.find_by_event_type = MagicMock(return_value=[])
    repo.find_by_date_range = MagicMock(return_value=[])
    repo.find_recent = MagicMock(return_value=[])
    repo.find_all = MagicMock(return_value=[])
    repo.search = MagicMock(return_value=[])
    repo.count = MagicMock(return_value=0)
    repo.delete_before_date = MagicMock(return_value=0)

    return repo


@pytest.fixture
def service(mock_repository):
    """Create an AuditService instance with mock repository."""
    return AuditService(mock_repository)


@pytest.fixture
def sample_audit_entry():
    """Create a sample audit entry for testing."""
    return AuditEntry.create(
        event_type=AuditEventType.USER_CREATED,
        action=AuditAction.CREATE,
        actor_id=ADMIN_ID,
        target_id=USER_ID,
        target_type="user",
        details={"username": "testuser"},
    )


@pytest.fixture
def sample_entries():
    """Create a list of sample audit entries for testing."""
    return [
        AuditEntry.create(
            event_type=AuditEventType.USER_CREATED,
            action=AuditAction.CREATE,
            actor_id=ADMIN_ID,
            target_id=USER_001,
            target_type="user",
            details={"username": "user1"},
        ),
        AuditEntry.create(
            event_type=AuditEventType.USER_LOGIN,
            action=AuditAction.LOGIN,
            actor_id=USER_001,
            target_id=USER_001,
            target_type="user",
            details={"ip": "192.168.1.1"},
        ),
        AuditEntry.create(
            event_type=AuditEventType.ROLE_ASSIGNED,
            action=AuditAction.ASSIGN,
            actor_id=ADMIN_ID,
            target_id=USER_001,
            target_type="user_role",
            details={"role_id": ROLE_ID},
        ),
    ]


# =============================================================================
# Initialization Tests
# =============================================================================


class TestAuditServiceInitialization:
    """Tests for AuditService initialization."""

    def test_initialization_with_repository(self, mock_repository):
        """Test that AuditService initializes correctly with repository."""
        service = AuditService(mock_repository)
        assert service.repository == mock_repository

    def test_initialization_stores_repository(self, mock_repository):
        """Test that repository is stored for later use."""
        service = AuditService(mock_repository)
        assert hasattr(service, "repository")
        assert service.repository is mock_repository


# =============================================================================
# Event Logging Tests
# =============================================================================


class TestLogEvent:
    """Tests for the log_event method."""

    def test_log_event_success(self, service, mock_repository):
        """Test successful event logging."""
        entry = AuditEntry.create(
            event_type=AuditEventType.USER_CREATED,
            action=AuditAction.CREATE,
            actor_id=ADMIN_ID,
            target_id=USER_ID,
            target_type="user",
        )
        mock_repository.save.return_value = entry

        result = service.log_event(
            event_type=AuditEventType.USER_CREATED,
            action=AuditAction.CREATE,
            actor_id=ADMIN_ID,
            target_id=USER_ID,
            target_type="user",
        )

        assert result.event_type == AuditEventType.USER_CREATED
        assert result.action == AuditAction.CREATE
        mock_repository.save.assert_called_once()

    def test_log_event_with_details(self, service, mock_repository):
        """Test event logging with additional details."""
        entry = AuditEntry.create(
            event_type=AuditEventType.USER_UPDATED,
            action=AuditAction.UPDATE,
            actor_id=ADMIN_ID,
            target_id=USER_ID,
            target_type="user",
            details={"field": "email", "old_value": "old@test.com"},
        )
        mock_repository.save.return_value = entry

        result = service.log_event(
            event_type=AuditEventType.USER_UPDATED,
            action=AuditAction.UPDATE,
            actor_id=ADMIN_ID,
            target_id=USER_ID,
            target_type="user",
            details={"field": "email", "old_value": "old@test.com"},
        )

        assert result.details["field"] == "email"

    def test_log_event_with_old_new_values(self, service, mock_repository):
        """Test event logging with old and new values for updates."""
        entry = AuditEntry.create(
            event_type=AuditEventType.USER_UPDATED,
            action=AuditAction.UPDATE,
            actor_id=ADMIN_ID,
            target_id=USER_ID,
            target_type="user",
            old_value={"email": "old@test.com"},
            new_value={"email": "new@test.com"},
        )
        mock_repository.save.return_value = entry

        result = service.log_event(
            event_type=AuditEventType.USER_UPDATED,
            action=AuditAction.UPDATE,
            actor_id=ADMIN_ID,
            target_id=USER_ID,
            target_type="user",
            old_value={"email": "old@test.com"},
            new_value={"email": "new@test.com"},
        )

        assert result.old_value == {"email": "old@test.com"}
        assert result.new_value == {"email": "new@test.com"}

    def test_log_event_system_action_no_actor(self, service, mock_repository):
        """Test logging system action without actor."""
        entry = AuditEntry.create(
            event_type=AuditEventType.SYSTEM_STARTUP,
            action=AuditAction.EXECUTE,
            actor_id=None,
        )
        mock_repository.save.return_value = entry

        result = service.log_event(
            event_type=AuditEventType.SYSTEM_STARTUP,
            action=AuditAction.EXECUTE,
            actor_id=None,
        )

        assert result.actor_id is None
        assert result.is_system_action()

    def test_log_event_repository_error(self, service, mock_repository):
        """Test handling repository save errors."""
        mock_repository.save.side_effect = Exception("Database error")

        with pytest.raises(AuditLogError) as exc_info:
            service.log_event(
                event_type=AuditEventType.USER_CREATED,
                action=AuditAction.CREATE,
                actor_id=ADMIN_ID,
                target_id=USER_ID,
                target_type="user",
            )

        assert "Failed to save audit entry" in str(exc_info.value)


# =============================================================================
# Specific Log Method Tests
# =============================================================================


class TestLogUserMethods:
    """Tests for user-related log methods."""

    def test_log_user_created(self, service, mock_repository):
        """Test logging user creation."""
        entry = AuditEntry.create(
            event_type=AuditEventType.USER_CREATED,
            action=AuditAction.CREATE,
            actor_id=ADMIN_ID,
            target_id=USER_ID,
            target_type="user",
        )
        mock_repository.save.return_value = entry

        result = service.log_user_created(
            user_id=USER_ID,
            actor_id=ADMIN_ID,
            details={"username": "newuser"},
        )

        assert result.event_type == AuditEventType.USER_CREATED
        assert result.action == AuditAction.CREATE
        assert result.target_id == USER_ID

    def test_log_user_created_self_registration(self, service, mock_repository):
        """Test logging user self-registration (no actor)."""
        entry = AuditEntry.create(
            event_type=AuditEventType.USER_CREATED,
            action=AuditAction.CREATE,
            actor_id=None,
            target_id=USER_ID,
            target_type="user",
        )
        mock_repository.save.return_value = entry

        result = service.log_user_created(
            user_id=USER_ID,
            actor_id=None,
        )

        assert result.actor_id is None

    def test_log_user_updated(self, service, mock_repository):
        """Test logging user update."""
        entry = AuditEntry.create(
            event_type=AuditEventType.USER_UPDATED,
            action=AuditAction.UPDATE,
            actor_id=USER_ID,
            target_id=USER_ID,
            target_type="user",
        )
        mock_repository.save.return_value = entry

        result = service.log_user_updated(
            user_id=USER_ID,
            actor_id=USER_ID,
            old_value={"email": "old@test.com"},
            new_value={"email": "new@test.com"},
        )

        assert result.event_type == AuditEventType.USER_UPDATED
        assert result.action == AuditAction.UPDATE

    def test_log_user_deleted(self, service, mock_repository):
        """Test logging user deletion."""
        entry = AuditEntry.create(
            event_type=AuditEventType.USER_DELETED,
            action=AuditAction.DELETE,
            actor_id=ADMIN_ID,
            target_id=USER_ID,
            target_type="user",
        )
        mock_repository.save.return_value = entry

        result = service.log_user_deleted(
            user_id=USER_ID,
            actor_id=ADMIN_ID,
        )

        assert result.event_type == AuditEventType.USER_DELETED
        assert result.action == AuditAction.DELETE

    def test_log_user_login(self, service, mock_repository):
        """Test logging user login."""
        entry = AuditEntry.create(
            event_type=AuditEventType.USER_LOGIN,
            action=AuditAction.LOGIN,
            actor_id=USER_ID,
            target_id=USER_ID,
            target_type="user",
        )
        mock_repository.save.return_value = entry

        result = service.log_user_login(
            user_id=USER_ID,
            details={"ip": "192.168.1.1"},
        )

        assert result.event_type == AuditEventType.USER_LOGIN
        assert result.action == AuditAction.LOGIN
        assert result.actor_id == result.target_id

    def test_log_user_logout(self, service, mock_repository):
        """Test logging user logout."""
        entry = AuditEntry.create(
            event_type=AuditEventType.USER_LOGOUT,
            action=AuditAction.LOGOUT,
            actor_id=USER_ID,
            target_id=USER_ID,
            target_type="user",
        )
        mock_repository.save.return_value = entry

        result = service.log_user_logout(user_id=USER_ID)

        assert result.event_type == AuditEventType.USER_LOGOUT
        assert result.action == AuditAction.LOGOUT


class TestLogRoleMethods:
    """Tests for role-related log methods."""

    def test_log_role_created(self, service, mock_repository):
        """Test logging role creation."""
        entry = AuditEntry.create(
            event_type=AuditEventType.ROLE_CREATED,
            action=AuditAction.CREATE,
            actor_id=ADMIN_ID,
            target_id=ROLE_ID,
            target_type="role",
        )
        mock_repository.save.return_value = entry

        result = service.log_role_created(
            role_id=ROLE_ID,
            actor_id=ADMIN_ID,
            details={"name": "Moderator"},
        )

        assert result.event_type == AuditEventType.ROLE_CREATED

    def test_log_role_updated(self, service, mock_repository):
        """Test logging role update."""
        entry = AuditEntry.create(
            event_type=AuditEventType.ROLE_UPDATED,
            action=AuditAction.UPDATE,
            actor_id=ADMIN_ID,
            target_id=ROLE_ID,
            target_type="role",
        )
        mock_repository.save.return_value = entry

        result = service.log_role_updated(
            role_id=ROLE_ID,
            actor_id=ADMIN_ID,
        )

        assert result.event_type == AuditEventType.ROLE_UPDATED

    def test_log_role_deleted(self, service, mock_repository):
        """Test logging role deletion."""
        entry = AuditEntry.create(
            event_type=AuditEventType.ROLE_DELETED,
            action=AuditAction.DELETE,
            actor_id=ADMIN_ID,
            target_id=ROLE_ID,
            target_type="role",
        )
        mock_repository.save.return_value = entry

        result = service.log_role_deleted(
            role_id=ROLE_ID,
            actor_id=ADMIN_ID,
        )

        assert result.event_type == AuditEventType.ROLE_DELETED

    def test_log_role_assigned(self, service, mock_repository):
        """Test logging role assignment."""
        entry = AuditEntry.create(
            event_type=AuditEventType.ROLE_ASSIGNED,
            action=AuditAction.ASSIGN,
            actor_id=ADMIN_ID,
            target_id=USER_ID,
            target_type="user_role",
            details={"role_id": ROLE_ID},
        )
        mock_repository.save.return_value = entry

        result = service.log_role_assigned(
            user_id=USER_ID,
            role_id=ROLE_ID,
            actor_id=ADMIN_ID,
        )

        assert result.event_type == AuditEventType.ROLE_ASSIGNED
        assert result.action == AuditAction.ASSIGN
        assert "role_id" in result.details

    def test_log_role_removed(self, service, mock_repository):
        """Test logging role removal."""
        entry = AuditEntry.create(
            event_type=AuditEventType.ROLE_REMOVED,
            action=AuditAction.REVOKE,
            actor_id=ADMIN_ID,
            target_id=USER_ID,
            target_type="user_role",
            details={"role_id": ROLE_ID},
        )
        mock_repository.save.return_value = entry

        result = service.log_role_removed(
            user_id=USER_ID,
            role_id=ROLE_ID,
            actor_id=ADMIN_ID,
        )

        assert result.event_type == AuditEventType.ROLE_REMOVED
        assert result.action == AuditAction.REVOKE


class TestLogFeatureMethods:
    """Tests for feature flag-related log methods."""

    def test_log_feature_created(self, service, mock_repository):
        """Test logging feature flag creation."""
        entry = AuditEntry.create(
            event_type=AuditEventType.FEATURE_CREATED,
            action=AuditAction.CREATE,
            actor_id=ADMIN_ID,
            target_id=FEATURE_ID,
            target_type="feature_flag",
        )
        mock_repository.save.return_value = entry

        result = service.log_feature_created(
            feature_id=FEATURE_ID,
            actor_id=ADMIN_ID,
        )

        assert result.event_type == AuditEventType.FEATURE_CREATED

    def test_log_feature_toggled_enable(self, service, mock_repository):
        """Test logging feature flag enabling."""
        entry = AuditEntry.create(
            event_type=AuditEventType.FEATURE_TOGGLED,
            action=AuditAction.ENABLE,
            actor_id=ADMIN_ID,
            target_id=FEATURE_ID,
            target_type="feature_flag",
            details={"enabled": True},
        )
        mock_repository.save.return_value = entry

        result = service.log_feature_toggled(
            feature_id=FEATURE_ID,
            enabled=True,
            actor_id=ADMIN_ID,
        )

        assert result.event_type == AuditEventType.FEATURE_TOGGLED
        assert result.action == AuditAction.ENABLE

    def test_log_feature_toggled_disable(self, service, mock_repository):
        """Test logging feature flag disabling."""
        entry = AuditEntry.create(
            event_type=AuditEventType.FEATURE_TOGGLED,
            action=AuditAction.DISABLE,
            actor_id=ADMIN_ID,
            target_id=FEATURE_ID,
            target_type="feature_flag",
            details={"enabled": False},
        )
        mock_repository.save.return_value = entry

        result = service.log_feature_toggled(
            feature_id=FEATURE_ID,
            enabled=False,
            actor_id=ADMIN_ID,
        )

        assert result.action == AuditAction.DISABLE

    def test_log_feature_deleted(self, service, mock_repository):
        """Test logging feature flag deletion."""
        entry = AuditEntry.create(
            event_type=AuditEventType.FEATURE_DELETED,
            action=AuditAction.DELETE,
            actor_id=ADMIN_ID,
            target_id=FEATURE_ID,
            target_type="feature_flag",
        )
        mock_repository.save.return_value = entry

        result = service.log_feature_deleted(
            feature_id=FEATURE_ID,
            actor_id=ADMIN_ID,
        )

        assert result.event_type == AuditEventType.FEATURE_DELETED


class TestLogAchievementMethods:
    """Tests for achievement-related log methods."""

    def test_log_achievement_created(self, service, mock_repository):
        """Test logging achievement creation."""
        entry = AuditEntry.create(
            event_type=AuditEventType.ACHIEVEMENT_CREATED,
            action=AuditAction.CREATE,
            actor_id=ADMIN_ID,
            target_id=ACHIEV_ID,
            target_type="achievement",
        )
        mock_repository.save.return_value = entry

        result = service.log_achievement_created(
            achievement_id=ACHIEV_ID,
            actor_id=ADMIN_ID,
        )

        assert result.event_type == AuditEventType.ACHIEVEMENT_CREATED

    def test_log_achievement_unlocked(self, service, mock_repository):
        """Test logging achievement unlock."""
        entry = AuditEntry.create(
            event_type=AuditEventType.ACHIEVEMENT_UNLOCKED,
            action=AuditAction.ASSIGN,
            actor_id=USER_ID,
            target_id=USER_ID,
            target_type="user_achievement",
            details={"achievement_id": ACHIEV_ID},
        )
        mock_repository.save.return_value = entry

        result = service.log_achievement_unlocked(
            user_id=USER_ID,
            achievement_id=ACHIEV_ID,
        )

        assert result.event_type == AuditEventType.ACHIEVEMENT_UNLOCKED
        assert "achievement_id" in result.details

    def test_log_achievement_revoked(self, service, mock_repository):
        """Test logging achievement revocation."""
        entry = AuditEntry.create(
            event_type=AuditEventType.ACHIEVEMENT_REVOKED,
            action=AuditAction.REVOKE,
            actor_id=ADMIN_ID,
            target_id=USER_ID,
            target_type="user_achievement",
            details={"achievement_id": ACHIEV_ID},
        )
        mock_repository.save.return_value = entry

        result = service.log_achievement_revoked(
            user_id=USER_ID,
            achievement_id=ACHIEV_ID,
            actor_id=ADMIN_ID,
        )

        assert result.event_type == AuditEventType.ACHIEVEMENT_REVOKED
        assert result.action == AuditAction.REVOKE


class TestLogSessionMethods:
    """Tests for session-related log methods."""

    def test_log_session_started(self, service, mock_repository):
        """Test logging session start."""
        entry = AuditEntry.create(
            event_type=AuditEventType.SESSION_STARTED,
            action=AuditAction.CREATE,
            actor_id=USER_ID,
            target_id=SESSION_ID,
            target_type="session",
        )
        mock_repository.save.return_value = entry

        result = service.log_session_started(
            user_id=USER_ID,
            session_id=SESSION_ID,
        )

        assert result.event_type == AuditEventType.SESSION_STARTED
        assert result.target_id == SESSION_ID

    def test_log_session_ended(self, service, mock_repository):
        """Test logging session end."""
        entry = AuditEntry.create(
            event_type=AuditEventType.SESSION_ENDED,
            action=AuditAction.DELETE,
            actor_id=USER_ID,
            target_id=SESSION_ID,
            target_type="session",
        )
        mock_repository.save.return_value = entry

        result = service.log_session_ended(
            user_id=USER_ID,
            session_id=SESSION_ID,
        )

        assert result.event_type == AuditEventType.SESSION_ENDED


class TestLogSystemMethods:
    """Tests for system-related log methods."""

    def test_log_debug_command(self, service, mock_repository):
        """Test logging debug command execution."""
        entry = AuditEntry.create(
            event_type=AuditEventType.DEBUG_COMMAND,
            action=AuditAction.EXECUTE,
            actor_id=ADMIN_ID,
            details={"command": "debug_mode on"},
        )
        mock_repository.save.return_value = entry

        result = service.log_debug_command(
            command="debug_mode on",
            actor_id=ADMIN_ID,
        )

        assert result.event_type == AuditEventType.DEBUG_COMMAND
        assert "command" in result.details

    def test_log_admin_action(self, service, mock_repository):
        """Test logging admin action."""
        entry = AuditEntry.create(
            event_type=AuditEventType.ADMIN_ACTION,
            action=AuditAction.EXECUTE,
            actor_id=ADMIN_ID,
            details={"action": "clear_cache"},
        )
        mock_repository.save.return_value = entry

        result = service.log_admin_action(
            action="clear_cache",
            actor_id=ADMIN_ID,
        )

        assert result.event_type == AuditEventType.ADMIN_ACTION

    def test_log_system_startup(self, service, mock_repository):
        """Test logging system startup."""
        entry = AuditEntry.create(
            event_type=AuditEventType.SYSTEM_STARTUP,
            action=AuditAction.EXECUTE,
            actor_id=None,
            details={"version": "1.0.0"},
        )
        mock_repository.save.return_value = entry

        result = service.log_system_startup(details={"version": "1.0.0"})

        assert result.event_type == AuditEventType.SYSTEM_STARTUP
        assert result.actor_id is None

    def test_log_system_shutdown(self, service, mock_repository):
        """Test logging system shutdown."""
        entry = AuditEntry.create(
            event_type=AuditEventType.SYSTEM_SHUTDOWN,
            action=AuditAction.EXECUTE,
            actor_id=None,
        )
        mock_repository.save.return_value = entry

        result = service.log_system_shutdown()

        assert result.event_type == AuditEventType.SYSTEM_SHUTDOWN

    def test_log_data_migration(self, service, mock_repository):
        """Test logging data migration."""
        entry = AuditEntry.create(
            event_type=AuditEventType.DATA_MIGRATION,
            action=AuditAction.EXECUTE,
            details={"migration": "v1_to_v2"},
        )
        mock_repository.save.return_value = entry

        result = service.log_data_migration(
            migration_name="v1_to_v2",
        )

        assert result.event_type == AuditEventType.DATA_MIGRATION
        assert result.details["migration"] == "v1_to_v2"


# =============================================================================
# Query Method Tests
# =============================================================================


class TestGetById:
    """Tests for get_by_id method."""

    def test_get_by_id_found(self, service, mock_repository, sample_audit_entry):
        """Test retrieving an audit entry by ID."""
        mock_repository.find_by_id.return_value = sample_audit_entry

        result = service.get_by_id(sample_audit_entry.id)

        assert result == sample_audit_entry
        mock_repository.find_by_id.assert_called_once_with(sample_audit_entry.id)

    def test_get_by_id_not_found(self, service, mock_repository):
        """Test retrieving non-existent audit entry."""
        mock_repository.find_by_id.return_value = None

        result = service.get_by_id("nonexistent-id")

        assert result is None

    def test_get_by_id_repository_error(self, service, mock_repository):
        """Test error handling when repository fails."""
        mock_repository.find_by_id.side_effect = Exception("DB error")

        with pytest.raises(AuditQueryError):
            service.get_by_id("entry-123")


class TestGetByActor:
    """Tests for get_by_actor method."""

    def test_get_by_actor_success(self, service, mock_repository, sample_entries):
        """Test retrieving entries for an actor."""
        actor_entries = [e for e in sample_entries if e.actor_id == ADMIN_ID]
        mock_repository.find_by_actor.return_value = actor_entries

        result = service.get_by_actor(ADMIN_ID)

        assert len(result) == 2
        mock_repository.find_by_actor.assert_called_once_with(ADMIN_ID, limit=None)

    def test_get_by_actor_with_limit(self, service, mock_repository, sample_entries):
        """Test retrieving entries for an actor with limit."""
        mock_repository.find_by_actor.return_value = [sample_entries[0]]

        result = service.get_by_actor(ADMIN_ID, limit=1)

        mock_repository.find_by_actor.assert_called_once_with(ADMIN_ID, limit=1)

    def test_get_by_actor_empty(self, service, mock_repository):
        """Test retrieving entries for actor with no activity."""
        mock_repository.find_by_actor.return_value = []

        result = service.get_by_actor("inactive-user")

        assert result == []

    def test_get_by_actor_repository_error(self, service, mock_repository):
        """Test error handling when repository fails."""
        mock_repository.find_by_actor.side_effect = Exception("DB error")

        with pytest.raises(AuditQueryError):
            service.get_by_actor(ADMIN_ID)


class TestGetByTarget:
    """Tests for get_by_target method."""

    def test_get_by_target_success(self, service, mock_repository, sample_entries):
        """Test retrieving entries for a target."""
        target_entries = [e for e in sample_entries if e.target_id == USER_001]
        mock_repository.find_by_target.return_value = target_entries

        result = service.get_by_target(USER_001)

        assert len(result) == 3
        mock_repository.find_by_target.assert_called_once_with(USER_001, limit=None)

    def test_get_by_target_with_limit(self, service, mock_repository, sample_entries):
        """Test retrieving entries for a target with limit."""
        mock_repository.find_by_target.return_value = [sample_entries[0]]

        result = service.get_by_target(USER_001, limit=1)

        mock_repository.find_by_target.assert_called_once_with(USER_001, limit=1)

    def test_get_by_target_empty(self, service, mock_repository):
        """Test retrieving entries for target with no activity."""
        mock_repository.find_by_target.return_value = []

        result = service.get_by_target("unknown-target")

        assert result == []

    def test_get_by_target_repository_error(self, service, mock_repository):
        """Test error handling when repository fails."""
        mock_repository.find_by_target.side_effect = Exception("DB error")

        with pytest.raises(AuditQueryError):
            service.get_by_target(USER_001)


class TestGetByEventType:
    """Tests for get_by_event_type method."""

    def test_get_by_event_type_success(self, service, mock_repository, sample_entries):
        """Test retrieving entries by event type."""
        user_created_entries = [
            e
            for e in sample_entries
            if e.event_type == AuditEventType.USER_CREATED.value
        ]
        mock_repository.find_by_event_type.return_value = user_created_entries

        result = service.get_by_event_type(AuditEventType.USER_CREATED)

        assert len(result) == 1
        # Service converts enum to string using .value before calling repository
        mock_repository.find_by_event_type.assert_called_once_with(
            AuditEventType.USER_CREATED.value, limit=None
        )

    def test_get_by_event_type_with_limit(
        self, service, mock_repository, sample_entries
    ):
        """Test retrieving entries by event type with limit."""
        mock_repository.find_by_event_type.return_value = [sample_entries[0]]

        result = service.get_by_event_type(AuditEventType.USER_CREATED, limit=1)

        # Service converts enum to string using .value before calling repository
        mock_repository.find_by_event_type.assert_called_once_with(
            AuditEventType.USER_CREATED.value, limit=1
        )

    def test_get_by_event_type_empty(self, service, mock_repository):
        """Test retrieving entries for event type with no entries."""
        mock_repository.find_by_event_type.return_value = []

        result = service.get_by_event_type(AuditEventType.SYSTEM_SHUTDOWN)

        assert result == []
        # Service converts enum to string using .value before calling repository
        mock_repository.find_by_event_type.assert_called_once_with(
            AuditEventType.SYSTEM_SHUTDOWN.value, limit=None
        )

    def test_get_by_event_type_repository_error(self, service, mock_repository):
        """Test error handling when repository fails."""
        mock_repository.find_by_event_type.side_effect = Exception("DB error")

        with pytest.raises(AuditQueryError):
            service.get_by_event_type(AuditEventType.USER_CREATED)


class TestGetByDateRange:
    """Tests for get_by_date_range method."""

    def test_get_by_date_range_success(self, service, mock_repository, sample_entries):
        """Test retrieving entries within date range."""
        mock_repository.find_by_date_range.return_value = sample_entries

        start_date = _utcnow() - timedelta(days=1)
        end_date = _utcnow()

        result = service.get_by_date_range(start_date, end_date)

        assert len(result) == 3
        mock_repository.find_by_date_range.assert_called_once_with(
            start_date, end_date, limit=None
        )

    def test_get_by_date_range_with_limit(
        self, service, mock_repository, sample_entries
    ):
        """Test retrieving entries within date range with limit."""
        mock_repository.find_by_date_range.return_value = [sample_entries[0]]

        start_date = _utcnow() - timedelta(days=1)
        end_date = _utcnow()

        result = service.get_by_date_range(start_date, end_date, limit=1)

        mock_repository.find_by_date_range.assert_called_once_with(
            start_date, end_date, limit=1
        )

    def test_get_by_date_range_empty(self, service, mock_repository):
        """Test retrieving entries when none in range."""
        mock_repository.find_by_date_range.return_value = []

        start_date = _utcnow() - timedelta(days=30)
        end_date = _utcnow() - timedelta(days=29)

        result = service.get_by_date_range(start_date, end_date)

        assert result == []

    def test_get_by_date_range_repository_error(self, service, mock_repository):
        """Test error handling when repository fails."""
        mock_repository.find_by_date_range.side_effect = Exception("DB error")

        with pytest.raises(AuditQueryError):
            service.get_by_date_range(
                _utcnow() - timedelta(days=1),
                _utcnow(),
            )


class TestGetRecent:
    """Tests for get_recent method."""

    def test_get_recent_success(self, service, mock_repository, sample_entries):
        """Test retrieving recent entries."""
        mock_repository.find_recent.return_value = sample_entries

        result = service.get_recent(limit=100)

        assert len(result) == 3
        mock_repository.find_recent.assert_called_once_with(limit=100)

    def test_get_recent_with_limit(self, service, mock_repository, sample_entries):
        """Test retrieving recent entries with limit."""
        mock_repository.find_recent.return_value = [sample_entries[0]]

        result = service.get_recent(limit=1)

        mock_repository.find_recent.assert_called_once_with(limit=1)

    def test_get_recent_empty(self, service, mock_repository):
        """Test retrieving recent entries when none exist."""
        mock_repository.find_recent.return_value = []

        result = service.get_recent()

        assert result == []

    def test_get_recent_repository_error(self, service, mock_repository):
        """Test error handling when repository fails."""
        mock_repository.find_recent.side_effect = Exception("DB error")

        with pytest.raises(AuditQueryError):
            service.get_recent()


class TestSearch:
    """Tests for search method."""

    def test_search_success(self, service, mock_repository, sample_entries):
        """Test searching with filters."""
        mock_repository.search.return_value = [sample_entries[0]]

        filters = {"actor_id": ADMIN_ID, "event_type": AuditEventType.USER_CREATED}
        result = service.search(filters)

        assert len(result) == 1
        mock_repository.search.assert_called_once_with(filters, limit=None)

    def test_search_with_limit(self, service, mock_repository, sample_entries):
        """Test searching with limit."""
        mock_repository.search.return_value = [sample_entries[0]]

        filters = {"actor_id": ADMIN_ID}
        result = service.search(filters, limit=10)

        mock_repository.search.assert_called_once_with(filters, limit=10)

    def test_search_empty(self, service, mock_repository):
        """Test searching with no results."""
        mock_repository.search.return_value = []

        filters = {"actor_id": "nonexistent"}
        result = service.search(filters)

        assert result == []

    def test_search_repository_error(self, service, mock_repository):
        """Test error handling when repository fails."""
        mock_repository.search.side_effect = Exception("DB error")

        with pytest.raises(AuditQueryError):
            service.search({"actor_id": ADMIN_ID})


class TestGetAll:
    """Tests for get_all method."""

    def test_get_all_success(self, service, mock_repository, sample_entries):
        """Test retrieving all entries."""
        mock_repository.find_all.return_value = sample_entries

        result = service.get_all()

        assert len(result) == 3
        mock_repository.find_all.assert_called_once_with(limit=None)

    def test_get_all_with_limit(self, service, mock_repository, sample_entries):
        """Test retrieving all entries with limit."""
        mock_repository.find_all.return_value = sample_entries[:2]

        result = service.get_all(limit=2)

        mock_repository.find_all.assert_called_once_with(limit=2)

    def test_get_all_empty(self, service, mock_repository):
        """Test retrieving all when empty."""
        mock_repository.find_all.return_value = []

        result = service.get_all()

        assert result == []

    def test_get_all_repository_error(self, service, mock_repository):
        """Test error handling when repository fails."""
        mock_repository.find_all.side_effect = Exception("DB error")

        with pytest.raises(AuditQueryError):
            service.get_all()


class TestCount:
    """Tests for count method."""

    def test_count_success(self, service, mock_repository):
        """Test counting entries."""
        mock_repository.count.return_value = 42

        result = service.count()

        assert result == 42
        mock_repository.count.assert_called_once()

    def test_count_zero(self, service, mock_repository):
        """Test counting when empty."""
        mock_repository.count.return_value = 0

        result = service.count()

        assert result == 0

    def test_count_repository_error(self, service, mock_repository):
        """Test error handling when repository fails."""
        mock_repository.count.side_effect = Exception("DB error")

        with pytest.raises(AuditQueryError):
            service.count()


# =============================================================================
# Statistics Tests
# =============================================================================


class TestGetStatistics:
    """Tests for get_statistics method."""

    def test_get_statistics_success(self, service, mock_repository, sample_entries):
        """Test retrieving audit statistics."""
        mock_repository.find_all.return_value = sample_entries

        result = service.get_statistics()

        assert result.total_entries == 3
        assert "USER_CREATED" in result.by_event_type
        assert "USER_LOGIN" in result.by_event_type
        assert "ROLE_ASSIGNED" in result.by_event_type
        assert "create" in result.by_action
        assert result.user_actions == 3
        assert result.system_actions == 0

    def test_get_statistics_with_date_range(
        self, service, mock_repository, sample_entries
    ):
        """Test retrieving statistics with date range filter."""
        mock_repository.find_all.return_value = sample_entries

        start_date = _utcnow() - timedelta(days=1)
        end_date = _utcnow()
        result = service.get_statistics(start_date=start_date, end_date=end_date)

        # All sample entries have timestamps in range
        assert result.total_entries == 3

    def test_get_statistics_empty(self, service, mock_repository):
        """Test statistics when no entries exist."""
        mock_repository.find_all.return_value = []

        result = service.get_statistics()

        assert result.total_entries == 0
        assert result.by_event_type == {}
        assert result.by_action == {}
        assert result.user_actions == 0
        assert result.system_actions == 0

    def test_get_statistics_repository_error(self, service, mock_repository):
        """Test error handling when repository fails."""
        mock_repository.find_all.side_effect = Exception("DB error")

        with pytest.raises(AuditQueryError):
            service.get_statistics()


# =============================================================================
# Cleanup/Maintenance Tests
# =============================================================================


class TestDeleteOldEntries:
    """Tests for delete_old_entries method."""

    def test_delete_old_entries_success(self, service, mock_repository):
        """Test deleting old entries."""
        mock_repository.delete_before_date.return_value = 10

        before_date = _utcnow() - timedelta(days=90)
        result = service.delete_old_entries(before_date)

        assert result == 10
        mock_repository.delete_before_date.assert_called_once_with(before_date)

    def test_delete_old_entries_none_to_delete(self, service, mock_repository):
        """Test deleting when no old entries exist."""
        mock_repository.delete_before_date.return_value = 0

        before_date = _utcnow() - timedelta(days=90)
        result = service.delete_old_entries(before_date)

        assert result == 0

    def test_delete_old_entries_repository_error(self, service, mock_repository):
        """Test error handling when repository fails."""
        mock_repository.delete_before_date.side_effect = Exception("DB error")

        with pytest.raises(AuditLogError):
            service.delete_old_entries(_utcnow() - timedelta(days=90))


# =============================================================================
# Data Classes Tests
# =============================================================================


class TestAuditServiceError:
    """Tests for AuditServiceError exception."""

    def test_audit_service_error_message(self):
        """Test AuditServiceError with message."""
        error = AuditServiceError("Test error message")
        assert str(error) == "Test error message"

    def test_audit_service_error_inheritance(self):
        """Test that AuditServiceError inherits from Exception."""
        error = AuditServiceError("Test")
        assert isinstance(error, Exception)


class TestAuditStatistics:
    """Tests for AuditStatistics dataclass."""

    def test_audit_statistics_creation(self):
        """Test creating AuditStatistics."""
        stats = AuditStatistics(
            total_entries=100,
            by_event_type={"USER_CREATED": 50, "USER_LOGIN": 50},
            by_action={"create": 50, "login": 50},
            by_target_type={"user": 100},
            user_actions=80,
            system_actions=20,
        )

        assert stats.total_entries == 100
        assert stats.by_event_type["USER_CREATED"] == 50
        assert stats.by_action["create"] == 50
        assert stats.by_target_type["user"] == 100
        assert stats.user_actions == 80
        assert stats.system_actions == 20

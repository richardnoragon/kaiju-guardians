"""Unit tests for AchievementService.

This module provides comprehensive unit tests for the AchievementService,
including tests for achievement unlocking, condition checking, observer
notifications, progress tracking, and statistics.

Test Coverage:
    - Service initialization and configuration
    - Achievement unlocking (normal, force, try)
    - Condition checking (various types)
    - Observer pattern (add, remove, notify)
    - User achievement queries
    - Progress tracking
    - Bulk operations (unlock all, revoke)
    - Statistics (user and global)
    - Edge cases and error handling
"""

import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from kaiju_guardians.accounts.models import (
    AchievementCategory,
    AchievementDefinition,
    AuditAction,
    AuditEntry,
    AuditEventType,
    UserAchievement,
)
from kaiju_guardians.accounts.services.achievement_service import (
    AchievementConditionNotMetError,
    AchievementInactiveError,
    AchievementNotFoundError,
    AchievementObserver,
    AchievementProgressResult,
    AchievementService,
    AchievementUnlockResult,
    IAchievementObserver,
    UserAchievementStats,
    _utcnow,
)

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def mock_achievement_repository():
    """Create a mock achievement repository."""
    repo = AsyncMock()
    repo.get_by_id = AsyncMock(return_value=None)
    repo.list_all = AsyncMock(return_value=[])
    repo.get_by_category = AsyncMock(return_value=[])
    return repo


@pytest.fixture
def mock_user_achievement_repository():
    """Create a mock user achievement repository."""
    repo = AsyncMock()
    repo.has_unlocked = AsyncMock(return_value=False)
    repo.unlock_achievement = AsyncMock()
    repo.get_user_achievements = AsyncMock(return_value=[])
    repo.get_unlock_record = AsyncMock(return_value=None)
    repo.list_all = AsyncMock(return_value=[])
    repo.delete = AsyncMock(return_value=True)
    repo.update_progress = AsyncMock(return_value=None)
    return repo


@pytest.fixture
def mock_audit_repository():
    """Create a mock audit repository."""
    repo = AsyncMock()
    repo.log_event = AsyncMock(
        side_effect=lambda entry: entry  # Return the entry passed in
    )
    return repo


@pytest.fixture
def achievement_service(
    mock_achievement_repository,
    mock_user_achievement_repository,
    mock_audit_repository,
):
    """Create an AchievementService instance with mocked dependencies."""
    return AchievementService(
        achievement_repository=mock_achievement_repository,
        user_achievement_repository=mock_user_achievement_repository,
        audit_repository=mock_audit_repository,
    )


@pytest.fixture
def achievement_service_no_audit(
    mock_achievement_repository,
    mock_user_achievement_repository,
):
    """Create an AchievementService without audit repository."""
    return AchievementService(
        achievement_repository=mock_achievement_repository,
        user_achievement_repository=mock_user_achievement_repository,
        audit_repository=None,
    )


@pytest.fixture
def sample_achievement():
    """Create a sample achievement definition."""
    return AchievementDefinition(
        id="first-blood",
        name="First Blood",
        description="Defeat your first enemy",
        category=AchievementCategory.COMBAT,
        points=25,
        is_hidden=False,
        is_active=True,
        unlock_condition={},
    )


@pytest.fixture
def sample_hidden_achievement():
    """Create a hidden achievement."""
    return AchievementDefinition(
        id="secret-find",
        name="Secret Finder",
        description="Find a hidden secret",
        category=AchievementCategory.HIDDEN,
        points=50,
        is_hidden=True,
        is_active=True,
    )


@pytest.fixture
def sample_inactive_achievement():
    """Create an inactive achievement."""
    return AchievementDefinition(
        id="deprecated",
        name="Old Achievement",
        description="No longer available",
        category=AchievementCategory.PROGRESSION,
        points=10,
        is_active=False,
    )


@pytest.fixture
def sample_conditional_achievement():
    """Create an achievement with unlock conditions."""
    return AchievementDefinition(
        id="combo-master",
        name="Combo Master",
        description="Perform a 10-hit combo",
        category=AchievementCategory.SKILL,
        points=100,
        is_active=True,
        unlock_condition={
            "type": "threshold",
            "field": "combo_count",
            "threshold": 10,
        },
    )


@pytest.fixture
def sample_user_achievement():
    """Create a sample user achievement record."""
    return UserAchievement(
        id="ua-123",
        user_id="user-123",
        achievement_id="first-blood",
        unlocked_at=_utcnow(),
    )


# =============================================================================
# Test: _utcnow Helper
# =============================================================================


class TestUtcNowHelper:
    """Tests for the _utcnow helper function."""

    def test_utcnow_returns_datetime(self):
        """Test that _utcnow returns a datetime object."""
        result = _utcnow()
        assert isinstance(result, datetime)

    def test_utcnow_has_timezone_info(self):
        """Test that _utcnow returns timezone-aware datetime."""
        result = _utcnow()
        assert result.tzinfo is not None

    def test_utcnow_is_utc(self):
        """Test that _utcnow returns UTC time."""
        result = _utcnow()
        assert result.tzinfo == timezone.utc


# =============================================================================
# Test: Result Dataclasses
# =============================================================================


class TestAchievementUnlockResult:
    """Tests for AchievementUnlockResult dataclass."""

    def test_creation_success(self, sample_achievement, sample_user_achievement):
        """Test creating a successful unlock result."""
        result = AchievementUnlockResult(
            success=True,
            user_achievement=sample_user_achievement,
            achievement=sample_achievement,
            message="Achievement unlocked",
        )
        assert result.success is True
        assert result.user_achievement == sample_user_achievement
        assert result.achievement == sample_achievement
        assert result.message == "Achievement unlocked"
        assert result.already_unlocked is False

    def test_creation_failure(self):
        """Test creating a failed unlock result."""
        result = AchievementUnlockResult(
            success=False,
            message="Achievement not found",
        )
        assert result.success is False
        assert result.user_achievement is None
        assert result.achievement is None
        assert result.message == "Achievement not found"

    def test_already_unlocked(self, sample_achievement):
        """Test result for already unlocked achievement."""
        result = AchievementUnlockResult(
            success=False,
            achievement=sample_achievement,
            message="Already unlocked",
            already_unlocked=True,
        )
        assert result.success is False
        assert result.already_unlocked is True


class TestAchievementProgressResult:
    """Tests for AchievementProgressResult dataclass."""

    def test_creation_in_progress(self):
        """Test creating a progress result (not complete)."""
        result = AchievementProgressResult(
            progress=5,
            is_complete=False,
        )
        assert result.progress == 5
        assert result.is_complete is False
        assert result.newly_unlocked is False

    def test_creation_complete(self, sample_user_achievement):
        """Test creating a progress result (complete)."""
        result = AchievementProgressResult(
            user_achievement=sample_user_achievement,
            progress=10,
            is_complete=True,
            newly_unlocked=True,
        )
        assert result.progress == 10
        assert result.is_complete is True
        assert result.newly_unlocked is True


class TestUserAchievementStats:
    """Tests for UserAchievementStats dataclass."""

    def test_creation_defaults(self):
        """Test creating stats with defaults."""
        stats = UserAchievementStats()
        assert stats.total_unlocked == 0
        assert stats.total_available == 0
        assert stats.total_points == 0
        assert stats.max_points == 0
        assert stats.completion_percentage == 0.0
        assert stats.unlocked_by_category == {}
        assert stats.recent_unlocks == []

    def test_creation_with_values(self, sample_user_achievement):
        """Test creating stats with values."""
        stats = UserAchievementStats(
            total_unlocked=5,
            total_available=20,
            total_points=125,
            max_points=500,
            completion_percentage=25.0,
            unlocked_by_category={"combat": 3, "exploration": 2},
            recent_unlocks=[sample_user_achievement],
        )
        assert stats.total_unlocked == 5
        assert stats.total_available == 20
        assert stats.total_points == 125
        assert stats.completion_percentage == 25.0


# =============================================================================
# Test: Exception Classes
# =============================================================================


class TestExceptionClasses:
    """Tests for custom exception classes."""

    def test_achievement_not_found_error(self):
        """Test AchievementNotFoundError."""
        error = AchievementNotFoundError("test-id")
        assert error.achievement_id == "test-id"
        assert "test-id" in str(error)

    def test_achievement_inactive_error(self):
        """Test AchievementInactiveError."""
        error = AchievementInactiveError("inactive-id")
        assert error.achievement_id == "inactive-id"
        assert "inactive" in str(error).lower()

    def test_achievement_condition_not_met_error(self):
        """Test AchievementConditionNotMetError."""
        error = AchievementConditionNotMetError("cond-id", "Not enough points")
        assert error.achievement_id == "cond-id"
        assert error.reason == "Not enough points"
        assert "Not enough points" in str(error)

    def test_achievement_condition_not_met_error_no_reason(self):
        """Test AchievementConditionNotMetError without reason."""
        error = AchievementConditionNotMetError("cond-id")
        assert error.reason == ""


# =============================================================================
# Test: AchievementService Initialization
# =============================================================================


class TestAchievementServiceInit:
    """Tests for AchievementService initialization."""

    def test_init_with_all_dependencies(
        self,
        mock_achievement_repository,
        mock_user_achievement_repository,
        mock_audit_repository,
    ):
        """Test initialization with all dependencies."""
        service = AchievementService(
            achievement_repository=mock_achievement_repository,
            user_achievement_repository=mock_user_achievement_repository,
            audit_repository=mock_audit_repository,
        )
        assert service._achievement_repository == mock_achievement_repository
        assert service._user_achievement_repository == mock_user_achievement_repository
        assert service._audit_repository == mock_audit_repository
        assert service._observers == []

    def test_init_without_audit(
        self,
        mock_achievement_repository,
        mock_user_achievement_repository,
    ):
        """Test initialization without audit repository."""
        service = AchievementService(
            achievement_repository=mock_achievement_repository,
            user_achievement_repository=mock_user_achievement_repository,
        )
        assert service._audit_repository is None


# =============================================================================
# Test: Observer Management
# =============================================================================


class TestObserverManagement:
    """Tests for observer pattern management."""

    @pytest.fixture
    def mock_observer(self):
        """Create a mock observer."""
        observer = MagicMock()
        observer.on_achievement_unlocked = AsyncMock()
        return observer

    def test_add_observer(self, achievement_service, mock_observer):
        """Test adding an observer."""
        achievement_service.add_observer(mock_observer)
        assert mock_observer in achievement_service._observers
        assert achievement_service.get_observer_count() == 1

    def test_add_observer_duplicate(self, achievement_service, mock_observer):
        """Test adding the same observer twice."""
        achievement_service.add_observer(mock_observer)
        achievement_service.add_observer(mock_observer)
        assert achievement_service.get_observer_count() == 1

    def test_remove_observer(self, achievement_service, mock_observer):
        """Test removing an observer."""
        achievement_service.add_observer(mock_observer)
        achievement_service.remove_observer(mock_observer)
        assert mock_observer not in achievement_service._observers

    def test_remove_observer_not_present(self, achievement_service, mock_observer):
        """Test removing an observer that wasn't added."""
        # Should not raise
        achievement_service.remove_observer(mock_observer)

    def test_clear_observers(self, achievement_service):
        """Test clearing all observers."""
        observer1 = MagicMock()
        observer2 = MagicMock()
        achievement_service.add_observer(observer1)
        achievement_service.add_observer(observer2)

        achievement_service.clear_observers()
        assert achievement_service.get_observer_count() == 0

    @pytest.mark.asyncio
    async def test_notify_observers(
        self,
        achievement_service,
        mock_observer,
        sample_achievement,
        sample_user_achievement,
    ):
        """Test notifying observers on unlock."""
        achievement_service.add_observer(mock_observer)

        await achievement_service._notify_observers(
            "user-123",
            sample_achievement,
            sample_user_achievement,
        )

        mock_observer.on_achievement_unlocked.assert_called_once_with(
            "user-123",
            sample_achievement,
            sample_user_achievement,
        )

    @pytest.mark.asyncio
    async def test_notify_observers_error_handling(
        self,
        achievement_service,
        sample_achievement,
        sample_user_achievement,
    ):
        """Test that observer errors don't break notification flow."""
        failing_observer = MagicMock()
        failing_observer.on_achievement_unlocked = AsyncMock(
            side_effect=Exception("Observer error")
        )
        working_observer = MagicMock()
        working_observer.on_achievement_unlocked = AsyncMock()

        achievement_service.add_observer(failing_observer)
        achievement_service.add_observer(working_observer)

        # Should not raise
        await achievement_service._notify_observers(
            "user-123",
            sample_achievement,
            sample_user_achievement,
        )

        # Working observer should still be called
        working_observer.on_achievement_unlocked.assert_called_once()


# =============================================================================
# Test: Achievement Unlocking
# =============================================================================


class TestUnlockAchievement:
    """Tests for unlock_achievement method."""

    @pytest.mark.asyncio
    async def test_unlock_success(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
    ):
        """Test successful achievement unlock."""
        mock_achievement_repository.get_by_id.return_value = sample_achievement
        mock_user_achievement_repository.has_unlocked.return_value = False

        ua = UserAchievement(
            user_id="user-123",
            achievement_id=sample_achievement.id,
        )
        mock_user_achievement_repository.unlock_achievement.return_value = ua

        result = await achievement_service.unlock_achievement(
            user_id="user-123",
            achievement_id=sample_achievement.id,
        )

        assert result.success is True
        assert result.user_achievement == ua
        assert result.achievement == sample_achievement
        assert result.already_unlocked is False

    @pytest.mark.asyncio
    async def test_unlock_already_unlocked(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
    ):
        """Test unlock when already unlocked."""
        mock_achievement_repository.get_by_id.return_value = sample_achievement
        mock_user_achievement_repository.has_unlocked.return_value = True

        result = await achievement_service.unlock_achievement(
            user_id="user-123",
            achievement_id=sample_achievement.id,
        )

        assert result.success is False
        assert result.already_unlocked is True
        mock_user_achievement_repository.unlock_achievement.assert_not_called()

    @pytest.mark.asyncio
    async def test_unlock_not_found(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
    ):
        """Test unlock when achievement not found."""
        mock_achievement_repository.get_by_id.return_value = None
        mock_user_achievement_repository.has_unlocked.return_value = False

        result = await achievement_service.unlock_achievement(
            user_id="user-123",
            achievement_id="nonexistent",
        )

        assert result.success is False
        assert "not found" in result.message.lower()

    @pytest.mark.asyncio
    async def test_unlock_inactive(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_inactive_achievement,
    ):
        """Test unlock of inactive achievement."""
        mock_achievement_repository.get_by_id.return_value = sample_inactive_achievement
        mock_user_achievement_repository.has_unlocked.return_value = False

        result = await achievement_service.unlock_achievement(
            user_id="user-123",
            achievement_id=sample_inactive_achievement.id,
        )

        assert result.success is False
        assert "inactive" in result.message.lower()

    @pytest.mark.asyncio
    async def test_unlock_conditions_not_met(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_conditional_achievement,
    ):
        """Test unlock when conditions not met."""
        mock_achievement_repository.get_by_id.return_value = (
            sample_conditional_achievement
        )
        mock_user_achievement_repository.has_unlocked.return_value = False

        result = await achievement_service.unlock_achievement(
            user_id="user-123",
            achievement_id=sample_conditional_achievement.id,
            context={"combo_count": 5},  # Less than threshold of 10
        )

        assert result.success is False
        assert "conditions not met" in result.message.lower()

    @pytest.mark.asyncio
    async def test_unlock_skip_condition_check(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_conditional_achievement,
    ):
        """Test unlock with skip_condition_check=True."""
        mock_achievement_repository.get_by_id.return_value = (
            sample_conditional_achievement
        )
        mock_user_achievement_repository.has_unlocked.return_value = False

        ua = UserAchievement(
            user_id="user-123",
            achievement_id=sample_conditional_achievement.id,
        )
        mock_user_achievement_repository.unlock_achievement.return_value = ua

        result = await achievement_service.unlock_achievement(
            user_id="user-123",
            achievement_id=sample_conditional_achievement.id,
            skip_condition_check=True,
        )

        assert result.success is True


class TestTryUnlockAchievement:
    """Tests for try_unlock_achievement method."""

    @pytest.mark.asyncio
    async def test_try_unlock_success(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
    ):
        """Test try_unlock when successful."""
        mock_achievement_repository.get_by_id.return_value = sample_achievement
        mock_user_achievement_repository.has_unlocked.return_value = False

        ua = UserAchievement(
            user_id="user-123",
            achievement_id=sample_achievement.id,
        )
        mock_user_achievement_repository.unlock_achievement.return_value = ua

        result = await achievement_service.try_unlock_achievement(
            user_id="user-123",
            achievement_id=sample_achievement.id,
        )

        assert result.success is True

    @pytest.mark.asyncio
    async def test_try_unlock_already_unlocked(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
    ):
        """Test try_unlock when already unlocked (silent)."""
        mock_achievement_repository.get_by_id.return_value = sample_achievement
        mock_user_achievement_repository.has_unlocked.return_value = True

        result = await achievement_service.try_unlock_achievement(
            user_id="user-123",
            achievement_id=sample_achievement.id,
        )

        assert result.success is False
        assert result.already_unlocked is True


class TestForceUnlockAchievement:
    """Tests for force_unlock_achievement method."""

    @pytest.mark.asyncio
    async def test_force_unlock_bypasses_conditions(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_conditional_achievement,
    ):
        """Test force_unlock bypasses condition checking."""
        mock_achievement_repository.get_by_id.return_value = (
            sample_conditional_achievement
        )
        mock_user_achievement_repository.has_unlocked.return_value = False

        ua = UserAchievement(
            user_id="user-123",
            achievement_id=sample_conditional_achievement.id,
        )
        mock_user_achievement_repository.unlock_achievement.return_value = ua

        result = await achievement_service.force_unlock_achievement(
            user_id="user-123",
            achievement_id=sample_conditional_achievement.id,
            actor_id="admin-123",
        )

        assert result.success is True


# =============================================================================
# Test: Condition Checking
# =============================================================================


class TestCheckUnlockConditions:
    """Tests for check_unlock_conditions method."""

    @pytest.mark.asyncio
    async def test_check_no_conditions(
        self,
        achievement_service,
        mock_achievement_repository,
        sample_achievement,
    ):
        """Test checking achievement with no conditions."""
        mock_achievement_repository.get_by_id.return_value = sample_achievement

        met, reason = await achievement_service.check_unlock_conditions(
            user_id="user-123",
            achievement_id=sample_achievement.id,
        )

        assert met is True
        assert reason == ""

    @pytest.mark.asyncio
    async def test_check_not_found(
        self,
        achievement_service,
        mock_achievement_repository,
    ):
        """Test checking nonexistent achievement."""
        mock_achievement_repository.get_by_id.return_value = None

        met, reason = await achievement_service.check_unlock_conditions(
            user_id="user-123",
            achievement_id="nonexistent",
        )

        assert met is False
        assert "not found" in reason.lower()

    @pytest.mark.asyncio
    async def test_check_threshold_met(
        self,
        achievement_service,
        mock_achievement_repository,
        sample_conditional_achievement,
    ):
        """Test threshold condition when met."""
        mock_achievement_repository.get_by_id.return_value = (
            sample_conditional_achievement
        )

        met, reason = await achievement_service.check_unlock_conditions(
            user_id="user-123",
            achievement_id=sample_conditional_achievement.id,
            context={"combo_count": 15},
        )

        assert met is True

    @pytest.mark.asyncio
    async def test_check_threshold_not_met(
        self,
        achievement_service,
        mock_achievement_repository,
        sample_conditional_achievement,
    ):
        """Test threshold condition when not met."""
        mock_achievement_repository.get_by_id.return_value = (
            sample_conditional_achievement
        )

        met, reason = await achievement_service.check_unlock_conditions(
            user_id="user-123",
            achievement_id=sample_conditional_achievement.id,
            context={"combo_count": 5},
        )

        assert met is False
        assert "threshold" in reason.lower()


class TestConditionEvaluation:
    """Tests for condition evaluation logic."""

    def test_evaluate_threshold_met(self, achievement_service):
        """Test threshold evaluation when met."""
        conditions = {
            "type": "threshold",
            "field": "score",
            "threshold": 100,
        }
        context = {"score": 150}

        met, reason = achievement_service._evaluate_default_conditions(
            conditions, context
        )
        assert met is True

    def test_evaluate_threshold_not_met(self, achievement_service):
        """Test threshold evaluation when not met."""
        conditions = {
            "type": "threshold",
            "field": "score",
            "threshold": 100,
        }
        context = {"score": 50}

        met, reason = achievement_service._evaluate_default_conditions(
            conditions, context
        )
        assert met is False

    def test_evaluate_count_met(self, achievement_service):
        """Test count condition when met."""
        conditions = {
            "type": "count",
            "field": "enemies_defeated",
            "required": 10,
        }
        context = {"enemies_defeated": 15}

        met, reason = achievement_service._evaluate_default_conditions(
            conditions, context
        )
        assert met is True

    def test_evaluate_count_not_met(self, achievement_service):
        """Test count condition when not met."""
        conditions = {
            "type": "count",
            "field": "enemies_defeated",
            "required": 10,
        }
        context = {"enemies_defeated": 5}

        met, reason = achievement_service._evaluate_default_conditions(
            conditions, context
        )
        assert met is False

    def test_evaluate_boolean_true(self, achievement_service):
        """Test boolean condition when true."""
        conditions = {
            "type": "boolean",
            "field": "first_win",
        }
        context = {"first_win": True}

        met, reason = achievement_service._evaluate_default_conditions(
            conditions, context
        )
        assert met is True

    def test_evaluate_boolean_false(self, achievement_service):
        """Test boolean condition when false."""
        conditions = {
            "type": "boolean",
            "field": "first_win",
        }
        context = {"first_win": False}

        met, reason = achievement_service._evaluate_default_conditions(
            conditions, context
        )
        assert met is False

    def test_evaluate_all_conditions_met(self, achievement_service):
        """Test 'all' conditions when all met."""
        conditions = {
            "type": "all",
            "conditions": [
                {"type": "threshold", "field": "level", "threshold": 5},
                {"type": "count", "field": "wins", "required": 3},
            ],
        }
        context = {"level": 10, "wins": 5}

        met, reason = achievement_service._evaluate_default_conditions(
            conditions, context
        )
        assert met is True

    def test_evaluate_all_conditions_partial(self, achievement_service):
        """Test 'all' conditions when partially met."""
        conditions = {
            "type": "all",
            "conditions": [
                {"type": "threshold", "field": "level", "threshold": 5},
                {"type": "count", "field": "wins", "required": 10},
            ],
        }
        context = {"level": 10, "wins": 5}

        met, reason = achievement_service._evaluate_default_conditions(
            conditions, context
        )
        assert met is False

    def test_evaluate_any_conditions_one_met(self, achievement_service):
        """Test 'any' conditions when one met."""
        conditions = {
            "type": "any",
            "conditions": [
                {"type": "threshold", "field": "level", "threshold": 50},
                {"type": "boolean", "field": "vip_status"},
            ],
        }
        context = {"level": 10, "vip_status": True}

        met, reason = achievement_service._evaluate_default_conditions(
            conditions, context
        )
        assert met is True

    def test_evaluate_any_conditions_none_met(self, achievement_service):
        """Test 'any' conditions when none met."""
        conditions = {
            "type": "any",
            "conditions": [
                {"type": "threshold", "field": "level", "threshold": 50},
                {"type": "boolean", "field": "vip_status"},
            ],
        }
        context = {"level": 10, "vip_status": False}

        met, reason = achievement_service._evaluate_default_conditions(
            conditions, context
        )
        assert met is False

    def test_evaluate_unknown_condition_type(self, achievement_service):
        """Test unknown condition type."""
        conditions = {
            "type": "unknown_type",
            "field": "something",
        }
        context = {}

        met, reason = achievement_service._evaluate_default_conditions(
            conditions, context
        )
        assert met is False
        assert "unknown" in reason.lower()

    def test_evaluate_empty_conditions(self, achievement_service):
        """Test empty conditions."""
        conditions = {}
        context = {}

        met, reason = achievement_service._evaluate_default_conditions(
            conditions, context
        )
        assert met is True


class TestConditionHandlerRegistration:
    """Tests for custom condition handler registration."""

    def test_register_condition_handler(self, achievement_service):
        """Test registering a custom condition handler."""

        def custom_handler(conditions, context, user_id):
            return context.get("custom_check", False)

        achievement_service.register_condition_handler("custom", custom_handler)
        assert "custom" in achievement_service._condition_handlers

    def test_unregister_condition_handler(self, achievement_service):
        """Test unregistering a condition handler."""

        def custom_handler(conditions, context, user_id):
            return True

        achievement_service.register_condition_handler("custom", custom_handler)
        achievement_service.unregister_condition_handler("custom")
        assert "custom" not in achievement_service._condition_handlers

    def test_unregister_nonexistent_handler(self, achievement_service):
        """Test unregistering a handler that doesn't exist."""
        # Should not raise
        achievement_service.unregister_condition_handler("nonexistent")


# =============================================================================
# Test: User Achievement Queries
# =============================================================================


class TestGetUserAchievements:
    """Tests for get_user_achievements method."""

    @pytest.mark.asyncio
    async def test_get_user_achievements(
        self,
        achievement_service,
        mock_user_achievement_repository,
        sample_user_achievement,
    ):
        """Test getting user achievements."""
        mock_user_achievement_repository.get_user_achievements.return_value = [
            sample_user_achievement
        ]

        result = await achievement_service.get_user_achievements("user-123")

        assert len(result) == 1
        assert result[0] == sample_user_achievement

    @pytest.mark.asyncio
    async def test_get_user_achievements_empty(
        self,
        achievement_service,
        mock_user_achievement_repository,
    ):
        """Test getting achievements for user with none."""
        mock_user_achievement_repository.get_user_achievements.return_value = []

        result = await achievement_service.get_user_achievements("user-123")

        assert result == []


class TestGetUserAchievementsWithDefinitions:
    """Tests for get_user_achievements_with_definitions method."""

    @pytest.mark.asyncio
    async def test_get_with_definitions(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
        sample_user_achievement,
    ):
        """Test getting achievements with definitions."""
        mock_user_achievement_repository.get_user_achievements.return_value = [
            sample_user_achievement
        ]
        mock_achievement_repository.get_by_id.return_value = sample_achievement

        result = await achievement_service.get_user_achievements_with_definitions(
            "user-123"
        )

        assert len(result) == 1
        ua, definition = result[0]
        assert ua == sample_user_achievement
        assert definition == sample_achievement


class TestHasUnlocked:
    """Tests for has_unlocked method."""

    @pytest.mark.asyncio
    async def test_has_unlocked_true(
        self,
        achievement_service,
        mock_user_achievement_repository,
    ):
        """Test has_unlocked when true."""
        mock_user_achievement_repository.has_unlocked.return_value = True

        result = await achievement_service.has_unlocked("user-123", "first-blood")

        assert result is True

    @pytest.mark.asyncio
    async def test_has_unlocked_false(
        self,
        achievement_service,
        mock_user_achievement_repository,
    ):
        """Test has_unlocked when false."""
        mock_user_achievement_repository.has_unlocked.return_value = False

        result = await achievement_service.has_unlocked("user-123", "first-blood")

        assert result is False


class TestGetUserAchievementStats:
    """Tests for get_user_achievement_stats method."""

    @pytest.mark.asyncio
    async def test_get_stats_with_achievements(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
        sample_user_achievement,
    ):
        """Test getting stats for user with achievements."""
        mock_achievement_repository.list_all.return_value = [sample_achievement]
        mock_user_achievement_repository.get_user_achievements.return_value = [
            sample_user_achievement
        ]

        stats = await achievement_service.get_user_achievement_stats("user-123")

        assert stats.total_unlocked == 1
        assert stats.total_available == 1
        assert stats.total_points == 25
        assert stats.max_points == 25
        assert stats.completion_percentage == 100.0

    @pytest.mark.asyncio
    async def test_get_stats_empty(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
    ):
        """Test getting stats for user with no achievements."""
        mock_achievement_repository.list_all.return_value = [sample_achievement]
        mock_user_achievement_repository.get_user_achievements.return_value = []

        stats = await achievement_service.get_user_achievement_stats("user-123")

        assert stats.total_unlocked == 0
        assert stats.total_available == 1
        assert stats.total_points == 0
        assert stats.completion_percentage == 0.0

    @pytest.mark.asyncio
    async def test_get_stats_include_hidden(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
        sample_hidden_achievement,
    ):
        """Test stats including hidden achievements."""
        mock_achievement_repository.list_all.return_value = [
            sample_achievement,
            sample_hidden_achievement,
        ]
        mock_user_achievement_repository.get_user_achievements.return_value = []

        stats = await achievement_service.get_user_achievement_stats(
            "user-123", include_hidden=True
        )

        assert stats.total_available == 2


class TestGetUserPoints:
    """Tests for get_user_points method."""

    @pytest.mark.asyncio
    async def test_get_user_points(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
        sample_user_achievement,
    ):
        """Test getting user points."""
        mock_achievement_repository.list_all.return_value = [sample_achievement]
        mock_user_achievement_repository.get_user_achievements.return_value = [
            sample_user_achievement
        ]

        points = await achievement_service.get_user_points("user-123")

        assert points == 25


# =============================================================================
# Test: Available Achievements
# =============================================================================


class TestGetAvailableAchievements:
    """Tests for get_available_achievements method."""

    @pytest.mark.asyncio
    async def test_get_available(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
    ):
        """Test getting available achievements."""
        mock_achievement_repository.list_all.return_value = [sample_achievement]
        mock_user_achievement_repository.get_user_achievements.return_value = []

        result = await achievement_service.get_available_achievements("user-123")

        assert len(result) == 1
        assert result[0] == sample_achievement

    @pytest.mark.asyncio
    async def test_get_available_excludes_unlocked(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
        sample_user_achievement,
    ):
        """Test that unlocked achievements are excluded."""
        mock_achievement_repository.list_all.return_value = [sample_achievement]
        mock_user_achievement_repository.get_user_achievements.return_value = [
            sample_user_achievement
        ]

        result = await achievement_service.get_available_achievements("user-123")

        assert len(result) == 0

    @pytest.mark.asyncio
    async def test_get_available_excludes_hidden(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_hidden_achievement,
    ):
        """Test that hidden achievements are excluded by default."""
        mock_achievement_repository.list_all.return_value = [sample_hidden_achievement]
        mock_user_achievement_repository.get_user_achievements.return_value = []

        result = await achievement_service.get_available_achievements("user-123")

        assert len(result) == 0

    @pytest.mark.asyncio
    async def test_get_available_includes_hidden(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_hidden_achievement,
    ):
        """Test including hidden achievements."""
        mock_achievement_repository.list_all.return_value = [sample_hidden_achievement]
        mock_user_achievement_repository.get_user_achievements.return_value = []

        result = await achievement_service.get_available_achievements(
            "user-123", include_hidden=True
        )

        assert len(result) == 1


class TestGetAllAchievements:
    """Tests for get_all_achievements method."""

    @pytest.mark.asyncio
    async def test_get_all(
        self,
        achievement_service,
        mock_achievement_repository,
        sample_achievement,
    ):
        """Test getting all achievements."""
        mock_achievement_repository.list_all.return_value = [sample_achievement]

        result = await achievement_service.get_all_achievements()

        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_get_all_excludes_inactive(
        self,
        achievement_service,
        mock_achievement_repository,
        sample_achievement,
        sample_inactive_achievement,
    ):
        """Test that inactive achievements are excluded by default."""
        mock_achievement_repository.list_all.return_value = [
            sample_achievement,
            sample_inactive_achievement,
        ]

        result = await achievement_service.get_all_achievements()

        assert len(result) == 1
        assert result[0] == sample_achievement


class TestGetAchievement:
    """Tests for get_achievement and require_achievement methods."""

    @pytest.mark.asyncio
    async def test_get_achievement_found(
        self,
        achievement_service,
        mock_achievement_repository,
        sample_achievement,
    ):
        """Test getting an existing achievement."""
        mock_achievement_repository.get_by_id.return_value = sample_achievement

        result = await achievement_service.get_achievement(sample_achievement.id)

        assert result == sample_achievement

    @pytest.mark.asyncio
    async def test_get_achievement_not_found(
        self,
        achievement_service,
        mock_achievement_repository,
    ):
        """Test getting a nonexistent achievement."""
        mock_achievement_repository.get_by_id.return_value = None

        result = await achievement_service.get_achievement("nonexistent")

        assert result is None

    @pytest.mark.asyncio
    async def test_require_achievement_found(
        self,
        achievement_service,
        mock_achievement_repository,
        sample_achievement,
    ):
        """Test requiring an existing achievement."""
        mock_achievement_repository.get_by_id.return_value = sample_achievement

        result = await achievement_service.require_achievement(sample_achievement.id)

        assert result == sample_achievement

    @pytest.mark.asyncio
    async def test_require_achievement_not_found(
        self,
        achievement_service,
        mock_achievement_repository,
    ):
        """Test requiring a nonexistent achievement."""
        mock_achievement_repository.get_by_id.return_value = None

        with pytest.raises(AchievementNotFoundError):
            await achievement_service.require_achievement("nonexistent")


# =============================================================================
# Test: Progress Tracking
# =============================================================================


class TestUpdateProgress:
    """Tests for update_progress method."""

    @pytest.mark.asyncio
    async def test_update_progress_in_progress(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_conditional_achievement,
    ):
        """Test updating progress (not yet complete)."""
        mock_achievement_repository.get_by_id.return_value = (
            sample_conditional_achievement
        )
        mock_user_achievement_repository.has_unlocked.return_value = False

        result = await achievement_service.update_progress(
            user_id="user-123",
            achievement_id=sample_conditional_achievement.id,
            progress=5,  # Threshold is 10
        )

        assert result.progress == 5
        assert result.is_complete is False
        assert result.newly_unlocked is False

    @pytest.mark.asyncio
    async def test_update_progress_complete(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_conditional_achievement,
    ):
        """Test updating progress to completion."""
        mock_achievement_repository.get_by_id.return_value = (
            sample_conditional_achievement
        )
        mock_user_achievement_repository.has_unlocked.return_value = False

        ua = UserAchievement(
            user_id="user-123",
            achievement_id=sample_conditional_achievement.id,
        )
        mock_user_achievement_repository.unlock_achievement.return_value = ua

        result = await achievement_service.update_progress(
            user_id="user-123",
            achievement_id=sample_conditional_achievement.id,
            progress=15,  # Threshold is 10
            context={"combo_count": 15},  # Provide context to satisfy condition
        )

        assert result.progress == 15
        assert result.is_complete is True
        assert result.newly_unlocked is True

    @pytest.mark.asyncio
    async def test_update_progress_already_complete(
        self,
        achievement_service,
        mock_user_achievement_repository,
        sample_user_achievement,
    ):
        """Test updating progress when already unlocked."""
        mock_user_achievement_repository.has_unlocked.return_value = True
        mock_user_achievement_repository.get_unlock_record.return_value = (
            sample_user_achievement
        )

        result = await achievement_service.update_progress(
            user_id="user-123",
            achievement_id="first-blood",
            progress=100,
        )

        assert result.is_complete is True
        assert result.newly_unlocked is False


class TestIncrementProgress:
    """Tests for increment_progress method."""

    @pytest.mark.asyncio
    async def test_increment_progress(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_conditional_achievement,
    ):
        """Test incrementing progress."""
        mock_achievement_repository.get_by_id.return_value = (
            sample_conditional_achievement
        )
        mock_user_achievement_repository.has_unlocked.return_value = False
        mock_user_achievement_repository.get_unlock_record.return_value = None

        result = await achievement_service.increment_progress(
            user_id="user-123",
            achievement_id=sample_conditional_achievement.id,
            amount=3,
        )

        assert result.progress == 3


class TestGetProgress:
    """Tests for get_progress method."""

    @pytest.mark.asyncio
    async def test_get_progress_with_record(
        self,
        achievement_service,
        mock_user_achievement_repository,
    ):
        """Test getting progress when record exists."""
        ua = UserAchievement(
            user_id="user-123",
            achievement_id="test",
            progress=7,
        )
        mock_user_achievement_repository.get_unlock_record.return_value = ua

        result = await achievement_service.get_progress("user-123", "test")

        assert result == 7

    @pytest.mark.asyncio
    async def test_get_progress_no_record(
        self,
        achievement_service,
        mock_user_achievement_repository,
    ):
        """Test getting progress when no record exists."""
        mock_user_achievement_repository.get_unlock_record.return_value = None

        result = await achievement_service.get_progress("user-123", "test")

        assert result == 0


# =============================================================================
# Test: Bulk Operations
# =============================================================================


class TestUnlockAllAchievements:
    """Tests for unlock_all_achievements method."""

    @pytest.mark.asyncio
    async def test_unlock_all(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
    ):
        """Test unlocking all achievements."""
        mock_achievement_repository.list_all.return_value = [sample_achievement]
        mock_achievement_repository.get_by_id.return_value = sample_achievement
        mock_user_achievement_repository.has_unlocked.return_value = False

        ua = UserAchievement(
            user_id="user-123",
            achievement_id=sample_achievement.id,
        )
        mock_user_achievement_repository.unlock_achievement.return_value = ua

        results = await achievement_service.unlock_all_achievements(
            user_id="user-123",
            actor_id="admin-123",
        )

        assert len(results) == 1
        assert results[0].success is True


class TestRevokeAchievement:
    """Tests for revoke_achievement method."""

    @pytest.mark.asyncio
    async def test_revoke_success(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
        sample_user_achievement,
    ):
        """Test successfully revoking an achievement."""
        mock_user_achievement_repository.has_unlocked.return_value = True
        mock_user_achievement_repository.get_unlock_record.return_value = (
            sample_user_achievement
        )
        mock_user_achievement_repository.delete.return_value = True
        mock_achievement_repository.get_by_id.return_value = sample_achievement

        result = await achievement_service.revoke_achievement(
            user_id="user-123",
            achievement_id="first-blood",
            actor_id="admin-123",
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_revoke_not_unlocked(
        self,
        achievement_service,
        mock_user_achievement_repository,
    ):
        """Test revoking when not unlocked."""
        mock_user_achievement_repository.has_unlocked.return_value = False

        result = await achievement_service.revoke_achievement(
            user_id="user-123",
            achievement_id="first-blood",
        )

        assert result is False


class TestRevokeAllAchievements:
    """Tests for revoke_all_achievements method."""

    @pytest.mark.asyncio
    async def test_revoke_all(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
        sample_user_achievement,
    ):
        """Test revoking all achievements."""
        mock_user_achievement_repository.get_user_achievements.return_value = [
            sample_user_achievement
        ]
        mock_user_achievement_repository.has_unlocked.return_value = True
        mock_user_achievement_repository.get_unlock_record.return_value = (
            sample_user_achievement
        )
        mock_user_achievement_repository.delete.return_value = True
        mock_achievement_repository.get_by_id.return_value = sample_achievement

        count = await achievement_service.revoke_all_achievements(
            user_id="user-123",
            actor_id="admin-123",
        )

        assert count == 1


# =============================================================================
# Test: Statistics
# =============================================================================


class TestGetGlobalStatistics:
    """Tests for get_global_statistics method."""

    @pytest.mark.asyncio
    async def test_get_global_stats(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
        sample_user_achievement,
    ):
        """Test getting global statistics."""
        mock_achievement_repository.list_all.return_value = [sample_achievement]
        mock_user_achievement_repository.list_all.return_value = [
            sample_user_achievement
        ]
        mock_achievement_repository.get_by_id.return_value = sample_achievement

        stats = await achievement_service.get_global_statistics()

        assert stats["total_achievements"] == 1
        assert stats["active_achievements"] == 1
        assert stats["total_unlocks"] == 1
        assert stats["unique_users"] == 1
        assert stats["total_points_available"] == 25

    @pytest.mark.asyncio
    async def test_get_global_stats_empty(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
    ):
        """Test global stats when empty."""
        mock_achievement_repository.list_all.return_value = []
        mock_user_achievement_repository.list_all.return_value = []

        stats = await achievement_service.get_global_statistics()

        assert stats["total_achievements"] == 0
        assert stats["total_unlocks"] == 0


class TestGetAchievementLeaderboard:
    """Tests for get_achievement_leaderboard method."""

    @pytest.mark.asyncio
    async def test_get_leaderboard(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
    ):
        """Test getting achievement leaderboard."""
        ua1 = UserAchievement(user_id="user-1", achievement_id=sample_achievement.id)
        ua2 = UserAchievement(user_id="user-1", achievement_id="other")
        ua3 = UserAchievement(user_id="user-2", achievement_id=sample_achievement.id)

        mock_achievement_repository.list_all.return_value = [sample_achievement]
        mock_user_achievement_repository.list_all.return_value = [ua1, ua2, ua3]

        leaderboard = await achievement_service.get_achievement_leaderboard(limit=10)

        assert len(leaderboard) == 2
        # User-1 has more achievements
        assert leaderboard[0]["user_id"] == "user-1"
        assert leaderboard[0]["count"] == 2


# =============================================================================
# Test: Audit Logging
# =============================================================================


class TestAuditLogging:
    """Tests for audit logging functionality."""

    @pytest.mark.asyncio
    async def test_audit_log_on_unlock(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        mock_audit_repository,
        sample_achievement,
    ):
        """Test that audit log is created on unlock."""
        mock_achievement_repository.get_by_id.return_value = sample_achievement
        mock_user_achievement_repository.has_unlocked.return_value = False

        ua = UserAchievement(
            user_id="user-123",
            achievement_id=sample_achievement.id,
        )
        mock_user_achievement_repository.unlock_achievement.return_value = ua

        await achievement_service.unlock_achievement(
            user_id="user-123",
            achievement_id=sample_achievement.id,
            actor_id="user-123",
        )

        mock_audit_repository.log_event.assert_called_once()

    @pytest.mark.asyncio
    async def test_no_audit_when_no_repository(
        self,
        achievement_service_no_audit,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
    ):
        """Test that no audit log when repository is None."""
        mock_achievement_repository.get_by_id.return_value = sample_achievement
        mock_user_achievement_repository.has_unlocked.return_value = False

        ua = UserAchievement(
            user_id="user-123",
            achievement_id=sample_achievement.id,
        )
        mock_user_achievement_repository.unlock_achievement.return_value = ua

        # Should not raise
        result = await achievement_service_no_audit.unlock_achievement(
            user_id="user-123",
            achievement_id=sample_achievement.id,
        )

        assert result.success is True


# =============================================================================
# Test: Edge Cases
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and error handling."""

    @pytest.mark.asyncio
    async def test_unlock_repository_error(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
    ):
        """Test handling repository error on unlock."""
        mock_achievement_repository.get_by_id.return_value = sample_achievement
        mock_user_achievement_repository.has_unlocked.return_value = False
        mock_user_achievement_repository.unlock_achievement.side_effect = Exception(
            "DB error"
        )

        result = await achievement_service.unlock_achievement(
            user_id="user-123",
            achievement_id=sample_achievement.id,
        )

        assert result.success is False
        assert "failed" in result.message.lower()

    @pytest.mark.asyncio
    async def test_empty_context_for_conditions(
        self,
        achievement_service,
        mock_achievement_repository,
        sample_conditional_achievement,
    ):
        """Test condition checking with empty context."""
        mock_achievement_repository.get_by_id.return_value = (
            sample_conditional_achievement
        )

        met, reason = await achievement_service.check_unlock_conditions(
            user_id="user-123",
            achievement_id=sample_conditional_achievement.id,
            context=None,  # Explicitly None
        )

        assert met is False

    @pytest.mark.asyncio
    async def test_stats_with_no_achievements(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
    ):
        """Test stats when no achievements exist."""
        mock_achievement_repository.list_all.return_value = []
        mock_user_achievement_repository.get_user_achievements.return_value = []

        stats = await achievement_service.get_user_achievement_stats("user-123")

        assert stats.total_available == 0
        assert stats.completion_percentage == 0.0


# =============================================================================
# Test: Use Cases
# =============================================================================


class TestUseCases:
    """Integration-style tests for common use cases."""

    @pytest.mark.asyncio
    async def test_full_achievement_flow(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
        sample_achievement,
    ):
        """Test full flow: check conditions, unlock, verify."""
        # Setup
        mock_achievement_repository.get_by_id.return_value = sample_achievement
        mock_achievement_repository.list_all.return_value = [sample_achievement]

        # Initially not unlocked
        mock_user_achievement_repository.has_unlocked.return_value = False

        # Unlock achievement
        ua = UserAchievement(
            user_id="user-123",
            achievement_id=sample_achievement.id,
        )
        mock_user_achievement_repository.unlock_achievement.return_value = ua

        result = await achievement_service.unlock_achievement(
            user_id="user-123",
            achievement_id=sample_achievement.id,
        )
        assert result.success is True

        # Now simulate it being unlocked
        mock_user_achievement_repository.has_unlocked.return_value = True
        mock_user_achievement_repository.get_user_achievements.return_value = [ua]

        # Verify it's now unlocked
        is_unlocked = await achievement_service.has_unlocked(
            "user-123", sample_achievement.id
        )
        assert is_unlocked is True

        # Get stats
        stats = await achievement_service.get_user_achievement_stats("user-123")
        assert stats.total_unlocked == 1

    @pytest.mark.asyncio
    async def test_progress_tracking_flow(
        self,
        achievement_service,
        mock_achievement_repository,
        mock_user_achievement_repository,
    ):
        """Test progress tracking until completion."""
        # Achievement with threshold of 10
        achievement = AchievementDefinition(
            id="collector",
            name="Collector",
            category=AchievementCategory.COLLECTION,
            points=50,
            is_active=True,
            unlock_condition={
                "type": "threshold",
                "field": "items_collected",
                "threshold": 10,
            },
        )

        mock_achievement_repository.get_by_id.return_value = achievement
        mock_user_achievement_repository.has_unlocked.return_value = False
        mock_user_achievement_repository.get_unlock_record.return_value = None

        # Increment to 5
        result = await achievement_service.increment_progress(
            user_id="user-123",
            achievement_id=achievement.id,
            amount=5,
        )
        assert result.progress == 5
        assert result.is_complete is False

        # Increment to 10 (complete)
        ua = UserAchievement(
            user_id="user-123",
            achievement_id=achievement.id,
        )
        mock_user_achievement_repository.unlock_achievement.return_value = ua

        # Simulate having 5 progress already
        existing_ua = UserAchievement(
            user_id="user-123",
            achievement_id=achievement.id,
            progress=5,
        )
        mock_user_achievement_repository.get_unlock_record.return_value = existing_ua

        result = await achievement_service.increment_progress(
            user_id="user-123",
            achievement_id=achievement.id,
            amount=5,
        )
        assert result.progress == 10
        assert result.is_complete is True

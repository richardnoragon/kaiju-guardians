"""Unit tests for Achievement models.

Tests cover:
- AchievementCategory enum
- AchievementDefinition creation with default and custom values
- AchievementDefinition serialization (to_dict)
- AchievementDefinition deserialization (from_dict)
- AchievementDefinition validation (validate method)
- AchievementDefinition equality and hashing (__eq__, __hash__)
- UserAchievement creation with default and custom values
- UserAchievement serialization (to_dict)
- UserAchievement deserialization (from_dict)
- UserAchievement validation (validate method)
- UserAchievement equality and hashing (__eq__, __hash__)
- Common use cases and edge cases
"""

import json
import uuid
from datetime import datetime, timezone

import pytest

from src.kaiju_guardians.accounts.models.achievement import (
    AchievementCategory,
    AchievementDefinition,
    UserAchievement,
    _utcnow,
)

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def sample_achievement_id() -> str:
    """Return a sample achievement UUID."""
    return "a1b2c3d4-e5f6-7890-abcd-ef1234567890"


@pytest.fixture
def sample_user_id() -> str:
    """Return a sample user UUID."""
    return "11111111-2222-3333-4444-555555555555"


@pytest.fixture
def sample_achievement_definition(sample_achievement_id: str) -> AchievementDefinition:
    """Return a sample AchievementDefinition instance."""
    return AchievementDefinition(
        id=sample_achievement_id,
        name="First Victory",
        description="Win your first battle",
        category=AchievementCategory.COMBAT,
        points=50,
    )


@pytest.fixture
def full_achievement_definition(sample_achievement_id: str) -> AchievementDefinition:
    """Return a fully populated AchievementDefinition instance."""
    return AchievementDefinition(
        id=sample_achievement_id,
        name="Master Guardian",
        description="Complete all guardian training missions",
        category=AchievementCategory.PROGRESSION,
        points=500,
        is_hidden=True,
        is_active=True,
        icon="assets/achievements/master_guardian.png",
        unlock_condition={"missions_completed": 100, "level": 50},
        created_at=datetime(2025, 12, 26, 10, 30, 0, tzinfo=timezone.utc),
    )


@pytest.fixture
def sample_user_achievement(
    sample_user_id: str, sample_achievement_id: str
) -> UserAchievement:
    """Return a sample UserAchievement instance."""
    return UserAchievement(
        user_id=sample_user_id,
        achievement_id=sample_achievement_id,
    )


@pytest.fixture
def full_user_achievement(
    sample_user_id: str, sample_achievement_id: str
) -> UserAchievement:
    """Return a fully populated UserAchievement instance."""
    return UserAchievement(
        id="99999999-8888-7777-6666-555544443333",
        user_id=sample_user_id,
        achievement_id=sample_achievement_id,
        unlocked_at=datetime(2025, 12, 26, 15, 45, 0, tzinfo=timezone.utc),
        progress=100,
    )


# =============================================================================
# Test _utcnow Helper
# =============================================================================


class TestUtcNowHelper:
    """Tests for the _utcnow helper function."""

    def test_returns_datetime(self) -> None:
        """Should return a datetime object."""
        result = _utcnow()
        assert isinstance(result, datetime)

    def test_is_timezone_aware(self) -> None:
        """Should return timezone-aware datetime."""
        result = _utcnow()
        assert result.tzinfo is not None
        assert result.tzinfo == timezone.utc

    def test_is_utc(self) -> None:
        """Should return UTC time."""
        result = _utcnow()
        assert result.tzinfo == timezone.utc


# =============================================================================
# Test AchievementCategory Enum
# =============================================================================


class TestAchievementCategory:
    """Tests for AchievementCategory enum."""

    def test_combat_category(self) -> None:
        """Should have combat category."""
        assert AchievementCategory.COMBAT.value == "combat"

    def test_exploration_category(self) -> None:
        """Should have exploration category."""
        assert AchievementCategory.EXPLORATION.value == "exploration"

    def test_social_category(self) -> None:
        """Should have social category."""
        assert AchievementCategory.SOCIAL.value == "social"

    def test_progression_category(self) -> None:
        """Should have progression category."""
        assert AchievementCategory.PROGRESSION.value == "progression"

    def test_skill_category(self) -> None:
        """Should have skill category."""
        assert AchievementCategory.SKILL.value == "skill"

    def test_hidden_category(self) -> None:
        """Should have hidden category."""
        assert AchievementCategory.HIDDEN.value == "hidden"

    def test_collection_category(self) -> None:
        """Should have collection category."""
        assert AchievementCategory.COLLECTION.value == "collection"

    def test_is_string_enum(self) -> None:
        """Should be a string-based enum."""
        assert isinstance(AchievementCategory.COMBAT.value, str)
        assert str(AchievementCategory.COMBAT) == "AchievementCategory.COMBAT"


# =============================================================================
# Test AchievementDefinition Creation
# =============================================================================


class TestAchievementDefinitionCreation:
    """Tests for AchievementDefinition instantiation."""

    def test_default_id_generated(self) -> None:
        """Should generate UUID for id by default."""
        achievement = AchievementDefinition(name="Test Achievement")
        assert len(achievement.id) == 36
        uuid.UUID(achievement.id)  # Verify valid UUID format

    def test_custom_id(self, sample_achievement_id: str) -> None:
        """Should accept custom id."""
        achievement = AchievementDefinition(
            id=sample_achievement_id, name="Test Achievement"
        )
        assert achievement.id == sample_achievement_id

    def test_default_name_empty(self) -> None:
        """Should default name to empty string."""
        achievement = AchievementDefinition()
        assert achievement.name == ""

    def test_custom_name(self) -> None:
        """Should accept custom name."""
        achievement = AchievementDefinition(name="First Blood")
        assert achievement.name == "First Blood"

    def test_default_description_empty(self) -> None:
        """Should default description to empty string."""
        achievement = AchievementDefinition(name="Test")
        assert achievement.description == ""

    def test_custom_description(self) -> None:
        """Should accept custom description."""
        achievement = AchievementDefinition(
            name="Test", description="Complete the tutorial"
        )
        assert achievement.description == "Complete the tutorial"

    def test_default_category_progression(self) -> None:
        """Should default category to PROGRESSION."""
        achievement = AchievementDefinition(name="Test")
        assert achievement.category == AchievementCategory.PROGRESSION

    def test_custom_category(self) -> None:
        """Should accept custom category."""
        achievement = AchievementDefinition(
            name="Test", category=AchievementCategory.COMBAT
        )
        assert achievement.category == AchievementCategory.COMBAT

    def test_default_points(self) -> None:
        """Should default points to 10."""
        achievement = AchievementDefinition(name="Test")
        assert achievement.points == 10

    def test_custom_points(self) -> None:
        """Should accept custom points."""
        achievement = AchievementDefinition(name="Test", points=100)
        assert achievement.points == 100

    def test_default_is_hidden_false(self) -> None:
        """Should default is_hidden to False."""
        achievement = AchievementDefinition(name="Test")
        assert achievement.is_hidden is False

    def test_custom_is_hidden(self) -> None:
        """Should accept custom is_hidden."""
        achievement = AchievementDefinition(name="Test", is_hidden=True)
        assert achievement.is_hidden is True

    def test_default_is_active_true(self) -> None:
        """Should default is_active to True."""
        achievement = AchievementDefinition(name="Test")
        assert achievement.is_active is True

    def test_custom_is_active(self) -> None:
        """Should accept custom is_active."""
        achievement = AchievementDefinition(name="Test", is_active=False)
        assert achievement.is_active is False

    def test_default_icon_empty(self) -> None:
        """Should default icon to empty string."""
        achievement = AchievementDefinition(name="Test")
        assert achievement.icon == ""

    def test_custom_icon(self) -> None:
        """Should accept custom icon path."""
        achievement = AchievementDefinition(name="Test", icon="icons/star.png")
        assert achievement.icon == "icons/star.png"

    def test_default_unlock_condition_empty(self) -> None:
        """Should default unlock_condition to empty dict."""
        achievement = AchievementDefinition(name="Test")
        assert achievement.unlock_condition == {}

    def test_custom_unlock_condition(self) -> None:
        """Should accept custom unlock_condition."""
        condition = {"kills": 100, "without_dying": True}
        achievement = AchievementDefinition(name="Test", unlock_condition=condition)
        assert achievement.unlock_condition == condition

    def test_default_created_at_now(self) -> None:
        """Should default created_at to current UTC time."""
        before = _utcnow()
        achievement = AchievementDefinition(name="Test")
        after = _utcnow()

        assert before <= achievement.created_at <= after
        assert achievement.created_at.tzinfo == timezone.utc


# =============================================================================
# Test AchievementDefinition to_dict Serialization
# =============================================================================


class TestAchievementDefinitionToDict:
    """Tests for AchievementDefinition.to_dict() method."""

    def test_includes_all_fields(
        self, full_achievement_definition: AchievementDefinition
    ) -> None:
        """Should include all fields in output."""
        result = full_achievement_definition.to_dict()

        assert "id" in result
        assert "name" in result
        assert "description" in result
        assert "category" in result
        assert "points" in result
        assert "is_hidden" in result
        assert "is_active" in result
        assert "icon" in result
        assert "unlock_condition" in result
        assert "created_at" in result

    def test_category_serialized_as_string(
        self, full_achievement_definition: AchievementDefinition
    ) -> None:
        """Should serialize category as string value."""
        result = full_achievement_definition.to_dict()
        assert result["category"] == "progression"

    def test_created_at_iso_format(
        self, full_achievement_definition: AchievementDefinition
    ) -> None:
        """Should serialize created_at as ISO format string."""
        result = full_achievement_definition.to_dict()
        assert result["created_at"] == "2025-12-26T10:30:00+00:00"

    def test_unlock_condition_preserved(
        self, full_achievement_definition: AchievementDefinition
    ) -> None:
        """Should preserve unlock_condition dict."""
        result = full_achievement_definition.to_dict()
        assert result["unlock_condition"] == {"missions_completed": 100, "level": 50}

    def test_output_is_json_serializable(
        self, full_achievement_definition: AchievementDefinition
    ) -> None:
        """Should produce JSON-serializable output."""
        result = full_achievement_definition.to_dict()
        json.dumps(result)  # Should not raise


# =============================================================================
# Test AchievementDefinition from_dict Deserialization
# =============================================================================


class TestAchievementDefinitionFromDict:
    """Tests for AchievementDefinition.from_dict() classmethod."""

    def test_deserialize_full_data(self) -> None:
        """Should deserialize all fields from dictionary."""
        data = {
            "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            "name": "Champion",
            "description": "Win 100 battles",
            "category": "combat",
            "points": 200,
            "is_hidden": False,
            "is_active": True,
            "icon": "icons/champion.png",
            "unlock_condition": {"wins": 100},
            "created_at": "2025-12-26T10:30:00+00:00",
        }
        result = AchievementDefinition.from_dict(data)

        assert result.id == data["id"]
        assert result.name == data["name"]
        assert result.description == data["description"]
        assert result.category == AchievementCategory.COMBAT
        assert result.points == 200
        assert result.is_hidden is False
        assert result.is_active is True
        assert result.icon == "icons/champion.png"
        assert result.unlock_condition == {"wins": 100}

    def test_generates_id_if_missing(self) -> None:
        """Should generate UUID if id not provided."""
        data = {"name": "Test"}
        result = AchievementDefinition.from_dict(data)
        assert len(result.id) == 36
        uuid.UUID(result.id)

    def test_defaults_category_if_missing(self) -> None:
        """Should default category to PROGRESSION if missing."""
        data = {"name": "Test"}
        result = AchievementDefinition.from_dict(data)
        assert result.category == AchievementCategory.PROGRESSION

    def test_handles_invalid_category(self) -> None:
        """Should default to PROGRESSION for invalid category."""
        data = {"name": "Test", "category": "invalid_category"}
        result = AchievementDefinition.from_dict(data)
        assert result.category == AchievementCategory.PROGRESSION

    def test_defaults_points_if_missing(self) -> None:
        """Should default points to 10 if missing."""
        data = {"name": "Test"}
        result = AchievementDefinition.from_dict(data)
        assert result.points == 10

    def test_defaults_created_at_to_now(self) -> None:
        """Should default created_at to current time if missing."""
        data = {"name": "Test"}
        before = _utcnow()
        result = AchievementDefinition.from_dict(data)
        after = _utcnow()

        assert before <= result.created_at <= after

    def test_roundtrip_serialization(
        self, full_achievement_definition: AchievementDefinition
    ) -> None:
        """Should preserve data through to_dict/from_dict roundtrip."""
        data = full_achievement_definition.to_dict()
        restored = AchievementDefinition.from_dict(data)

        assert restored.id == full_achievement_definition.id
        assert restored.name == full_achievement_definition.name
        assert restored.description == full_achievement_definition.description
        assert restored.category == full_achievement_definition.category
        assert restored.points == full_achievement_definition.points
        assert restored.is_hidden == full_achievement_definition.is_hidden
        assert restored.is_active == full_achievement_definition.is_active
        assert restored.icon == full_achievement_definition.icon
        assert restored.unlock_condition == full_achievement_definition.unlock_condition


# =============================================================================
# Test AchievementDefinition validate Method
# =============================================================================


class TestAchievementDefinitionValidate:
    """Tests for AchievementDefinition.validate() method."""

    def test_valid_achievement(
        self, full_achievement_definition: AchievementDefinition
    ) -> None:
        """Should return True for valid achievement."""
        assert full_achievement_definition.validate() is True

    def test_invalid_id_too_short(self) -> None:
        """Should return False if id is not UUID length."""
        achievement = AchievementDefinition(id="short", name="Test")
        assert achievement.validate() is False

    def test_invalid_id_too_long(self) -> None:
        """Should return False if id is too long."""
        achievement = AchievementDefinition(id="a" * 50, name="Test")
        assert achievement.validate() is False

    def test_invalid_name_empty(self) -> None:
        """Should return False if name is empty."""
        achievement = AchievementDefinition(
            id="a" * 36,
            name="",
        )
        assert achievement.validate() is False

    def test_invalid_name_too_long(self) -> None:
        """Should return False if name exceeds 100 characters."""
        achievement = AchievementDefinition(
            id="a" * 36,
            name="a" * 101,
        )
        assert achievement.validate() is False

    def test_valid_name_max_length(self) -> None:
        """Should return True if name is exactly 100 characters."""
        achievement = AchievementDefinition(
            id="a" * 36,
            name="a" * 100,
        )
        assert achievement.validate() is True

    def test_invalid_points_negative(self) -> None:
        """Should return False if points is negative."""
        achievement = AchievementDefinition(
            id="a" * 36,
            name="Test",
            points=-10,
        )
        assert achievement.validate() is False

    def test_invalid_points_too_high(self) -> None:
        """Should return False if points exceeds 1000."""
        achievement = AchievementDefinition(
            id="a" * 36,
            name="Test",
            points=1001,
        )
        assert achievement.validate() is False

    def test_valid_points_zero(self) -> None:
        """Should return True if points is 0."""
        achievement = AchievementDefinition(
            id="a" * 36,
            name="Test",
            points=0,
        )
        assert achievement.validate() is True

    def test_valid_points_max(self) -> None:
        """Should return True if points is exactly 1000."""
        achievement = AchievementDefinition(
            id="a" * 36,
            name="Test",
            points=1000,
        )
        assert achievement.validate() is True


# =============================================================================
# Test AchievementDefinition Equality and Hashing
# =============================================================================


class TestAchievementDefinitionEquality:
    """Tests for AchievementDefinition.__eq__() method."""

    def test_equal_same_id(self) -> None:
        """Should be equal if same id."""
        id1 = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
        achievement1 = AchievementDefinition(id=id1, name="First")
        achievement2 = AchievementDefinition(id=id1, name="Second")
        assert achievement1 == achievement2

    def test_not_equal_different_id(self) -> None:
        """Should not be equal if different id."""
        achievement1 = AchievementDefinition(
            id="a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            name="Test",
        )
        achievement2 = AchievementDefinition(
            id="99999999-8888-7777-6666-555544443333",
            name="Test",
        )
        assert achievement1 != achievement2

    def test_not_equal_to_non_achievement(self) -> None:
        """Should not be equal to non-AchievementDefinition objects."""
        achievement = AchievementDefinition(name="Test")
        assert achievement != "not an achievement"
        assert achievement != 123
        assert achievement != {"id": achievement.id}
        assert achievement != None  # noqa: E711


class TestAchievementDefinitionHashing:
    """Tests for AchievementDefinition.__hash__() method."""

    def test_hash_based_on_id(self) -> None:
        """Should hash based on id."""
        id1 = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
        achievement = AchievementDefinition(id=id1, name="Test")
        assert hash(achievement) == hash(id1)

    def test_equal_achievements_same_hash(self) -> None:
        """Equal achievements should have same hash."""
        id1 = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
        achievement1 = AchievementDefinition(id=id1, name="First")
        achievement2 = AchievementDefinition(id=id1, name="Second")
        assert hash(achievement1) == hash(achievement2)

    def test_can_be_used_in_set(self) -> None:
        """Should be usable in sets."""
        id1 = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
        id2 = "99999999-8888-7777-6666-555544443333"
        achievement1 = AchievementDefinition(id=id1, name="First")
        achievement2 = AchievementDefinition(id=id2, name="Second")
        achievement3 = AchievementDefinition(id=id1, name="Third")  # Same id as 1

        achievement_set = {achievement1, achievement2, achievement3}
        assert len(achievement_set) == 2

    def test_can_be_used_as_dict_key(self) -> None:
        """Should be usable as dictionary key."""
        achievement = AchievementDefinition(name="Test")
        d = {achievement: "test_value"}
        assert d[achievement] == "test_value"


# =============================================================================
# Test UserAchievement Creation
# =============================================================================


class TestUserAchievementCreation:
    """Tests for UserAchievement instantiation."""

    def test_default_id_generated(self) -> None:
        """Should generate UUID for id by default."""
        user_achievement = UserAchievement(
            user_id="a" * 36,
            achievement_id="b" * 36,
        )
        assert len(user_achievement.id) == 36
        uuid.UUID(user_achievement.id)

    def test_custom_id(self) -> None:
        """Should accept custom id."""
        custom_id = "12345678-1234-1234-1234-123456789012"
        user_achievement = UserAchievement(
            id=custom_id,
            user_id="a" * 36,
            achievement_id="b" * 36,
        )
        assert user_achievement.id == custom_id

    def test_user_id_stored(self, sample_user_id: str) -> None:
        """Should store user_id correctly."""
        user_achievement = UserAchievement(
            user_id=sample_user_id,
            achievement_id="b" * 36,
        )
        assert user_achievement.user_id == sample_user_id

    def test_achievement_id_stored(self, sample_achievement_id: str) -> None:
        """Should store achievement_id correctly."""
        user_achievement = UserAchievement(
            user_id="a" * 36,
            achievement_id=sample_achievement_id,
        )
        assert user_achievement.achievement_id == sample_achievement_id

    def test_default_unlocked_at_now(self) -> None:
        """Should default unlocked_at to current UTC time."""
        before = _utcnow()
        user_achievement = UserAchievement(
            user_id="a" * 36,
            achievement_id="b" * 36,
        )
        after = _utcnow()

        assert before <= user_achievement.unlocked_at <= after
        assert user_achievement.unlocked_at.tzinfo == timezone.utc

    def test_custom_unlocked_at(self) -> None:
        """Should accept custom unlocked_at."""
        custom_time = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        user_achievement = UserAchievement(
            user_id="a" * 36,
            achievement_id="b" * 36,
            unlocked_at=custom_time,
        )
        assert user_achievement.unlocked_at == custom_time

    def test_default_progress_none(self) -> None:
        """Should default progress to None."""
        user_achievement = UserAchievement(
            user_id="a" * 36,
            achievement_id="b" * 36,
        )
        assert user_achievement.progress is None

    def test_custom_progress(self) -> None:
        """Should accept custom progress."""
        user_achievement = UserAchievement(
            user_id="a" * 36,
            achievement_id="b" * 36,
            progress=75,
        )
        assert user_achievement.progress == 75


# =============================================================================
# Test UserAchievement to_dict Serialization
# =============================================================================


class TestUserAchievementToDict:
    """Tests for UserAchievement.to_dict() method."""

    def test_includes_required_fields(
        self, sample_user_achievement: UserAchievement
    ) -> None:
        """Should include all required fields in output."""
        result = sample_user_achievement.to_dict()

        assert "id" in result
        assert "user_id" in result
        assert "achievement_id" in result
        assert "unlocked_at" in result

    def test_excludes_progress_when_none(
        self, sample_user_achievement: UserAchievement
    ) -> None:
        """Should exclude progress when it's None."""
        result = sample_user_achievement.to_dict()
        assert "progress" not in result

    def test_includes_progress_when_set(
        self, full_user_achievement: UserAchievement
    ) -> None:
        """Should include progress when set."""
        result = full_user_achievement.to_dict()
        assert "progress" in result
        assert result["progress"] == 100

    def test_unlocked_at_iso_format(
        self, full_user_achievement: UserAchievement
    ) -> None:
        """Should serialize unlocked_at as ISO format string."""
        result = full_user_achievement.to_dict()
        assert result["unlocked_at"] == "2025-12-26T15:45:00+00:00"

    def test_output_is_json_serializable(
        self, full_user_achievement: UserAchievement
    ) -> None:
        """Should produce JSON-serializable output."""
        result = full_user_achievement.to_dict()
        json.dumps(result)  # Should not raise


# =============================================================================
# Test UserAchievement from_dict Deserialization
# =============================================================================


class TestUserAchievementFromDict:
    """Tests for UserAchievement.from_dict() classmethod."""

    def test_deserialize_full_data(self) -> None:
        """Should deserialize all fields from dictionary."""
        data = {
            "id": "12345678-1234-1234-1234-123456789012",
            "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            "achievement_id": "99999999-8888-7777-6666-555544443333",
            "unlocked_at": "2025-12-26T10:30:00+00:00",
            "progress": 50,
        }
        result = UserAchievement.from_dict(data)

        assert result.id == data["id"]
        assert result.user_id == data["user_id"]
        assert result.achievement_id == data["achievement_id"]
        assert result.unlocked_at == datetime(
            2025, 12, 26, 10, 30, 0, tzinfo=timezone.utc
        )
        assert result.progress == 50

    def test_generates_id_if_missing(self) -> None:
        """Should generate UUID if id not provided."""
        data = {
            "user_id": "a" * 36,
            "achievement_id": "b" * 36,
        }
        result = UserAchievement.from_dict(data)
        assert len(result.id) == 36
        uuid.UUID(result.id)

    def test_defaults_user_id_to_empty(self) -> None:
        """Should default user_id to empty string if missing."""
        data = {"achievement_id": "b" * 36}
        result = UserAchievement.from_dict(data)
        assert result.user_id == ""

    def test_defaults_achievement_id_to_empty(self) -> None:
        """Should default achievement_id to empty string if missing."""
        data = {"user_id": "a" * 36}
        result = UserAchievement.from_dict(data)
        assert result.achievement_id == ""

    def test_defaults_unlocked_at_to_now(self) -> None:
        """Should default unlocked_at to current time if missing."""
        data = {
            "user_id": "a" * 36,
            "achievement_id": "b" * 36,
        }
        before = _utcnow()
        result = UserAchievement.from_dict(data)
        after = _utcnow()

        assert before <= result.unlocked_at <= after

    def test_defaults_progress_to_none(self) -> None:
        """Should default progress to None if missing."""
        data = {
            "user_id": "a" * 36,
            "achievement_id": "b" * 36,
        }
        result = UserAchievement.from_dict(data)
        assert result.progress is None

    def test_roundtrip_serialization(
        self, full_user_achievement: UserAchievement
    ) -> None:
        """Should preserve data through to_dict/from_dict roundtrip."""
        data = full_user_achievement.to_dict()
        restored = UserAchievement.from_dict(data)

        assert restored.id == full_user_achievement.id
        assert restored.user_id == full_user_achievement.user_id
        assert restored.achievement_id == full_user_achievement.achievement_id
        assert restored.unlocked_at == full_user_achievement.unlocked_at
        assert restored.progress == full_user_achievement.progress


# =============================================================================
# Test UserAchievement validate Method
# =============================================================================


class TestUserAchievementValidate:
    """Tests for UserAchievement.validate() method."""

    def test_valid_user_achievement(
        self, full_user_achievement: UserAchievement
    ) -> None:
        """Should return True for valid user achievement."""
        assert full_user_achievement.validate() is True

    def test_valid_without_progress(
        self, sample_user_achievement: UserAchievement
    ) -> None:
        """Should return True when progress is None."""
        assert sample_user_achievement.validate() is True

    def test_invalid_id_too_short(self) -> None:
        """Should return False if id is not UUID length."""
        user_achievement = UserAchievement(
            id="short",
            user_id="a" * 36,
            achievement_id="b" * 36,
        )
        assert user_achievement.validate() is False

    def test_invalid_user_id_too_short(self) -> None:
        """Should return False if user_id is not UUID length."""
        user_achievement = UserAchievement(
            user_id="short",
            achievement_id="b" * 36,
        )
        assert user_achievement.validate() is False

    def test_invalid_user_id_empty(self) -> None:
        """Should return False if user_id is empty."""
        user_achievement = UserAchievement(
            user_id="",
            achievement_id="b" * 36,
        )
        assert user_achievement.validate() is False

    def test_invalid_achievement_id_too_short(self) -> None:
        """Should return False if achievement_id is not UUID length."""
        user_achievement = UserAchievement(
            user_id="a" * 36,
            achievement_id="short",
        )
        assert user_achievement.validate() is False

    def test_invalid_achievement_id_empty(self) -> None:
        """Should return False if achievement_id is empty."""
        user_achievement = UserAchievement(
            user_id="a" * 36,
            achievement_id="",
        )
        assert user_achievement.validate() is False

    def test_invalid_progress_negative(self) -> None:
        """Should return False if progress is negative."""
        user_achievement = UserAchievement(
            user_id="a" * 36,
            achievement_id="b" * 36,
            progress=-1,
        )
        assert user_achievement.validate() is False

    def test_valid_progress_zero(self) -> None:
        """Should return True if progress is 0."""
        user_achievement = UserAchievement(
            user_id="a" * 36,
            achievement_id="b" * 36,
            progress=0,
        )
        assert user_achievement.validate() is True


# =============================================================================
# Test UserAchievement Equality and Hashing
# =============================================================================


class TestUserAchievementEquality:
    """Tests for UserAchievement.__eq__() method."""

    def test_equal_same_id(self) -> None:
        """Should be equal if same id."""
        id1 = "12345678-1234-1234-1234-123456789012"
        user_achievement1 = UserAchievement(
            id=id1,
            user_id="a" * 36,
            achievement_id="b" * 36,
        )
        user_achievement2 = UserAchievement(
            id=id1,
            user_id="c" * 36,
            achievement_id="d" * 36,
        )
        assert user_achievement1 == user_achievement2

    def test_not_equal_different_id(self) -> None:
        """Should not be equal if different id."""
        user_achievement1 = UserAchievement(
            id="12345678-1234-1234-1234-123456789012",
            user_id="a" * 36,
            achievement_id="b" * 36,
        )
        user_achievement2 = UserAchievement(
            id="87654321-4321-4321-4321-210987654321",
            user_id="a" * 36,
            achievement_id="b" * 36,
        )
        assert user_achievement1 != user_achievement2

    def test_not_equal_to_non_user_achievement(self) -> None:
        """Should not be equal to non-UserAchievement objects."""
        user_achievement = UserAchievement(
            user_id="a" * 36,
            achievement_id="b" * 36,
        )
        assert user_achievement != "not a user achievement"
        assert user_achievement != 123
        assert user_achievement != {"id": user_achievement.id}
        assert user_achievement != None  # noqa: E711


class TestUserAchievementHashing:
    """Tests for UserAchievement.__hash__() method."""

    def test_hash_based_on_id(self) -> None:
        """Should hash based on id."""
        id1 = "12345678-1234-1234-1234-123456789012"
        user_achievement = UserAchievement(
            id=id1,
            user_id="a" * 36,
            achievement_id="b" * 36,
        )
        assert hash(user_achievement) == hash(id1)

    def test_equal_user_achievements_same_hash(self) -> None:
        """Equal UserAchievements should have same hash."""
        id1 = "12345678-1234-1234-1234-123456789012"
        user_achievement1 = UserAchievement(
            id=id1,
            user_id="a" * 36,
            achievement_id="b" * 36,
        )
        user_achievement2 = UserAchievement(
            id=id1,
            user_id="c" * 36,
            achievement_id="d" * 36,
        )
        assert hash(user_achievement1) == hash(user_achievement2)

    def test_can_be_used_in_set(self) -> None:
        """Should be usable in sets."""
        id1 = "12345678-1234-1234-1234-123456789012"
        id2 = "87654321-4321-4321-4321-210987654321"
        user_achievement1 = UserAchievement(
            id=id1,
            user_id="a" * 36,
            achievement_id="b" * 36,
        )
        user_achievement2 = UserAchievement(
            id=id2,
            user_id="a" * 36,
            achievement_id="b" * 36,
        )
        user_achievement3 = UserAchievement(
            id=id1,  # Same id as 1
            user_id="c" * 36,
            achievement_id="d" * 36,
        )

        user_achievement_set = {user_achievement1, user_achievement2, user_achievement3}
        assert len(user_achievement_set) == 2

    def test_can_be_used_as_dict_key(self) -> None:
        """Should be usable as dictionary key."""
        user_achievement = UserAchievement(
            user_id="a" * 36,
            achievement_id="b" * 36,
        )
        d = {user_achievement: "test_value"}
        assert d[user_achievement] == "test_value"


# =============================================================================
# Test Use Cases
# =============================================================================


class TestAchievementUseCases:
    """Tests for common Achievement use cases."""

    def test_combat_achievement_definition(self) -> None:
        """Should create a combat achievement."""
        achievement = AchievementDefinition(
            id="a" * 36,
            name="First Blood",
            description="Defeat your first enemy",
            category=AchievementCategory.COMBAT,
            points=25,
            icon="icons/first_blood.png",
            unlock_condition={"enemies_defeated": 1},
        )
        assert achievement.category == AchievementCategory.COMBAT
        assert achievement.validate() is True

    def test_hidden_achievement_definition(self) -> None:
        """Should create a hidden achievement."""
        achievement = AchievementDefinition(
            id="b" * 36,
            name="Secret Discovery",
            description="Find the hidden easter egg",
            category=AchievementCategory.HIDDEN,
            points=100,
            is_hidden=True,
        )
        assert achievement.is_hidden is True
        assert achievement.validate() is True

    def test_multi_stage_achievement_progress(self) -> None:
        """Should track progress for multi-stage achievements."""
        user_achievement = UserAchievement(
            user_id="a" * 36,
            achievement_id="b" * 36,
            progress=50,  # 50% complete
        )
        assert user_achievement.progress == 50
        assert user_achievement.validate() is True

    def test_completed_achievement(self) -> None:
        """Should mark achievement as fully completed."""
        user_achievement = UserAchievement(
            user_id="a" * 36,
            achievement_id="b" * 36,
            progress=100,  # Fully complete
        )
        assert user_achievement.progress == 100
        assert user_achievement.validate() is True

    def test_user_multiple_achievements(self) -> None:
        """User can have multiple achievements."""
        user_id = "a" * 36
        achievement1 = UserAchievement(
            user_id=user_id,
            achievement_id="b" * 36,
        )
        achievement2 = UserAchievement(
            user_id=user_id,
            achievement_id="c" * 36,
        )

        # Different IDs mean they are different records
        assert achievement1 != achievement2
        assert achievement1.user_id == achievement2.user_id

    def test_achievement_timeline(self) -> None:
        """Should track when achievement was unlocked."""
        unlock_time = datetime(2025, 12, 25, 8, 0, 0, tzinfo=timezone.utc)

        user_achievement = UserAchievement(
            user_id="a" * 36,
            achievement_id="b" * 36,
            unlocked_at=unlock_time,
        )

        assert user_achievement.unlocked_at == unlock_time

    def test_predefined_achievement_categories(self) -> None:
        """Should work with all predefined categories."""
        categories = [
            AchievementCategory.COMBAT,
            AchievementCategory.EXPLORATION,
            AchievementCategory.SOCIAL,
            AchievementCategory.PROGRESSION,
            AchievementCategory.SKILL,
            AchievementCategory.HIDDEN,
            AchievementCategory.COLLECTION,
        ]

        for category in categories:
            achievement = AchievementDefinition(
                id="a" * 36,
                name=f"Test {category.value}",
                category=category,
            )
            assert achievement.validate() is True
            assert achievement.category == category

    def test_inactive_achievement(self) -> None:
        """Should support inactive achievements."""
        achievement = AchievementDefinition(
            id="a" * 36,
            name="Deprecated Achievement",
            is_active=False,
        )
        assert achievement.is_active is False
        assert achievement.validate() is True

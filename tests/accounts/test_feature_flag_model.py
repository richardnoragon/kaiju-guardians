"""Unit tests for FeatureFlag model.

Tests cover:
- FeatureFlag creation with default and custom values
- Serialization to dictionary (to_dict)
- Deserialization from dictionary (from_dict)
- Data validation (validate method)
- Enable/disable/toggle operations
- Role-based access checking (is_accessible_by_role)
- Equality and hashing (__eq__, __hash__)
- Common use cases and edge cases
"""

import json
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from src.kaiju_guardians.accounts.models.feature_flag import FeatureFlag, _utcnow

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def sample_flag_id() -> str:
    """Return a sample feature flag UUID."""
    return "11111111-2222-3333-4444-555555555555"


@pytest.fixture
def sample_user_id() -> str:
    """Return a sample user UUID."""
    return "a1b2c3d4-e5f6-7890-abcd-ef1234567890"


@pytest.fixture
def sample_role_id() -> str:
    """Return a sample role UUID."""
    return "99999999-8888-7777-6666-555555555555"


@pytest.fixture
def minimal_flag() -> FeatureFlag:
    """Return a minimal FeatureFlag instance with just name."""
    return FeatureFlag(name="test_feature")


@pytest.fixture
def full_flag(
    sample_flag_id: str, sample_user_id: str, sample_role_id: str
) -> FeatureFlag:
    """Return a fully populated FeatureFlag instance."""
    return FeatureFlag(
        id=sample_flag_id,
        name="dark_mode",
        description="Enable dark mode theme for the UI",
        is_enabled=True,
        role_override=sample_role_id,
        metadata={"category": "ui", "rollout_percentage": 100},
        created_at=datetime(2025, 12, 1, 10, 0, 0, tzinfo=timezone.utc),
        updated_at=datetime(2025, 12, 26, 15, 30, 0, tzinfo=timezone.utc),
        modified_by=sample_user_id,
    )


@pytest.fixture
def disabled_flag(sample_flag_id: str) -> FeatureFlag:
    """Return a disabled FeatureFlag instance."""
    return FeatureFlag(
        id=sample_flag_id,
        name="beta_feature",
        description="A beta feature not yet enabled",
        is_enabled=False,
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

    def test_returns_current_time(self) -> None:
        """Should return approximately current time."""
        before = datetime.now(timezone.utc)
        result = _utcnow()
        after = datetime.now(timezone.utc)
        assert before <= result <= after


# =============================================================================
# Test FeatureFlag Creation
# =============================================================================


class TestFeatureFlagCreation:
    """Tests for FeatureFlag creation and default values."""

    def test_create_minimal_flag(self) -> None:
        """Should create flag with default values."""
        flag = FeatureFlag(name="test_feature")
        assert flag.name == "test_feature"
        assert flag.description == ""
        assert flag.is_enabled is False
        assert flag.role_override is None
        assert flag.metadata == {}
        assert flag.modified_by is None

    def test_create_with_default_id(self) -> None:
        """Should generate UUID v4 for id by default."""
        flag = FeatureFlag(name="test")
        assert len(flag.id) == 36
        # Verify it's a valid UUID
        uuid.UUID(flag.id)

    def test_create_with_custom_id(self, sample_flag_id: str) -> None:
        """Should accept custom id."""
        flag = FeatureFlag(id=sample_flag_id, name="test")
        assert flag.id == sample_flag_id

    def test_create_with_all_fields(self, full_flag: FeatureFlag) -> None:
        """Should create flag with all fields populated."""
        assert full_flag.name == "dark_mode"
        assert full_flag.description == "Enable dark mode theme for the UI"
        assert full_flag.is_enabled is True
        assert full_flag.role_override is not None
        assert full_flag.metadata == {"category": "ui", "rollout_percentage": 100}
        assert full_flag.modified_by is not None

    def test_default_timestamps_are_timezone_aware(self) -> None:
        """Should set timezone-aware default timestamps."""
        flag = FeatureFlag(name="test")
        assert flag.created_at.tzinfo == timezone.utc
        assert flag.updated_at.tzinfo == timezone.utc

    def test_default_timestamps_are_current(self) -> None:
        """Should set timestamps to current time."""
        before = _utcnow()
        flag = FeatureFlag(name="test")
        after = _utcnow()
        assert before <= flag.created_at <= after
        assert before <= flag.updated_at <= after

    def test_each_flag_gets_unique_id(self) -> None:
        """Should generate unique IDs for each flag."""
        flag1 = FeatureFlag(name="test1")
        flag2 = FeatureFlag(name="test2")
        assert flag1.id != flag2.id


# =============================================================================
# Test FeatureFlag to_dict
# =============================================================================


class TestFeatureFlagToDict:
    """Tests for FeatureFlag.to_dict() method."""

    def test_to_dict_contains_all_fields(self, full_flag: FeatureFlag) -> None:
        """Should contain all flag fields."""
        result = full_flag.to_dict()
        expected_keys = {
            "id",
            "name",
            "description",
            "is_enabled",
            "role_override",
            "metadata",
            "created_at",
            "updated_at",
            "modified_by",
        }
        assert set(result.keys()) == expected_keys

    def test_to_dict_correct_values(self, full_flag: FeatureFlag) -> None:
        """Should have correct values."""
        result = full_flag.to_dict()
        assert result["name"] == "dark_mode"
        assert result["description"] == "Enable dark mode theme for the UI"
        assert result["is_enabled"] is True
        assert result["metadata"] == {"category": "ui", "rollout_percentage": 100}

    def test_to_dict_datetime_as_isoformat(self, full_flag: FeatureFlag) -> None:
        """Should serialize datetime as ISO format string."""
        result = full_flag.to_dict()
        assert result["created_at"] == "2025-12-01T10:00:00+00:00"
        assert result["updated_at"] == "2025-12-26T15:30:00+00:00"

    def test_to_dict_is_json_serializable(self, full_flag: FeatureFlag) -> None:
        """Should be JSON serializable."""
        result = full_flag.to_dict()
        json_str = json.dumps(result)
        assert isinstance(json_str, str)

    def test_to_dict_minimal_flag(self, minimal_flag: FeatureFlag) -> None:
        """Should work with minimal flag."""
        result = minimal_flag.to_dict()
        assert result["name"] == "test_feature"
        assert result["description"] == ""
        assert result["is_enabled"] is False
        assert result["role_override"] is None
        assert result["metadata"] == {}
        assert result["modified_by"] is None


# =============================================================================
# Test FeatureFlag from_dict
# =============================================================================


class TestFeatureFlagFromDict:
    """Tests for FeatureFlag.from_dict() classmethod."""

    def test_from_dict_full_data(
        self, sample_flag_id: str, sample_user_id: str, sample_role_id: str
    ) -> None:
        """Should create flag from complete dictionary."""
        data = {
            "id": sample_flag_id,
            "name": "multiplayer",
            "description": "Enable multiplayer features",
            "is_enabled": True,
            "role_override": sample_role_id,
            "metadata": {"max_players": 4},
            "created_at": "2025-12-01T10:00:00+00:00",
            "updated_at": "2025-12-26T12:00:00+00:00",
            "modified_by": sample_user_id,
        }
        flag = FeatureFlag.from_dict(data)
        assert flag.id == sample_flag_id
        assert flag.name == "multiplayer"
        assert flag.description == "Enable multiplayer features"
        assert flag.is_enabled is True
        assert flag.role_override == sample_role_id
        assert flag.metadata == {"max_players": 4}
        assert flag.modified_by == sample_user_id

    def test_from_dict_minimal_data(self) -> None:
        """Should create flag from minimal dictionary with defaults."""
        data = {"name": "test_feature"}
        flag = FeatureFlag.from_dict(data)
        assert flag.name == "test_feature"
        assert flag.description == ""
        assert flag.is_enabled is False
        assert flag.role_override is None
        assert flag.metadata == {}
        assert flag.modified_by is None

    def test_from_dict_generates_id_if_missing(self) -> None:
        """Should generate UUID if id not provided."""
        data = {"name": "test"}
        flag = FeatureFlag.from_dict(data)
        assert len(flag.id) == 36
        uuid.UUID(flag.id)  # Should not raise

    def test_from_dict_parses_datetime(self) -> None:
        """Should parse datetime strings correctly."""
        data = {
            "name": "test",
            "created_at": "2025-12-01T10:00:00+00:00",
            "updated_at": "2025-12-26T15:30:00+00:00",
        }
        flag = FeatureFlag.from_dict(data)
        assert flag.created_at == datetime(2025, 12, 1, 10, 0, 0, tzinfo=timezone.utc)
        assert flag.updated_at == datetime(2025, 12, 26, 15, 30, 0, tzinfo=timezone.utc)

    def test_from_dict_defaults_timestamps_if_missing(self) -> None:
        """Should use current time if timestamps not provided."""
        before = _utcnow()
        data = {"name": "test"}
        flag = FeatureFlag.from_dict(data)
        after = _utcnow()
        assert before <= flag.created_at <= after
        assert before <= flag.updated_at <= after

    def test_from_dict_roundtrip(self, full_flag: FeatureFlag) -> None:
        """Should roundtrip through to_dict and from_dict."""
        data = full_flag.to_dict()
        restored = FeatureFlag.from_dict(data)
        assert restored.id == full_flag.id
        assert restored.name == full_flag.name
        assert restored.description == full_flag.description
        assert restored.is_enabled == full_flag.is_enabled
        assert restored.role_override == full_flag.role_override
        assert restored.metadata == full_flag.metadata
        assert restored.modified_by == full_flag.modified_by


# =============================================================================
# Test FeatureFlag validate
# =============================================================================


class TestFeatureFlagValidate:
    """Tests for FeatureFlag.validate() method."""

    def test_validate_valid_flag(self, full_flag: FeatureFlag) -> None:
        """Should return True for valid flag."""
        assert full_flag.validate() is True

    def test_validate_valid_minimal_flag(self) -> None:
        """Should return True for valid minimal flag with name."""
        flag = FeatureFlag(name="test")
        assert flag.validate() is True

    def test_validate_empty_name_invalid(self, sample_flag_id: str) -> None:
        """Should return False for empty name."""
        flag = FeatureFlag(id=sample_flag_id, name="")
        assert flag.validate() is False

    def test_validate_name_too_long(self, sample_flag_id: str) -> None:
        """Should return False for name > 100 characters."""
        flag = FeatureFlag(id=sample_flag_id, name="x" * 101)
        assert flag.validate() is False

    def test_validate_name_max_length(self, sample_flag_id: str) -> None:
        """Should return True for name at max length (100 chars)."""
        flag = FeatureFlag(id=sample_flag_id, name="x" * 100)
        assert flag.validate() is True

    def test_validate_description_too_long(self, sample_flag_id: str) -> None:
        """Should return False for description > 500 characters."""
        flag = FeatureFlag(id=sample_flag_id, name="test", description="x" * 501)
        assert flag.validate() is False

    def test_validate_description_max_length(self, sample_flag_id: str) -> None:
        """Should return True for description at max length (500 chars)."""
        flag = FeatureFlag(id=sample_flag_id, name="test", description="x" * 500)
        assert flag.validate() is True

    def test_validate_invalid_id_length(self) -> None:
        """Should return False for invalid id length."""
        flag = FeatureFlag(id="short", name="test")
        assert flag.validate() is False

    def test_validate_invalid_role_override_length(self, sample_flag_id: str) -> None:
        """Should return False for invalid role_override length."""
        flag = FeatureFlag(id=sample_flag_id, name="test", role_override="short")
        assert flag.validate() is False

    def test_validate_valid_role_override(
        self, sample_flag_id: str, sample_role_id: str
    ) -> None:
        """Should return True for valid role_override UUID."""
        flag = FeatureFlag(id=sample_flag_id, name="test", role_override=sample_role_id)
        assert flag.validate() is True

    def test_validate_none_role_override_valid(self, sample_flag_id: str) -> None:
        """Should return True when role_override is None."""
        flag = FeatureFlag(id=sample_flag_id, name="test", role_override=None)
        assert flag.validate() is True

    def test_validate_invalid_modified_by_length(self, sample_flag_id: str) -> None:
        """Should return False for invalid modified_by length."""
        flag = FeatureFlag(id=sample_flag_id, name="test", modified_by="short")
        assert flag.validate() is False

    def test_validate_valid_modified_by(
        self, sample_flag_id: str, sample_user_id: str
    ) -> None:
        """Should return True for valid modified_by UUID."""
        flag = FeatureFlag(id=sample_flag_id, name="test", modified_by=sample_user_id)
        assert flag.validate() is True

    def test_validate_none_modified_by_valid(self, sample_flag_id: str) -> None:
        """Should return True when modified_by is None."""
        flag = FeatureFlag(id=sample_flag_id, name="test", modified_by=None)
        assert flag.validate() is True


# =============================================================================
# Test FeatureFlag enable/disable/toggle
# =============================================================================


class TestFeatureFlagEnableDisableToggle:
    """Tests for enable(), disable(), and toggle() methods."""

    def test_enable_sets_is_enabled_true(self, disabled_flag: FeatureFlag) -> None:
        """Should set is_enabled to True."""
        assert disabled_flag.is_enabled is False
        disabled_flag.enable()
        assert disabled_flag.is_enabled is True

    def test_enable_updates_timestamp(self, disabled_flag: FeatureFlag) -> None:
        """Should update updated_at timestamp."""
        old_updated = disabled_flag.updated_at
        disabled_flag.enable()
        assert disabled_flag.updated_at >= old_updated

    def test_enable_sets_modified_by(
        self, disabled_flag: FeatureFlag, sample_user_id: str
    ) -> None:
        """Should set modified_by when provided."""
        disabled_flag.enable(modified_by=sample_user_id)
        assert disabled_flag.modified_by == sample_user_id

    def test_disable_sets_is_enabled_false(self, full_flag: FeatureFlag) -> None:
        """Should set is_enabled to False."""
        assert full_flag.is_enabled is True
        full_flag.disable()
        assert full_flag.is_enabled is False

    def test_disable_updates_timestamp(self) -> None:
        """Should update updated_at timestamp."""
        flag = FeatureFlag(name="test", is_enabled=True)
        old_updated = flag.updated_at
        flag.disable()
        assert flag.updated_at >= old_updated

    def test_disable_sets_modified_by(
        self, full_flag: FeatureFlag, sample_user_id: str
    ) -> None:
        """Should set modified_by when provided."""
        full_flag.disable(modified_by=sample_user_id)
        assert full_flag.modified_by == sample_user_id

    def test_toggle_from_disabled_to_enabled(self, disabled_flag: FeatureFlag) -> None:
        """Should toggle from disabled to enabled."""
        assert disabled_flag.is_enabled is False
        disabled_flag.toggle()
        assert disabled_flag.is_enabled is True

    def test_toggle_from_enabled_to_disabled(self, full_flag: FeatureFlag) -> None:
        """Should toggle from enabled to disabled."""
        assert full_flag.is_enabled is True
        full_flag.toggle()
        assert full_flag.is_enabled is False

    def test_toggle_updates_timestamp(self, disabled_flag: FeatureFlag) -> None:
        """Should update updated_at timestamp."""
        old_updated = disabled_flag.updated_at
        disabled_flag.toggle()
        assert disabled_flag.updated_at >= old_updated

    def test_toggle_sets_modified_by(
        self, disabled_flag: FeatureFlag, sample_user_id: str
    ) -> None:
        """Should set modified_by when provided."""
        disabled_flag.toggle(modified_by=sample_user_id)
        assert disabled_flag.modified_by == sample_user_id

    def test_toggle_twice_returns_to_original(self, disabled_flag: FeatureFlag) -> None:
        """Should return to original state after toggling twice."""
        original = disabled_flag.is_enabled
        disabled_flag.toggle()
        disabled_flag.toggle()
        assert disabled_flag.is_enabled == original


# =============================================================================
# Test FeatureFlag is_accessible_by_role
# =============================================================================


class TestFeatureFlagIsAccessibleByRole:
    """Tests for is_accessible_by_role() method."""

    def test_enabled_flag_accessible_by_any_role(self, full_flag: FeatureFlag) -> None:
        """Should return True for enabled flag regardless of role."""
        assert full_flag.is_enabled is True
        assert full_flag.is_accessible_by_role("any-role-id-here-12345678901") is True
        assert full_flag.is_accessible_by_role(None) is True

    def test_disabled_flag_not_accessible_without_override(
        self, disabled_flag: FeatureFlag
    ) -> None:
        """Should return False for disabled flag without role override."""
        assert disabled_flag.is_enabled is False
        assert disabled_flag.role_override is None
        assert (
            disabled_flag.is_accessible_by_role("some-role-id-here-123456789") is False
        )

    def test_disabled_flag_accessible_with_matching_role_override(
        self, sample_flag_id: str, sample_role_id: str
    ) -> None:
        """Should return True for disabled flag with matching role override."""
        flag = FeatureFlag(
            id=sample_flag_id,
            name="test",
            is_enabled=False,
            role_override=sample_role_id,
        )
        assert flag.is_accessible_by_role(sample_role_id) is True

    def test_disabled_flag_not_accessible_with_wrong_role(
        self, sample_flag_id: str, sample_role_id: str
    ) -> None:
        """Should return False for disabled flag with non-matching role."""
        flag = FeatureFlag(
            id=sample_flag_id,
            name="test",
            is_enabled=False,
            role_override=sample_role_id,
        )
        assert flag.is_accessible_by_role("different-role-id-here-12345") is False

    def test_disabled_flag_not_accessible_with_none_role(
        self, sample_flag_id: str, sample_role_id: str
    ) -> None:
        """Should return False for disabled flag when role is None."""
        flag = FeatureFlag(
            id=sample_flag_id,
            name="test",
            is_enabled=False,
            role_override=sample_role_id,
        )
        assert flag.is_accessible_by_role(None) is False


# =============================================================================
# Test FeatureFlag Equality
# =============================================================================


class TestFeatureFlagEquality:
    """Tests for FeatureFlag equality comparison."""

    def test_same_id_are_equal(self, sample_flag_id: str) -> None:
        """Should be equal if IDs match."""
        flag1 = FeatureFlag(id=sample_flag_id, name="test1")
        flag2 = FeatureFlag(id=sample_flag_id, name="test2")
        assert flag1 == flag2

    def test_different_ids_not_equal(self) -> None:
        """Should not be equal if IDs differ."""
        flag1 = FeatureFlag(name="test")
        flag2 = FeatureFlag(name="test")
        assert flag1 != flag2

    def test_not_equal_to_non_feature_flag(self, full_flag: FeatureFlag) -> None:
        """Should not be equal to non-FeatureFlag objects."""
        assert full_flag != "not-a-flag"
        assert full_flag != 123
        assert full_flag != {"id": full_flag.id}
        assert full_flag != None

    def test_reflexive_equality(self, full_flag: FeatureFlag) -> None:
        """Should be equal to itself."""
        assert full_flag == full_flag


# =============================================================================
# Test FeatureFlag Hashing
# =============================================================================


class TestFeatureFlagHashing:
    """Tests for FeatureFlag hashing."""

    def test_same_id_same_hash(self, sample_flag_id: str) -> None:
        """Should have same hash if IDs match."""
        flag1 = FeatureFlag(id=sample_flag_id, name="test1")
        flag2 = FeatureFlag(id=sample_flag_id, name="test2")
        assert hash(flag1) == hash(flag2)

    def test_can_be_used_in_set(self, full_flag: FeatureFlag) -> None:
        """Should be usable in sets."""
        flag_set = {full_flag}
        assert full_flag in flag_set

    def test_can_be_used_as_dict_key(self, full_flag: FeatureFlag) -> None:
        """Should be usable as dictionary key."""
        flag_dict = {full_flag: "value"}
        assert flag_dict[full_flag] == "value"

    def test_set_deduplicates_same_id(self, sample_flag_id: str) -> None:
        """Should deduplicate flags with same ID in sets."""
        flag1 = FeatureFlag(id=sample_flag_id, name="test1")
        flag2 = FeatureFlag(id=sample_flag_id, name="test2")
        flag_set = {flag1, flag2}
        assert len(flag_set) == 1

    def test_hash_is_consistent(self, full_flag: FeatureFlag) -> None:
        """Should return consistent hash value."""
        hash1 = hash(full_flag)
        hash2 = hash(full_flag)
        assert hash1 == hash2


# =============================================================================
# Test FeatureFlag Use Cases
# =============================================================================


class TestFeatureFlagUseCases:
    """Tests for common use cases."""

    def test_create_ui_feature_flag(self) -> None:
        """Should create a UI feature flag."""
        flag = FeatureFlag(
            name="new_dashboard",
            description="Enable the new dashboard layout",
            is_enabled=False,
            metadata={"category": "ui", "release_version": "2.0"},
        )
        assert flag.validate() is True
        assert flag.is_enabled is False

    def test_create_beta_feature_with_role_override(self, sample_role_id: str) -> None:
        """Should create beta feature accessible to specific role."""
        flag = FeatureFlag(
            name="beta_multiplayer",
            description="Beta multiplayer feature",
            is_enabled=False,
            role_override=sample_role_id,
        )
        # General users can't access
        assert flag.is_accessible_by_role(None) is False
        # Beta testers (with role_override) can access
        assert flag.is_accessible_by_role(sample_role_id) is True

    def test_gradual_rollout_workflow(self) -> None:
        """Should support gradual rollout workflow."""
        flag = FeatureFlag(
            name="new_combat_system",
            description="New combat mechanics",
            is_enabled=False,
            metadata={"rollout_percentage": 0},
        )

        # Start disabled
        assert flag.is_enabled is False

        # Enable for general availability
        flag.enable(modified_by="admin-user-id-00000000000000000")
        assert flag.is_enabled is True
        assert flag.modified_by == "admin-user-id-00000000000000000"

    def test_emergency_disable_workflow(self, sample_user_id: str) -> None:
        """Should support emergency disable workflow."""
        flag = FeatureFlag(
            name="experimental_feature",
            is_enabled=True,
        )

        # Emergency disable
        flag.disable(modified_by=sample_user_id)
        assert flag.is_enabled is False
        assert flag.modified_by == sample_user_id

    def test_serialize_for_storage(self, full_flag: FeatureFlag) -> None:
        """Should serialize for JSON storage."""
        data = full_flag.to_dict()
        json_str = json.dumps(data)

        # Restore from storage
        loaded_data = json.loads(json_str)
        restored = FeatureFlag.from_dict(loaded_data)

        assert restored.id == full_flag.id
        assert restored.name == full_flag.name
        assert restored.is_enabled == full_flag.is_enabled

    def test_feature_flag_comparison_in_collection(self) -> None:
        """Should support comparison operations in collections."""
        flags = [
            FeatureFlag(name="feature_a"),
            FeatureFlag(name="feature_b"),
            FeatureFlag(name="feature_c"),
        ]

        # Find enabled flags
        enabled = [f for f in flags if f.is_enabled]
        assert len(enabled) == 0

        # Enable some
        flags[0].enable()
        flags[2].enable()

        enabled = [f for f in flags if f.is_enabled]
        assert len(enabled) == 2

    def test_feature_flags_with_categories(self) -> None:
        """Should support categorization via metadata."""
        ui_flag = FeatureFlag(name="dark_mode", metadata={"category": "ui"})
        gameplay_flag = FeatureFlag(name="hard_mode", metadata={"category": "gameplay"})

        flags = [ui_flag, gameplay_flag]

        ui_flags = [f for f in flags if f.metadata.get("category") == "ui"]
        assert len(ui_flags) == 1
        assert ui_flags[0].name == "dark_mode"

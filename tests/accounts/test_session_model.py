"""Unit tests for Session model.

Tests cover:
- Session creation with default and custom values
- Serialization to dictionary (to_dict)
- Deserialization from dictionary (from_dict)
- Data validation (validate method)
- Duration calculation (calculate_duration method)
- Session ending (end method)
- Equality and hashing (__eq__, __hash__)
- Common use cases and edge cases
"""

import json
import time
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from src.kaiju_guardians.accounts.models.session import Session, _utcnow

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def sample_user_id() -> str:
    """Return a sample user UUID."""
    return "a1b2c3d4-e5f6-7890-abcd-ef1234567890"


@pytest.fixture
def sample_session_id() -> str:
    """Return a sample session UUID."""
    return "11111111-2222-3333-4444-555555555555"


@pytest.fixture
def sample_session(sample_user_id: str) -> Session:
    """Return a sample Session instance."""
    return Session(user_id=sample_user_id)


@pytest.fixture
def full_session(sample_session_id: str, sample_user_id: str) -> Session:
    """Return a fully populated Session instance."""
    return Session(
        id=sample_session_id,
        user_id=sample_user_id,
        started_at=datetime(2025, 12, 26, 10, 0, 0, tzinfo=timezone.utc),
        ended_at=datetime(2025, 12, 26, 12, 30, 0, tzinfo=timezone.utc),
        duration_seconds=9000.0,  # 2.5 hours
        is_active=False,
        metadata={"game_mode": "story", "zone": "temple_of_titans"},
    )


@pytest.fixture
def active_session(sample_user_id: str) -> Session:
    """Return an active Session instance."""
    return Session(
        user_id=sample_user_id,
        started_at=datetime(2025, 12, 26, 14, 0, 0, tzinfo=timezone.utc),
        is_active=True,
        metadata={"game_mode": "arcade"},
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
# Test Session Creation
# =============================================================================


class TestSessionCreation:
    """Tests for Session instantiation."""

    def test_default_id_generated(self, sample_user_id: str) -> None:
        """Should generate UUID for id by default."""
        session = Session(user_id=sample_user_id)
        assert len(session.id) == 36
        uuid.UUID(session.id)  # Verify valid UUID format

    def test_custom_id(self, sample_session_id: str, sample_user_id: str) -> None:
        """Should accept custom id."""
        session = Session(id=sample_session_id, user_id=sample_user_id)
        assert session.id == sample_session_id

    def test_user_id_stored(self, sample_user_id: str) -> None:
        """Should store user_id correctly."""
        session = Session(user_id=sample_user_id)
        assert session.user_id == sample_user_id

    def test_default_user_id_empty(self) -> None:
        """Should default user_id to empty string."""
        session = Session()
        assert session.user_id == ""

    def test_default_started_at_now(self) -> None:
        """Should default started_at to current UTC time."""
        before = _utcnow()
        session = Session(user_id="a" * 36)
        after = _utcnow()

        assert before <= session.started_at <= after
        assert session.started_at.tzinfo == timezone.utc

    def test_custom_started_at(self) -> None:
        """Should accept custom started_at."""
        custom_time = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        session = Session(user_id="a" * 36, started_at=custom_time)
        assert session.started_at == custom_time

    def test_default_ended_at_none(self) -> None:
        """Should default ended_at to None."""
        session = Session(user_id="a" * 36)
        assert session.ended_at is None

    def test_custom_ended_at(self) -> None:
        """Should accept custom ended_at."""
        end_time = datetime(2025, 1, 1, 14, 0, 0, tzinfo=timezone.utc)
        session = Session(user_id="a" * 36, ended_at=end_time)
        assert session.ended_at == end_time

    def test_default_duration_zero(self) -> None:
        """Should default duration_seconds to 0."""
        session = Session(user_id="a" * 36)
        assert session.duration_seconds == 0.0

    def test_custom_duration(self) -> None:
        """Should accept custom duration_seconds."""
        session = Session(user_id="a" * 36, duration_seconds=3600.0)
        assert session.duration_seconds == 3600.0

    def test_default_is_active_true(self) -> None:
        """Should default is_active to True."""
        session = Session(user_id="a" * 36)
        assert session.is_active is True

    def test_custom_is_active(self) -> None:
        """Should accept custom is_active."""
        session = Session(user_id="a" * 36, is_active=False)
        assert session.is_active is False

    def test_default_metadata_empty(self) -> None:
        """Should default metadata to empty dict."""
        session = Session(user_id="a" * 36)
        assert session.metadata == {}

    def test_custom_metadata(self) -> None:
        """Should accept custom metadata."""
        metadata = {"game_mode": "boss_rush", "difficulty": "hard"}
        session = Session(user_id="a" * 36, metadata=metadata)
        assert session.metadata == metadata


# =============================================================================
# Test to_dict Serialization
# =============================================================================


class TestSessionToDict:
    """Tests for Session.to_dict() method."""

    def test_includes_all_fields(self, full_session: Session) -> None:
        """Should include all fields in output."""
        result = full_session.to_dict()

        assert "id" in result
        assert "user_id" in result
        assert "started_at" in result
        assert "ended_at" in result
        assert "duration_seconds" in result
        assert "is_active" in result
        assert "metadata" in result

    def test_id_in_output(self, full_session: Session, sample_session_id: str) -> None:
        """Should include id in output."""
        result = full_session.to_dict()
        assert result["id"] == sample_session_id

    def test_user_id_in_output(
        self, full_session: Session, sample_user_id: str
    ) -> None:
        """Should include user_id in output."""
        result = full_session.to_dict()
        assert result["user_id"] == sample_user_id

    def test_started_at_iso_format(self, full_session: Session) -> None:
        """Should serialize started_at as ISO format string."""
        result = full_session.to_dict()
        assert result["started_at"] == "2025-12-26T10:00:00+00:00"

    def test_ended_at_iso_format(self, full_session: Session) -> None:
        """Should serialize ended_at as ISO format string."""
        result = full_session.to_dict()
        assert result["ended_at"] == "2025-12-26T12:30:00+00:00"

    def test_ended_at_none_preserved(self, sample_session: Session) -> None:
        """Should preserve None for ended_at."""
        result = sample_session.to_dict()
        assert result["ended_at"] is None

    def test_duration_in_output(self, full_session: Session) -> None:
        """Should include duration_seconds in output."""
        result = full_session.to_dict()
        assert result["duration_seconds"] == 9000.0

    def test_is_active_in_output(self, full_session: Session) -> None:
        """Should include is_active in output."""
        result = full_session.to_dict()
        assert result["is_active"] is False

    def test_metadata_preserved(self, full_session: Session) -> None:
        """Should preserve metadata dict."""
        result = full_session.to_dict()
        assert result["metadata"] == {"game_mode": "story", "zone": "temple_of_titans"}

    def test_output_is_json_serializable(self, full_session: Session) -> None:
        """Should produce JSON-serializable output."""
        result = full_session.to_dict()
        json.dumps(result)  # Should not raise


# =============================================================================
# Test from_dict Deserialization
# =============================================================================


class TestSessionFromDict:
    """Tests for Session.from_dict() classmethod."""

    def test_deserialize_full_data(self) -> None:
        """Should deserialize all fields from dictionary."""
        data = {
            "id": "11111111-2222-3333-4444-555555555555",
            "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            "started_at": "2025-12-26T10:00:00+00:00",
            "ended_at": "2025-12-26T12:30:00+00:00",
            "duration_seconds": 9000.0,
            "is_active": False,
            "metadata": {"game_mode": "story"},
        }
        result = Session.from_dict(data)

        assert result.id == data["id"]
        assert result.user_id == data["user_id"]
        assert result.started_at == datetime(
            2025, 12, 26, 10, 0, 0, tzinfo=timezone.utc
        )
        assert result.ended_at == datetime(2025, 12, 26, 12, 30, 0, tzinfo=timezone.utc)
        assert result.duration_seconds == 9000.0
        assert result.is_active is False
        assert result.metadata == {"game_mode": "story"}

    def test_generates_id_if_missing(self) -> None:
        """Should generate UUID if id not provided."""
        data = {"user_id": "a" * 36}
        result = Session.from_dict(data)
        assert len(result.id) == 36
        uuid.UUID(result.id)

    def test_defaults_user_id_to_empty(self) -> None:
        """Should default user_id to empty string if missing."""
        data = {}
        result = Session.from_dict(data)
        assert result.user_id == ""

    def test_defaults_started_at_to_now(self) -> None:
        """Should default started_at to current time if missing."""
        data = {"user_id": "a" * 36}
        before = _utcnow()
        result = Session.from_dict(data)
        after = _utcnow()

        assert before <= result.started_at <= after

    def test_defaults_ended_at_to_none(self) -> None:
        """Should default ended_at to None if missing."""
        data = {"user_id": "a" * 36}
        result = Session.from_dict(data)
        assert result.ended_at is None

    def test_defaults_duration_to_zero(self) -> None:
        """Should default duration_seconds to 0 if missing."""
        data = {"user_id": "a" * 36}
        result = Session.from_dict(data)
        assert result.duration_seconds == 0.0

    def test_defaults_is_active_to_true(self) -> None:
        """Should default is_active to True if missing."""
        data = {"user_id": "a" * 36}
        result = Session.from_dict(data)
        assert result.is_active is True

    def test_defaults_metadata_to_empty(self) -> None:
        """Should default metadata to empty dict if missing."""
        data = {"user_id": "a" * 36}
        result = Session.from_dict(data)
        assert result.metadata == {}

    def test_roundtrip_serialization(self, full_session: Session) -> None:
        """Should preserve data through to_dict/from_dict roundtrip."""
        data = full_session.to_dict()
        restored = Session.from_dict(data)

        assert restored.id == full_session.id
        assert restored.user_id == full_session.user_id
        assert restored.started_at == full_session.started_at
        assert restored.ended_at == full_session.ended_at
        assert restored.duration_seconds == full_session.duration_seconds
        assert restored.is_active == full_session.is_active
        assert restored.metadata == full_session.metadata


# =============================================================================
# Test calculate_duration Method
# =============================================================================


class TestSessionCalculateDuration:
    """Tests for Session.calculate_duration() method."""

    def test_duration_with_ended_at(self) -> None:
        """Should calculate duration from start to end."""
        start = datetime(2025, 12, 26, 10, 0, 0, tzinfo=timezone.utc)
        end = datetime(2025, 12, 26, 12, 30, 0, tzinfo=timezone.utc)

        session = Session(
            user_id="a" * 36,
            started_at=start,
            ended_at=end,
            is_active=False,
        )

        duration = session.calculate_duration()
        assert duration == 9000.0  # 2.5 hours in seconds

    def test_duration_active_session(self) -> None:
        """Should calculate duration from start to now for active session."""
        start = _utcnow() - timedelta(hours=1)

        session = Session(
            user_id="a" * 36,
            started_at=start,
            is_active=True,
        )

        duration = session.calculate_duration()
        # Should be approximately 1 hour (3600 seconds), with some tolerance
        assert 3599.0 <= duration <= 3602.0

    def test_duration_inactive_no_ended_at(self) -> None:
        """Should return stored duration if inactive without ended_at."""
        session = Session(
            user_id="a" * 36,
            is_active=False,
            duration_seconds=1800.0,  # 30 minutes
        )

        duration = session.calculate_duration()
        assert duration == 1800.0

    def test_duration_zero_for_instant_session(self) -> None:
        """Should return 0 for session that starts and ends at same time."""
        now = _utcnow()
        session = Session(
            user_id="a" * 36,
            started_at=now,
            ended_at=now,
            is_active=False,
        )

        duration = session.calculate_duration()
        assert duration == 0.0


# =============================================================================
# Test end Method
# =============================================================================


class TestSessionEnd:
    """Tests for Session.end() method."""

    def test_end_sets_ended_at(self, sample_user_id: str) -> None:
        """Should set ended_at to current time."""
        session = Session(user_id=sample_user_id)
        before = _utcnow()
        session.end()
        after = _utcnow()

        assert session.ended_at is not None
        assert before <= session.ended_at <= after

    def test_end_sets_is_active_false(self, sample_user_id: str) -> None:
        """Should set is_active to False."""
        session = Session(user_id=sample_user_id)
        assert session.is_active is True

        session.end()
        assert session.is_active is False

    def test_end_calculates_duration(self, sample_user_id: str) -> None:
        """Should calculate and set duration_seconds."""
        start = _utcnow() - timedelta(minutes=30)
        session = Session(user_id=sample_user_id, started_at=start)

        session.end()

        # Duration should be approximately 30 minutes (1800 seconds)
        assert 1799.0 <= session.duration_seconds <= 1802.0

    def test_end_can_be_called_multiple_times(self, sample_user_id: str) -> None:
        """Should handle being called multiple times."""
        session = Session(user_id=sample_user_id)
        session.end()
        first_ended_at = session.ended_at

        # Small delay
        time.sleep(0.01)
        session.end()
        second_ended_at = session.ended_at

        # Second call should update the ended_at time
        assert second_ended_at is not None
        assert second_ended_at >= first_ended_at


# =============================================================================
# Test validate Method
# =============================================================================


class TestSessionValidate:
    """Tests for Session.validate() method."""

    def test_valid_session(self, full_session: Session) -> None:
        """Should return True for valid session."""
        assert full_session.validate() is True

    def test_valid_active_session(self, active_session: Session) -> None:
        """Should return True for valid active session."""
        assert active_session.validate() is True

    def test_invalid_id_too_short(self, sample_user_id: str) -> None:
        """Should return False if id is not UUID length."""
        session = Session(id="short", user_id=sample_user_id)
        assert session.validate() is False

    def test_invalid_id_too_long(self, sample_user_id: str) -> None:
        """Should return False if id is too long."""
        session = Session(id="a" * 50, user_id=sample_user_id)
        assert session.validate() is False

    def test_invalid_user_id_too_short(self) -> None:
        """Should return False if user_id is not UUID length."""
        session = Session(user_id="short")
        assert session.validate() is False

    def test_invalid_user_id_empty(self) -> None:
        """Should return False if user_id is empty."""
        session = Session(user_id="")
        assert session.validate() is False

    def test_invalid_duration_negative(self, sample_user_id: str) -> None:
        """Should return False if duration_seconds is negative."""
        session = Session(user_id=sample_user_id, duration_seconds=-100.0)
        assert session.validate() is False

    def test_valid_duration_zero(self, sample_user_id: str) -> None:
        """Should return True if duration_seconds is 0."""
        session = Session(user_id=sample_user_id, duration_seconds=0.0)
        assert session.validate() is True

    def test_invalid_ended_before_started(self, sample_user_id: str) -> None:
        """Should return False if ended_at is before started_at."""
        start = datetime(2025, 12, 26, 12, 0, 0, tzinfo=timezone.utc)
        end = datetime(2025, 12, 26, 10, 0, 0, tzinfo=timezone.utc)  # Before start

        session = Session(
            user_id=sample_user_id,
            started_at=start,
            ended_at=end,
        )
        assert session.validate() is False

    def test_valid_ended_same_as_started(self, sample_user_id: str) -> None:
        """Should return True if ended_at equals started_at."""
        now = _utcnow()
        session = Session(
            user_id=sample_user_id,
            started_at=now,
            ended_at=now,
        )
        assert session.validate() is True


# =============================================================================
# Test Equality and Hashing
# =============================================================================


class TestSessionEquality:
    """Tests for Session.__eq__() method."""

    def test_equal_same_id(self, sample_user_id: str) -> None:
        """Should be equal if same id."""
        id1 = "11111111-2222-3333-4444-555555555555"
        session1 = Session(id=id1, user_id=sample_user_id)
        session2 = Session(id=id1, user_id="b" * 36)
        assert session1 == session2

    def test_not_equal_different_id(self, sample_user_id: str) -> None:
        """Should not be equal if different id."""
        session1 = Session(
            id="11111111-2222-3333-4444-555555555555",
            user_id=sample_user_id,
        )
        session2 = Session(
            id="99999999-8888-7777-6666-555544443333",
            user_id=sample_user_id,
        )
        assert session1 != session2

    def test_not_equal_to_non_session(self, sample_session: Session) -> None:
        """Should not be equal to non-Session objects."""
        assert sample_session != "not a session"
        assert sample_session != 123
        assert sample_session != {"id": sample_session.id}
        assert sample_session != None  # noqa: E711


class TestSessionHashing:
    """Tests for Session.__hash__() method."""

    def test_hash_based_on_id(self, sample_user_id: str) -> None:
        """Should hash based on id."""
        id1 = "11111111-2222-3333-4444-555555555555"
        session = Session(id=id1, user_id=sample_user_id)
        assert hash(session) == hash(id1)

    def test_equal_sessions_same_hash(self, sample_user_id: str) -> None:
        """Equal Sessions should have same hash."""
        id1 = "11111111-2222-3333-4444-555555555555"
        session1 = Session(id=id1, user_id=sample_user_id)
        session2 = Session(id=id1, user_id="b" * 36)
        assert hash(session1) == hash(session2)

    def test_can_be_used_in_set(self, sample_user_id: str) -> None:
        """Should be usable in sets."""
        id1 = "11111111-2222-3333-4444-555555555555"
        id2 = "99999999-8888-7777-6666-555544443333"
        session1 = Session(id=id1, user_id=sample_user_id)
        session2 = Session(id=id2, user_id=sample_user_id)
        session3 = Session(id=id1, user_id="b" * 36)  # Same id as 1

        session_set = {session1, session2, session3}
        assert len(session_set) == 2

    def test_can_be_used_as_dict_key(self, sample_session: Session) -> None:
        """Should be usable as dictionary key."""
        d = {sample_session: "test_value"}
        assert d[sample_session] == "test_value"


# =============================================================================
# Test Use Cases
# =============================================================================


class TestSessionUseCases:
    """Tests for common Session use cases."""

    def test_new_game_session(self, sample_user_id: str) -> None:
        """Should create a new active game session."""
        session = Session(
            user_id=sample_user_id,
            metadata={"game_mode": "story", "difficulty": "normal"},
        )

        assert session.is_active is True
        assert session.ended_at is None
        assert session.duration_seconds == 0.0
        assert session.validate() is True

    def test_end_game_session(self, sample_user_id: str) -> None:
        """Should properly end a game session."""
        start_time = _utcnow() - timedelta(hours=2)
        session = Session(
            user_id=sample_user_id,
            started_at=start_time,
            metadata={"game_mode": "arcade"},
        )

        session.end()

        assert session.is_active is False
        assert session.ended_at is not None
        assert session.duration_seconds > 7199.0  # ~2 hours
        assert session.validate() is True

    def test_session_with_achievements(self, sample_user_id: str) -> None:
        """Should track achievements in metadata."""
        session = Session(
            user_id=sample_user_id,
            metadata={
                "game_mode": "boss_rush",
                "achievements_earned": ["first_victory", "boss_slayer"],
                "bosses_defeated": 3,
            },
        )

        assert len(session.metadata["achievements_earned"]) == 2
        assert session.metadata["bosses_defeated"] == 3

    def test_session_zone_tracking(self, sample_user_id: str) -> None:
        """Should track zones visited in metadata."""
        session = Session(
            user_id=sample_user_id,
            metadata={
                "zones_visited": ["temple_of_titans", "crystal_caverns"],
                "current_zone": "crystal_caverns",
            },
        )

        assert "temple_of_titans" in session.metadata["zones_visited"]
        assert session.metadata["current_zone"] == "crystal_caverns"

    def test_multiple_sessions_for_user(self, sample_user_id: str) -> None:
        """User can have multiple session records."""
        session1 = Session(user_id=sample_user_id)
        session2 = Session(user_id=sample_user_id)

        # Different IDs mean they are different sessions
        assert session1 != session2
        assert session1.user_id == session2.user_id

    def test_session_duration_precision(self, sample_user_id: str) -> None:
        """Should maintain precision in duration calculation."""
        start = datetime(2025, 12, 26, 10, 0, 0, 500000, tzinfo=timezone.utc)
        end = datetime(2025, 12, 26, 10, 0, 1, 750000, tzinfo=timezone.utc)

        session = Session(
            user_id=sample_user_id,
            started_at=start,
            ended_at=end,
            is_active=False,
        )

        duration = session.calculate_duration()
        assert abs(duration - 1.25) < 0.001  # 1.25 seconds

    def test_session_serialization_for_storage(self, full_session: Session) -> None:
        """Should serialize to dict suitable for JSON storage."""
        data = full_session.to_dict()

        # Verify all values are JSON-compatible types
        assert isinstance(data["id"], str)
        assert isinstance(data["user_id"], str)
        assert isinstance(data["started_at"], str)
        assert isinstance(data["ended_at"], str)
        assert isinstance(data["duration_seconds"], (int, float))
        assert isinstance(data["is_active"], bool)
        assert isinstance(data["metadata"], dict)

        # Verify can be serialized to JSON and back
        json_str = json.dumps(data)
        restored_data = json.loads(json_str)
        restored = Session.from_dict(restored_data)

        assert restored.id == full_session.id
        assert restored.duration_seconds == full_session.duration_seconds

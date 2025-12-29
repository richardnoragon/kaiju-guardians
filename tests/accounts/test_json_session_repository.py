"""Unit tests for JSONSessionRepository.

This module provides comprehensive tests for the JSONSessionRepository class
including CRUD operations, session management, index management, statistics,
and error handling.

Test Classes:
    - TestUtcNowHelper: Tests for _utcnow helper function
    - TestJSONSessionRepositoryInit: Tests for repository initialization
    - TestJSONSessionRepositoryEnsureFileExists: Tests for file creation
    - TestJSONSessionRepositoryCreateSession: Tests for session creation
    - TestJSONSessionRepositoryEndSession: Tests for session ending
    - TestJSONSessionRepositoryGetActiveSession: Tests for active session lookup
    - TestJSONSessionRepositoryGetUserSessions: Tests for user session history
    - TestJSONSessionRepositoryListAll: Tests for list_all operations
    - TestJSONSessionRepositoryGetById: Tests for get_by_id operations
    - TestJSONSessionRepositoryCount: Tests for count operations
    - TestJSONSessionRepositoryIndexes: Tests for index management
    - TestJSONSessionRepositoryStatistics: Tests for statistics methods
    - TestJSONSessionRepositoryDateRange: Tests for date range queries
    - TestJSONSessionRepositoryMetadata: Tests for metadata operations
    - TestJSONSessionRepositoryDelete: Tests for delete operations
    - TestJSONSessionRepositoryBulkOperations: Tests for bulk operations
    - TestJSONSessionRepositoryEdgeCases: Tests for edge cases
    - TestJSONSessionRepositoryInterfaceCompliance: Tests for interface compliance
    - TestJSONSessionRepositoryExceptions: Tests for custom exceptions
    - TestJSONSessionRepositoryUseCases: Tests for common use cases
"""

import json
import tempfile
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from kaiju_guardians.accounts.models import Session
from kaiju_guardians.accounts.repositories import ISessionRepository
from kaiju_guardians.accounts.repositories.base_repository import (
    BaseJSONRepository,
)
from kaiju_guardians.accounts.repositories.json_session_repository import (
    JSONSessionRepository,
    MultipleActiveSessionsError,
    SessionAlreadyEndedError,
    SessionNotFoundError,
    _utcnow,
)

# =============================================================================
# Helper Functions
# =============================================================================


def create_test_session(
    session_id: str | None = None,
    user_id: str | None = None,
    is_active: bool = True,
    started_at: datetime | None = None,
    ended_at: datetime | None = None,
    duration_seconds: float = 0.0,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a test session dict with default values."""
    now = _utcnow()
    return {
        "id": session_id or str(uuid.uuid4()),
        "user_id": user_id or str(uuid.uuid4()),
        "started_at": (started_at or now).isoformat(),
        "ended_at": ended_at.isoformat() if ended_at else None,
        "duration_seconds": duration_seconds,
        "is_active": is_active,
        "metadata": metadata or {},
    }


# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def temp_file(temp_dir):
    """Create a temporary JSON file path."""
    return temp_dir / "sessions.json"


@pytest.fixture
def sample_user_id():
    """Generate a sample user ID."""
    return str(uuid.uuid4())


@pytest.fixture
def sample_user_ids():
    """Generate sample user IDs."""
    return [str(uuid.uuid4()) for _ in range(3)]


@pytest.fixture
def sample_sessions(sample_user_ids):
    """Sample sessions for testing."""
    user1, user2, user3 = sample_user_ids
    now = _utcnow()
    one_hour_ago = now - timedelta(hours=1)
    two_hours_ago = now - timedelta(hours=2)

    return [
        # User 1: one active, two ended
        create_test_session(
            user_id=user1,
            is_active=True,
            started_at=now - timedelta(minutes=30),
            metadata={"zone": "temple_of_titans"},
        ),
        create_test_session(
            user_id=user1,
            is_active=False,
            started_at=two_hours_ago,
            ended_at=one_hour_ago,
            duration_seconds=3600.0,
            metadata={"zone": "crystal_caverns"},
        ),
        create_test_session(
            user_id=user1,
            is_active=False,
            started_at=two_hours_ago - timedelta(hours=2),
            ended_at=two_hours_ago,
            duration_seconds=7200.0,
        ),
        # User 2: one active
        create_test_session(
            user_id=user2,
            is_active=True,
            started_at=now - timedelta(minutes=15),
        ),
        # User 3: two ended, no active
        create_test_session(
            user_id=user3,
            is_active=False,
            started_at=one_hour_ago - timedelta(hours=1),
            ended_at=one_hour_ago,
            duration_seconds=3600.0,
        ),
    ]


@pytest.fixture
def populated_file(temp_file, sample_sessions):
    """Create a JSON file with sample session data."""
    temp_file.parent.mkdir(parents=True, exist_ok=True)
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(sample_sessions, f, indent=2)
    return temp_file


@pytest.fixture
def repository(temp_file):
    """Create a JSONSessionRepository instance."""
    return JSONSessionRepository(
        file_path=temp_file,
        schema_name=None,
        backup_count=3,
    )


@pytest.fixture
def populated_repository(populated_file):
    """Create a repository with existing data."""
    return JSONSessionRepository(
        file_path=populated_file,
        schema_name=None,
        backup_count=3,
    )


# =============================================================================
# Test _utcnow Helper
# =============================================================================


class TestUtcNowHelper:
    """Tests for _utcnow helper function."""

    def test_returns_datetime(self):
        """_utcnow should return a datetime."""
        result = _utcnow()
        assert isinstance(result, datetime)

    def test_is_timezone_aware(self):
        """_utcnow should return timezone-aware datetime."""
        result = _utcnow()
        assert result.tzinfo is not None

    def test_is_utc(self):
        """_utcnow should return UTC timezone."""
        result = _utcnow()
        assert result.tzinfo == timezone.utc


# =============================================================================
# Test Repository Initialization
# =============================================================================


class TestJSONSessionRepositoryInit:
    """Tests for JSONSessionRepository initialization."""

    def test_creates_with_file_path(self, temp_file):
        """Repository should initialize with file path."""
        repo = JSONSessionRepository(file_path=temp_file)
        assert repo.file_path == temp_file

    def test_creates_with_schema_name(self, temp_file):
        """Repository should initialize with schema name."""
        repo = JSONSessionRepository(file_path=temp_file, schema_name="session")
        assert repo.schema_name == "session"

    def test_creates_with_default_schema_name(self, temp_file):
        """Repository should default schema_name to 'session'."""
        repo = JSONSessionRepository(file_path=temp_file)
        assert repo.schema_name == "session"

    def test_creates_with_none_schema(self, temp_file):
        """Repository should accept None for schema_name."""
        repo = JSONSessionRepository(file_path=temp_file, schema_name=None)
        assert repo.schema_name is None

    def test_creates_with_backup_count(self, temp_file):
        """Repository should initialize with backup count."""
        repo = JSONSessionRepository(file_path=temp_file, backup_count=10)
        assert repo.backup_count == 10

    def test_inherits_from_interface(self, temp_file):
        """Repository should inherit from ISessionRepository."""
        repo = JSONSessionRepository(file_path=temp_file)
        assert isinstance(repo, ISessionRepository)

    def test_inherits_from_base_repository(self, temp_file):
        """Repository should inherit from BaseJSONRepository."""
        repo = JSONSessionRepository(file_path=temp_file)
        assert isinstance(repo, BaseJSONRepository)

    def test_initializes_user_index(self, temp_file):
        """Repository should initialize empty user index."""
        repo = JSONSessionRepository(file_path=temp_file)
        assert repo._user_index == {}

    def test_initializes_active_index(self, temp_file):
        """Repository should initialize empty active index."""
        repo = JSONSessionRepository(file_path=temp_file)
        assert repo._active_index == {}


# =============================================================================
# Test Ensure File Exists
# =============================================================================


class TestJSONSessionRepositoryEnsureFileExists:
    """Tests for ensure_file_exists method."""

    @pytest.mark.asyncio
    async def test_creates_file_if_not_exists(self, repository, temp_file):
        """ensure_file_exists should create file if it doesn't exist."""
        assert not temp_file.exists()
        await repository.ensure_file_exists()
        assert temp_file.exists()

    @pytest.mark.asyncio
    async def test_creates_parent_directories(self, temp_dir):
        """ensure_file_exists should create parent directories."""
        nested_path = temp_dir / "deep" / "nested" / "sessions.json"
        repo = JSONSessionRepository(file_path=nested_path, schema_name=None)
        await repo.ensure_file_exists()
        assert nested_path.exists()

    @pytest.mark.asyncio
    async def test_creates_empty_array_file(self, repository, temp_file):
        """ensure_file_exists should create file with empty array."""
        await repository.ensure_file_exists()
        with open(temp_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data == []

    @pytest.mark.asyncio
    async def test_preserves_existing_data(self, populated_repository, populated_file):
        """ensure_file_exists should not overwrite existing data."""
        with open(populated_file, "r", encoding="utf-8") as f:
            original_data = json.load(f)
        await populated_repository.ensure_file_exists()
        with open(populated_file, "r", encoding="utf-8") as f:
            new_data = json.load(f)
        assert new_data == original_data

    @pytest.mark.asyncio
    async def test_builds_indexes(self, populated_repository, sample_user_ids):
        """ensure_file_exists should build indexes."""
        await populated_repository.ensure_file_exists()
        # User 1 has 3 sessions (1 active, 2 ended)
        assert sample_user_ids[0] in populated_repository._user_index
        # User 1 and User 2 have active sessions
        assert len(populated_repository._active_index) == 2


# =============================================================================
# Test Create Session
# =============================================================================


class TestJSONSessionRepositoryCreateSession:
    """Tests for create_session method."""

    @pytest.mark.asyncio
    async def test_creates_session_with_user_id(self, repository, sample_user_id):
        """create_session should create session with user_id."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        assert session.user_id == sample_user_id

    @pytest.mark.asyncio
    async def test_creates_session_with_generated_id(self, repository, sample_user_id):
        """create_session should generate session ID."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        assert len(session.id) == 36  # UUID format

    @pytest.mark.asyncio
    async def test_creates_active_session(self, repository, sample_user_id):
        """create_session should create active session."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        assert session.is_active is True

    @pytest.mark.asyncio
    async def test_creates_session_with_metadata(self, repository, sample_user_id):
        """create_session should accept metadata."""
        await repository.ensure_file_exists()
        metadata = {"zone": "temple_of_titans", "game_mode": "story"}
        session = await repository.create_session(
            user_id=sample_user_id, metadata=metadata
        )
        assert session.metadata == metadata

    @pytest.mark.asyncio
    async def test_creates_session_with_empty_metadata(
        self, repository, sample_user_id
    ):
        """create_session should use empty dict if metadata is None."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        assert session.metadata == {}

    @pytest.mark.asyncio
    async def test_creates_session_with_started_at(self, repository, sample_user_id):
        """create_session should set started_at timestamp."""
        await repository.ensure_file_exists()
        before = _utcnow()
        session = await repository.create_session(user_id=sample_user_id)
        after = _utcnow()
        assert before <= session.started_at <= after

    @pytest.mark.asyncio
    async def test_persists_session_to_file(
        self, repository, temp_file, sample_user_id
    ):
        """create_session should persist session to file."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        with open(temp_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert len(data) == 1
        assert data[0]["id"] == session.id

    @pytest.mark.asyncio
    async def test_ends_existing_active_session(self, repository, sample_user_id):
        """create_session should end existing active session for user."""
        await repository.ensure_file_exists()
        # Create first session
        session1 = await repository.create_session(user_id=sample_user_id)
        # Create second session - should end first
        session2 = await repository.create_session(user_id=sample_user_id)
        # Check first session is ended
        ended_session = await repository.get_by_id(session1.id)
        assert ended_session.is_active is False
        assert ended_session.ended_at is not None
        # Check second session is active
        assert session2.is_active is True

    @pytest.mark.asyncio
    async def test_updates_user_index(self, repository, sample_user_id):
        """create_session should update user index."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        assert sample_user_id in repository._user_index
        assert session.id in repository._user_index[sample_user_id]

    @pytest.mark.asyncio
    async def test_updates_active_index(self, repository, sample_user_id):
        """create_session should update active index."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        assert repository._active_index.get(sample_user_id) == session.id


# =============================================================================
# Test End Session
# =============================================================================


class TestJSONSessionRepositoryEndSession:
    """Tests for end_session method."""

    @pytest.mark.asyncio
    async def test_ends_active_session(self, repository, sample_user_id):
        """end_session should end active session."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        ended = await repository.end_session(session.id)
        assert ended.is_active is False

    @pytest.mark.asyncio
    async def test_sets_ended_at(self, repository, sample_user_id):
        """end_session should set ended_at timestamp."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        before = _utcnow()
        ended = await repository.end_session(session.id)
        after = _utcnow()
        assert before <= ended.ended_at <= after

    @pytest.mark.asyncio
    async def test_calculates_duration(self, repository, sample_user_id):
        """end_session should calculate duration."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        ended = await repository.end_session(session.id)
        assert ended.duration_seconds >= 0

    @pytest.mark.asyncio
    async def test_returns_none_for_nonexistent(self, repository):
        """end_session should return None for nonexistent session."""
        await repository.ensure_file_exists()
        result = await repository.end_session("nonexistent-id")
        assert result is None

    @pytest.mark.asyncio
    async def test_raises_on_already_ended(self, repository, sample_user_id):
        """end_session should raise SessionAlreadyEndedError for ended session."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        await repository.end_session(session.id)
        with pytest.raises(SessionAlreadyEndedError) as exc:
            await repository.end_session(session.id)
        assert exc.value.session_id == session.id

    @pytest.mark.asyncio
    async def test_updates_active_index(self, repository, sample_user_id):
        """end_session should remove from active index."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        await repository.end_session(session.id)
        assert sample_user_id not in repository._active_index

    @pytest.mark.asyncio
    async def test_persists_to_file(self, repository, temp_file, sample_user_id):
        """end_session should persist changes to file."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        await repository.end_session(session.id)
        with open(temp_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data[0]["is_active"] is False


# =============================================================================
# Test Get Active Session
# =============================================================================


class TestJSONSessionRepositoryGetActiveSession:
    """Tests for get_active_session method."""

    @pytest.mark.asyncio
    async def test_returns_active_session(self, populated_repository, sample_user_ids):
        """get_active_session should return active session."""
        await populated_repository.ensure_file_exists()
        user_id = sample_user_ids[0]  # User 1 has active session
        session = await populated_repository.get_active_session(user_id)
        assert session is not None
        assert session.is_active is True
        assert session.user_id == user_id

    @pytest.mark.asyncio
    async def test_returns_none_for_no_active(
        self, populated_repository, sample_user_ids
    ):
        """get_active_session should return None if no active session."""
        await populated_repository.ensure_file_exists()
        user_id = sample_user_ids[2]  # User 3 has no active session
        session = await populated_repository.get_active_session(user_id)
        assert session is None

    @pytest.mark.asyncio
    async def test_returns_none_for_unknown_user(self, repository):
        """get_active_session should return None for unknown user."""
        await repository.ensure_file_exists()
        session = await repository.get_active_session("unknown-user")
        assert session is None

    @pytest.mark.asyncio
    async def test_uses_index_for_lookup(self, repository, sample_user_id):
        """get_active_session should use active index for O(1) lookup."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        assert repository._active_index[sample_user_id] == session.id
        result = await repository.get_active_session(sample_user_id)
        assert result.id == session.id


# =============================================================================
# Test Get User Sessions
# =============================================================================


class TestJSONSessionRepositoryGetUserSessions:
    """Tests for get_user_sessions method."""

    @pytest.mark.asyncio
    async def test_returns_all_user_sessions(
        self, populated_repository, sample_user_ids
    ):
        """get_user_sessions should return all sessions for user."""
        await populated_repository.ensure_file_exists()
        user_id = sample_user_ids[0]  # User 1 has 3 sessions
        sessions = await populated_repository.get_user_sessions(user_id)
        assert len(sessions) == 3

    @pytest.mark.asyncio
    async def test_returns_empty_for_unknown_user(self, repository):
        """get_user_sessions should return empty list for unknown user."""
        await repository.ensure_file_exists()
        sessions = await repository.get_user_sessions("unknown-user")
        assert sessions == []

    @pytest.mark.asyncio
    async def test_sorted_by_started_at_descending(
        self, populated_repository, sample_user_ids
    ):
        """get_user_sessions should sort by started_at descending."""
        await populated_repository.ensure_file_exists()
        user_id = sample_user_ids[0]
        sessions = await populated_repository.get_user_sessions(user_id)
        for i in range(len(sessions) - 1):
            assert sessions[i].started_at >= sessions[i + 1].started_at

    @pytest.mark.asyncio
    async def test_respects_limit(self, populated_repository, sample_user_ids):
        """get_user_sessions should respect limit parameter."""
        await populated_repository.ensure_file_exists()
        user_id = sample_user_ids[0]  # User 1 has 3 sessions
        sessions = await populated_repository.get_user_sessions(user_id, limit=2)
        assert len(sessions) == 2

    @pytest.mark.asyncio
    async def test_excludes_active_when_specified(
        self, populated_repository, sample_user_ids
    ):
        """get_user_sessions should exclude active sessions when specified."""
        await populated_repository.ensure_file_exists()
        user_id = sample_user_ids[0]  # User 1 has 1 active, 2 ended
        sessions = await populated_repository.get_user_sessions(
            user_id, include_active=False
        )
        assert len(sessions) == 2
        for session in sessions:
            assert session.is_active is False


# =============================================================================
# Test List All
# =============================================================================


class TestJSONSessionRepositoryListAll:
    """Tests for list_all method."""

    @pytest.mark.asyncio
    async def test_returns_all_sessions(self, populated_repository, sample_sessions):
        """list_all should return all sessions."""
        await populated_repository.ensure_file_exists()
        sessions = await populated_repository.list_all()
        assert len(sessions) == len(sample_sessions)

    @pytest.mark.asyncio
    async def test_returns_session_objects(self, populated_repository):
        """list_all should return Session objects."""
        await populated_repository.ensure_file_exists()
        sessions = await populated_repository.list_all()
        for session in sessions:
            assert isinstance(session, Session)

    @pytest.mark.asyncio
    async def test_returns_empty_for_new_repo(self, repository):
        """list_all should return empty list for new repository."""
        await repository.ensure_file_exists()
        sessions = await repository.list_all()
        assert sessions == []


# =============================================================================
# Test Get By ID
# =============================================================================


class TestJSONSessionRepositoryGetById:
    """Tests for get_by_id method."""

    @pytest.mark.asyncio
    async def test_returns_session_by_id(self, repository, sample_user_id):
        """get_by_id should return session by ID."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        result = await repository.get_by_id(session.id)
        assert result is not None
        assert result.id == session.id

    @pytest.mark.asyncio
    async def test_returns_none_for_nonexistent(self, repository):
        """get_by_id should return None for nonexistent session."""
        await repository.ensure_file_exists()
        result = await repository.get_by_id("nonexistent-id")
        assert result is None

    @pytest.mark.asyncio
    async def test_returns_session_object(self, repository, sample_user_id):
        """get_by_id should return Session object."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        result = await repository.get_by_id(session.id)
        assert isinstance(result, Session)


# =============================================================================
# Test Count Operations
# =============================================================================


class TestJSONSessionRepositoryCount:
    """Tests for count operations."""

    @pytest.mark.asyncio
    async def test_count_returns_total(self, populated_repository, sample_sessions):
        """count should return total number of sessions."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.count()
        assert count == len(sample_sessions)

    @pytest.mark.asyncio
    async def test_count_returns_zero_for_empty(self, repository):
        """count should return 0 for empty repository."""
        await repository.ensure_file_exists()
        count = await repository.count()
        assert count == 0

    @pytest.mark.asyncio
    async def test_count_user_sessions(self, populated_repository, sample_user_ids):
        """count_user_sessions should return count for user."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.count_user_sessions(sample_user_ids[0])
        assert count == 3  # User 1 has 3 sessions

    @pytest.mark.asyncio
    async def test_count_active_sessions(self, populated_repository):
        """count_active_sessions should return count of active sessions."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.count_active_sessions()
        assert count == 2  # User 1 and User 2 have active sessions


# =============================================================================
# Test Index Management
# =============================================================================


class TestJSONSessionRepositoryIndexes:
    """Tests for index management."""

    @pytest.mark.asyncio
    async def test_builds_user_index(self, populated_repository, sample_user_ids):
        """Repository should build user index correctly."""
        await populated_repository.ensure_file_exists()
        # User 1 has 3 sessions
        assert len(populated_repository._user_index[sample_user_ids[0]]) == 3
        # User 2 has 1 session
        assert len(populated_repository._user_index[sample_user_ids[1]]) == 1
        # User 3 has 1 session
        assert len(populated_repository._user_index[sample_user_ids[2]]) == 1

    @pytest.mark.asyncio
    async def test_builds_active_index(self, populated_repository, sample_user_ids):
        """Repository should build active index correctly."""
        await populated_repository.ensure_file_exists()
        # User 1 has active session
        assert sample_user_ids[0] in populated_repository._active_index
        # User 2 has active session
        assert sample_user_ids[1] in populated_repository._active_index
        # User 3 has no active session
        assert sample_user_ids[2] not in populated_repository._active_index

    @pytest.mark.asyncio
    async def test_has_active_session(self, repository, sample_user_id):
        """has_active_session should check active index."""
        await repository.ensure_file_exists()
        assert await repository.has_active_session(sample_user_id) is False
        await repository.create_session(user_id=sample_user_id)
        assert await repository.has_active_session(sample_user_id) is True


# =============================================================================
# Test Statistics
# =============================================================================


class TestJSONSessionRepositoryStatistics:
    """Tests for statistics methods."""

    @pytest.mark.asyncio
    async def test_get_total_play_time(self, populated_repository, sample_user_ids):
        """get_total_play_time should sum ended session durations."""
        await populated_repository.ensure_file_exists()
        user_id = sample_user_ids[0]  # User 1: 3600 + 7200 = 10800 seconds
        total = await populated_repository.get_total_play_time(user_id)
        assert total == 10800.0

    @pytest.mark.asyncio
    async def test_get_total_play_time_excludes_active(
        self, repository, sample_user_id
    ):
        """get_total_play_time should exclude active sessions."""
        await repository.ensure_file_exists()
        await repository.create_session(user_id=sample_user_id)
        total = await repository.get_total_play_time(sample_user_id)
        assert total == 0.0

    @pytest.mark.asyncio
    async def test_get_average_session_duration(
        self, populated_repository, sample_user_ids
    ):
        """get_average_session_duration should calculate average."""
        await populated_repository.ensure_file_exists()
        user_id = sample_user_ids[0]  # 2 ended sessions: (3600 + 7200) / 2 = 5400
        avg = await populated_repository.get_average_session_duration(user_id)
        assert avg == 5400.0

    @pytest.mark.asyncio
    async def test_get_average_returns_zero_for_no_ended(
        self, repository, sample_user_id
    ):
        """get_average_session_duration should return 0 for no ended sessions."""
        await repository.ensure_file_exists()
        avg = await repository.get_average_session_duration(sample_user_id)
        assert avg == 0.0

    @pytest.mark.asyncio
    async def test_get_user_statistics(self, populated_repository, sample_user_ids):
        """get_user_statistics should return comprehensive stats."""
        await populated_repository.ensure_file_exists()
        user_id = sample_user_ids[0]
        stats = await populated_repository.get_user_statistics(user_id)
        assert stats["total_sessions"] == 3
        assert stats["active_sessions"] == 1
        assert stats["ended_sessions"] == 2
        assert stats["total_play_time"] == 10800.0
        assert stats["average_duration"] == 5400.0
        assert stats["longest_session"] == 7200.0
        assert stats["shortest_session"] == 3600.0

    @pytest.mark.asyncio
    async def test_get_global_statistics(self, populated_repository):
        """get_global_statistics should return global stats."""
        await populated_repository.ensure_file_exists()
        stats = await populated_repository.get_global_statistics()
        assert stats["total_sessions"] == 5
        assert stats["active_sessions"] == 2
        assert stats["ended_sessions"] == 3
        assert stats["unique_users"] == 3


# =============================================================================
# Test Date Range Queries
# =============================================================================


class TestJSONSessionRepositoryDateRange:
    """Tests for date range queries."""

    @pytest.mark.asyncio
    async def test_get_sessions_in_date_range(self, repository, sample_user_id):
        """get_sessions_in_date_range should filter by date."""
        await repository.ensure_file_exists()
        now = _utcnow()

        # Create sessions at different times (need to manipulate data)
        session = await repository.create_session(user_id=sample_user_id)

        # Query for sessions in last hour
        start = now - timedelta(hours=1)
        end = now + timedelta(hours=1)
        sessions = await repository.get_sessions_in_date_range(start, end)
        assert len(sessions) >= 1

    @pytest.mark.asyncio
    async def test_get_sessions_in_date_range_filters_by_user(
        self, repository, sample_user_id
    ):
        """get_sessions_in_date_range should filter by user when specified."""
        await repository.ensure_file_exists()
        now = _utcnow()
        other_user = str(uuid.uuid4())

        await repository.create_session(user_id=sample_user_id)
        await repository.create_session(user_id=other_user)

        start = now - timedelta(hours=1)
        end = now + timedelta(hours=1)
        sessions = await repository.get_sessions_in_date_range(
            start, end, user_id=sample_user_id
        )
        assert all(s.user_id == sample_user_id for s in sessions)


# =============================================================================
# Test Metadata Operations
# =============================================================================


class TestJSONSessionRepositoryMetadata:
    """Tests for metadata operations."""

    @pytest.mark.asyncio
    async def test_get_sessions_by_metadata(
        self, populated_repository, sample_user_ids
    ):
        """get_sessions_by_metadata should filter by metadata."""
        await populated_repository.ensure_file_exists()
        sessions = await populated_repository.get_sessions_by_metadata(
            "zone", "temple_of_titans"
        )
        assert len(sessions) >= 1
        for session in sessions:
            assert session.metadata.get("zone") == "temple_of_titans"

    @pytest.mark.asyncio
    async def test_update_metadata_merge(self, repository, sample_user_id):
        """update_metadata should merge metadata by default."""
        await repository.ensure_file_exists()
        session = await repository.create_session(
            user_id=sample_user_id, metadata={"zone": "temple"}
        )
        updated = await repository.update_metadata(session.id, {"score": 100})
        assert updated.metadata == {"zone": "temple", "score": 100}

    @pytest.mark.asyncio
    async def test_update_metadata_replace(self, repository, sample_user_id):
        """update_metadata should replace metadata when merge=False."""
        await repository.ensure_file_exists()
        session = await repository.create_session(
            user_id=sample_user_id, metadata={"zone": "temple"}
        )
        updated = await repository.update_metadata(
            session.id, {"score": 100}, merge=False
        )
        assert updated.metadata == {"score": 100}

    @pytest.mark.asyncio
    async def test_update_metadata_returns_none_for_nonexistent(self, repository):
        """update_metadata should return None for nonexistent session."""
        await repository.ensure_file_exists()
        result = await repository.update_metadata("nonexistent", {"key": "value"})
        assert result is None


# =============================================================================
# Test Delete Operations
# =============================================================================


class TestJSONSessionRepositoryDelete:
    """Tests for delete operations."""

    @pytest.mark.asyncio
    async def test_delete_session(self, repository, sample_user_id):
        """delete should remove session."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        deleted = await repository.delete(session.id)
        assert deleted is True
        assert await repository.get_by_id(session.id) is None

    @pytest.mark.asyncio
    async def test_delete_returns_false_for_nonexistent(self, repository):
        """delete should return False for nonexistent session."""
        await repository.ensure_file_exists()
        deleted = await repository.delete("nonexistent-id")
        assert deleted is False

    @pytest.mark.asyncio
    async def test_delete_updates_indexes(self, repository, sample_user_id):
        """delete should update indexes."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        await repository.delete(session.id)
        assert (
            sample_user_id not in repository._user_index
            or session.id not in repository._user_index.get(sample_user_id, [])
        )
        assert sample_user_id not in repository._active_index

    @pytest.mark.asyncio
    async def test_delete_user_sessions(self, populated_repository, sample_user_ids):
        """delete_user_sessions should remove all sessions for user."""
        await populated_repository.ensure_file_exists()
        user_id = sample_user_ids[0]  # User 1 has 3 sessions
        deleted = await populated_repository.delete_user_sessions(user_id)
        assert deleted == 3
        sessions = await populated_repository.get_user_sessions(user_id)
        assert len(sessions) == 0


# =============================================================================
# Test Bulk Operations
# =============================================================================


class TestJSONSessionRepositoryBulkOperations:
    """Tests for bulk operations."""

    @pytest.mark.asyncio
    async def test_get_all_active_sessions(self, populated_repository):
        """get_all_active_sessions should return all active sessions."""
        await populated_repository.ensure_file_exists()
        active = await populated_repository.get_all_active_sessions()
        assert len(active) == 2
        for session in active:
            assert session.is_active is True

    @pytest.mark.asyncio
    async def test_end_all_active_sessions(self, populated_repository):
        """end_all_active_sessions should end all active sessions."""
        await populated_repository.ensure_file_exists()
        ended_count = await populated_repository.end_all_active_sessions()
        assert ended_count == 2
        active = await populated_repository.get_all_active_sessions()
        assert len(active) == 0

    @pytest.mark.asyncio
    async def test_get_recent_sessions(self, populated_repository):
        """get_recent_sessions should return most recent sessions."""
        await populated_repository.ensure_file_exists()
        recent = await populated_repository.get_recent_sessions(limit=3)
        assert len(recent) == 3
        # Should be sorted by started_at descending
        for i in range(len(recent) - 1):
            assert recent[i].started_at >= recent[i + 1].started_at

    @pytest.mark.asyncio
    async def test_clear_all_sessions(self, populated_repository):
        """clear_all_sessions should remove all sessions."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.clear_all_sessions()
        assert count == 5
        assert await populated_repository.count() == 0
        assert populated_repository._user_index == {}
        assert populated_repository._active_index == {}


# =============================================================================
# Test Edge Cases
# =============================================================================


class TestJSONSessionRepositoryEdgeCases:
    """Tests for edge cases."""

    @pytest.mark.asyncio
    async def test_multiple_creates_for_same_user(self, repository, sample_user_id):
        """Creating multiple sessions should end previous active."""
        await repository.ensure_file_exists()
        session1 = await repository.create_session(user_id=sample_user_id)
        session2 = await repository.create_session(user_id=sample_user_id)
        session3 = await repository.create_session(user_id=sample_user_id)

        # Only session3 should be active
        s1 = await repository.get_by_id(session1.id)
        s2 = await repository.get_by_id(session2.id)
        s3 = await repository.get_by_id(session3.id)

        assert s1.is_active is False
        assert s2.is_active is False
        assert s3.is_active is True

    @pytest.mark.asyncio
    async def test_empty_metadata(self, repository, sample_user_id):
        """Session should handle empty metadata."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id, metadata={})
        assert session.metadata == {}

    @pytest.mark.asyncio
    async def test_unicode_in_metadata(self, repository, sample_user_id):
        """Session should handle unicode in metadata."""
        await repository.ensure_file_exists()
        metadata = {"zone": "寺院", "description": "Temple 🏛️"}
        session = await repository.create_session(
            user_id=sample_user_id, metadata=metadata
        )
        assert session.metadata == metadata

    @pytest.mark.asyncio
    async def test_exists_method(self, repository, sample_user_id):
        """exists should check if session exists."""
        await repository.ensure_file_exists()
        session = await repository.create_session(user_id=sample_user_id)
        assert await repository.exists(session.id) is True
        assert await repository.exists("nonexistent") is False


# =============================================================================
# Test Interface Compliance
# =============================================================================


class TestJSONSessionRepositoryInterfaceCompliance:
    """Tests for interface compliance."""

    def test_implements_get_by_id(self, temp_file):
        """Repository should implement get_by_id."""
        repo = JSONSessionRepository(file_path=temp_file)
        assert hasattr(repo, "get_by_id")
        assert callable(repo.get_by_id)

    def test_implements_create_session(self, temp_file):
        """Repository should implement create_session."""
        repo = JSONSessionRepository(file_path=temp_file)
        assert hasattr(repo, "create_session")
        assert callable(repo.create_session)

    def test_implements_end_session(self, temp_file):
        """Repository should implement end_session."""
        repo = JSONSessionRepository(file_path=temp_file)
        assert hasattr(repo, "end_session")
        assert callable(repo.end_session)

    def test_implements_get_active_session(self, temp_file):
        """Repository should implement get_active_session."""
        repo = JSONSessionRepository(file_path=temp_file)
        assert hasattr(repo, "get_active_session")
        assert callable(repo.get_active_session)

    def test_implements_get_user_sessions(self, temp_file):
        """Repository should implement get_user_sessions."""
        repo = JSONSessionRepository(file_path=temp_file)
        assert hasattr(repo, "get_user_sessions")
        assert callable(repo.get_user_sessions)

    def test_implements_list_all(self, temp_file):
        """Repository should implement list_all."""
        repo = JSONSessionRepository(file_path=temp_file)
        assert hasattr(repo, "list_all")
        assert callable(repo.list_all)

    def test_all_interface_methods_present(self, temp_file):
        """Repository should implement all ISessionRepository methods."""
        repo = JSONSessionRepository(file_path=temp_file)
        interface_methods = [
            "get_by_id",
            "create_session",
            "end_session",
            "get_active_session",
            "get_user_sessions",
            "list_all",
        ]
        for method in interface_methods:
            assert hasattr(repo, method), f"Missing method: {method}"


# =============================================================================
# Test Custom Exceptions
# =============================================================================


class TestJSONSessionRepositoryExceptions:
    """Tests for custom exceptions."""

    def test_session_not_found_error_attributes(self):
        """SessionNotFoundError should have session_id attribute."""
        error = SessionNotFoundError("session-123")
        assert error.session_id == "session-123"
        assert "session-123" in str(error)

    def test_session_already_ended_error_attributes(self):
        """SessionAlreadyEndedError should have session_id attribute."""
        error = SessionAlreadyEndedError("session-123")
        assert error.session_id == "session-123"
        assert "session-123" in str(error)

    def test_multiple_active_sessions_error_attributes(self):
        """MultipleActiveSessionsError should have user_id and count."""
        error = MultipleActiveSessionsError("user-123", 3)
        assert error.user_id == "user-123"
        assert error.session_count == 3
        assert "user-123" in str(error)
        assert "3" in str(error)


# =============================================================================
# Test Use Cases
# =============================================================================


class TestJSONSessionRepositoryUseCases:
    """Tests for common use cases."""

    @pytest.mark.asyncio
    async def test_full_session_lifecycle(self, repository, sample_user_id):
        """Test complete session create/play/end lifecycle."""
        await repository.ensure_file_exists()

        # User starts playing
        session = await repository.create_session(
            user_id=sample_user_id,
            metadata={"zone": "temple_of_titans", "game_mode": "story"},
        )
        assert session.is_active is True

        # User is playing (active session exists)
        active = await repository.get_active_session(sample_user_id)
        assert active is not None
        assert active.id == session.id

        # User stops playing
        ended = await repository.end_session(session.id)
        assert ended.is_active is False
        assert ended.duration_seconds >= 0

        # No more active session
        active = await repository.get_active_session(sample_user_id)
        assert active is None

        # Session in history
        history = await repository.get_user_sessions(sample_user_id)
        assert len(history) == 1
        assert history[0].id == session.id

    @pytest.mark.asyncio
    async def test_multi_user_scenario(self, repository):
        """Test multiple users with concurrent sessions."""
        await repository.ensure_file_exists()

        user1 = str(uuid.uuid4())
        user2 = str(uuid.uuid4())

        # Both users start sessions
        s1 = await repository.create_session(user_id=user1)
        s2 = await repository.create_session(user_id=user2)

        # Both have active sessions
        assert await repository.has_active_session(user1)
        assert await repository.has_active_session(user2)
        assert await repository.count_active_sessions() == 2

        # User 1 ends, User 2 continues
        await repository.end_session(s1.id)
        assert not await repository.has_active_session(user1)
        assert await repository.has_active_session(user2)

        # Check stats
        stats = await repository.get_global_statistics()
        assert stats["active_sessions"] == 1
        assert stats["ended_sessions"] == 1

    @pytest.mark.asyncio
    async def test_session_statistics_workflow(self, repository, sample_user_id):
        """Test session statistics collection."""
        await repository.ensure_file_exists()

        # Create and end multiple sessions
        for i in range(3):
            session = await repository.create_session(user_id=sample_user_id)
            await repository.end_session(session.id)

        # Start new active session
        await repository.create_session(user_id=sample_user_id)

        # Get statistics
        stats = await repository.get_user_statistics(sample_user_id)
        assert stats["total_sessions"] == 4
        assert stats["active_sessions"] == 1
        assert stats["ended_sessions"] == 3

    @pytest.mark.asyncio
    async def test_multi_instance_consistency(self, temp_file, sample_user_id):
        """Test data consistency across repository instances."""
        # Create session with first instance
        repo1 = JSONSessionRepository(file_path=temp_file, schema_name=None)
        await repo1.ensure_file_exists()
        session = await repo1.create_session(user_id=sample_user_id)

        # Second instance should see the session
        repo2 = JSONSessionRepository(file_path=temp_file, schema_name=None)
        await repo2.ensure_file_exists()
        loaded = await repo2.get_by_id(session.id)
        assert loaded is not None
        assert loaded.id == session.id

        # End session with second instance
        await repo2.end_session(session.id)

        # First instance should see ended session after reload
        await repo1.reload()
        ended = await repo1.get_by_id(session.id)
        assert ended.is_active is False

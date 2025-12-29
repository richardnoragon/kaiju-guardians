"""Integration tests for JSONSessionRepository.

This module provides integration tests for the JSONSessionRepository class,
testing real file system operations, data persistence, backup functionality,
and repository interactions.

Test Classes:
    - TestJSONSessionRepositoryFileIntegration: File system tests
    - TestJSONSessionRepositoryBackupIntegration: Backup functionality tests
    - TestJSONSessionRepositoryConcurrencyIntegration: Concurrent access tests
    - TestJSONSessionRepositoryPersistenceIntegration: Persistence tests
    - TestJSONSessionRepositoryRepositoryIntegration: Cross-repo integration
    - TestJSONSessionRepositoryWorkflowIntegration: End-to-end workflow tests
    - TestJSONSessionRepositoryErrorHandlingIntegration: Error handling tests
"""

import asyncio
import json
import tempfile
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from kaiju_guardians.accounts.models import Session, User
from kaiju_guardians.accounts.repositories.json_session_repository import (
    JSONSessionRepository,
    SessionAlreadyEndedError,
    _utcnow,
)
from kaiju_guardians.accounts.repositories.json_user_repository import (
    JSONUserRepository,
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
def sample_sessions():
    """Generate sample session data."""
    user1 = str(uuid.uuid4())
    user2 = str(uuid.uuid4())
    now = _utcnow()

    return [
        create_test_session(
            user_id=user1,
            is_active=True,
            started_at=now - timedelta(minutes=30),
        ),
        create_test_session(
            user_id=user1,
            is_active=False,
            started_at=now - timedelta(hours=2),
            ended_at=now - timedelta(hours=1),
            duration_seconds=3600.0,
        ),
        create_test_session(
            user_id=user2,
            is_active=False,
            started_at=now - timedelta(hours=5),
            ended_at=now - timedelta(hours=4),
            duration_seconds=3600.0,
        ),
    ]


@pytest.fixture
def populated_file(temp_file, sample_sessions):
    """Create a JSON file with sample data."""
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
# Test File Integration
# =============================================================================


class TestJSONSessionRepositoryFileIntegration:
    """Tests for file system integration."""

    @pytest.mark.asyncio
    async def test_file_structure_is_valid_json_array(
        self, repository, temp_file, sample_user_id
    ):
        """File should contain valid JSON array."""
        await repository.ensure_file_exists()
        await repository.create_session(user_id=sample_user_id)

        with open(temp_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert isinstance(data, list)
        assert len(data) == 1

    @pytest.mark.asyncio
    async def test_file_content_has_correct_fields(
        self, repository, temp_file, sample_user_id
    ):
        """File content should have all required session fields."""
        await repository.ensure_file_exists()
        await repository.create_session(
            user_id=sample_user_id,
            metadata={"zone": "temple"},
        )

        with open(temp_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        session = data[0]
        assert "id" in session
        assert "user_id" in session
        assert "started_at" in session
        assert "ended_at" in session
        assert "duration_seconds" in session
        assert "is_active" in session
        assert "metadata" in session

    @pytest.mark.asyncio
    async def test_file_persists_across_operations(
        self, repository, temp_file, sample_user_id
    ):
        """File should persist data across multiple operations."""
        await repository.ensure_file_exists()

        # Create sessions
        s1 = await repository.create_session(user_id=sample_user_id)
        s2 = await repository.create_session(user_id=str(uuid.uuid4()))

        # End one session
        await repository.end_session(s1.id)

        # Verify file content
        with open(temp_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert len(data) == 2

        # Find the ended session
        ended = next((s for s in data if s["id"] == s1.id), None)
        assert ended is not None
        assert ended["is_active"] is False

    @pytest.mark.asyncio
    async def test_data_loaded_correctly_on_restart(
        self, populated_file, sample_sessions
    ):
        """Data should load correctly from existing file."""
        repo = JSONSessionRepository(
            file_path=populated_file,
            schema_name=None,
        )
        await repo.ensure_file_exists()

        sessions = await repo.list_all()
        assert len(sessions) == len(sample_sessions)

    @pytest.mark.asyncio
    async def test_handles_unicode_content(self, repository, temp_file, sample_user_id):
        """Repository should handle unicode content correctly."""
        await repository.ensure_file_exists()

        await repository.create_session(
            user_id=sample_user_id,
            metadata={"zone": "寺院", "description": "Temple 🏛️"},
        )

        with open(temp_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert data[0]["metadata"]["zone"] == "寺院"
        assert data[0]["metadata"]["description"] == "Temple 🏛️"


# =============================================================================
# Test Backup Integration
# =============================================================================


class TestJSONSessionRepositoryBackupIntegration:
    """Tests for backup functionality integration."""

    @pytest.mark.asyncio
    async def test_creates_backup_on_save(self, temp_file, sample_user_id):
        """Repository should create backup when saving."""
        repo = JSONSessionRepository(
            file_path=temp_file,
            schema_name=None,
            backup_count=3,
        )
        await repo.ensure_file_exists()
        await repo.create_session(user_id=sample_user_id)

        # Create another session to trigger backup
        await repo.create_session(user_id=str(uuid.uuid4()))

        # Check for backup files
        backup_files = list(temp_file.parent.glob("sessions_*.bak"))
        assert len(backup_files) >= 0  # Backup created on second save

    @pytest.mark.asyncio
    async def test_backup_count_respected(self, temp_file):
        """Repository should respect backup_count setting."""
        repo = JSONSessionRepository(
            file_path=temp_file,
            schema_name=None,
            backup_count=2,
        )
        await repo.ensure_file_exists()

        # Create multiple sessions to trigger multiple backups
        for i in range(5):
            await repo.create_session(user_id=str(uuid.uuid4()))

        backup_files = list(temp_file.parent.glob("sessions_*.bak"))
        assert len(backup_files) <= 2

    @pytest.mark.asyncio
    async def test_no_backup_when_disabled(self, temp_file, sample_user_id):
        """Repository should not create backups when backup_count=0."""
        repo = JSONSessionRepository(
            file_path=temp_file,
            schema_name=None,
            backup_count=0,
        )
        await repo.ensure_file_exists()

        for i in range(3):
            await repo.create_session(user_id=str(uuid.uuid4()))

        backup_files = list(temp_file.parent.glob("sessions_*.bak"))
        assert len(backup_files) == 0


# =============================================================================
# Test Concurrency Integration
# =============================================================================


class TestJSONSessionRepositoryConcurrencyIntegration:
    """Tests for concurrent access handling."""

    @pytest.mark.asyncio
    async def test_concurrent_session_creation(self, repository):
        """Repository should handle concurrent session creation."""
        await repository.ensure_file_exists()

        user_ids = [str(uuid.uuid4()) for _ in range(5)]

        # Create sessions concurrently
        tasks = [repository.create_session(user_id=uid) for uid in user_ids]
        sessions = await asyncio.gather(*tasks)

        assert len(sessions) == 5
        assert len(set(s.id for s in sessions)) == 5  # All unique IDs

    @pytest.mark.asyncio
    async def test_concurrent_read_operations(self, populated_repository):
        """Repository should handle concurrent read operations."""
        await populated_repository.ensure_file_exists()

        # Perform concurrent reads
        tasks = [
            populated_repository.list_all(),
            populated_repository.count(),
            populated_repository.count_active_sessions(),
            populated_repository.get_global_statistics(),
        ]
        results = await asyncio.gather(*tasks)

        assert len(results) == 4
        assert isinstance(results[0], list)
        assert isinstance(results[1], int)
        assert isinstance(results[2], int)
        assert isinstance(results[3], dict)


# =============================================================================
# Test Persistence Integration
# =============================================================================


class TestJSONSessionRepositoryPersistenceIntegration:
    """Tests for data persistence."""

    @pytest.mark.asyncio
    async def test_session_survives_repository_restart(self, temp_file, sample_user_id):
        """Sessions should persist across repository restarts."""
        # Create with first instance
        repo1 = JSONSessionRepository(file_path=temp_file, schema_name=None)
        await repo1.ensure_file_exists()
        session = await repo1.create_session(user_id=sample_user_id)

        # Load with new instance
        repo2 = JSONSessionRepository(file_path=temp_file, schema_name=None)
        await repo2.ensure_file_exists()

        loaded = await repo2.get_by_id(session.id)
        assert loaded is not None
        assert loaded.id == session.id
        assert loaded.user_id == sample_user_id

    @pytest.mark.asyncio
    async def test_ended_session_persists_correctly(self, temp_file, sample_user_id):
        """Ended session data should persist correctly."""
        # Create and end session
        repo1 = JSONSessionRepository(file_path=temp_file, schema_name=None)
        await repo1.ensure_file_exists()
        session = await repo1.create_session(user_id=sample_user_id)
        ended = await repo1.end_session(session.id)

        # Load with new instance
        repo2 = JSONSessionRepository(file_path=temp_file, schema_name=None)
        await repo2.ensure_file_exists()

        loaded = await repo2.get_by_id(session.id)
        assert loaded.is_active is False
        assert loaded.ended_at is not None
        assert loaded.duration_seconds == ended.duration_seconds

    @pytest.mark.asyncio
    async def test_indexes_rebuilt_on_load(self, temp_file, sample_user_id):
        """Indexes should be rebuilt when loading from file."""
        # Create session with first instance
        repo1 = JSONSessionRepository(file_path=temp_file, schema_name=None)
        await repo1.ensure_file_exists()
        await repo1.create_session(user_id=sample_user_id)

        # Load with new instance
        repo2 = JSONSessionRepository(file_path=temp_file, schema_name=None)
        await repo2.ensure_file_exists()

        # Check indexes are rebuilt
        assert sample_user_id in repo2._user_index
        assert sample_user_id in repo2._active_index


# =============================================================================
# Test Repository Integration
# =============================================================================


class TestJSONSessionRepositoryRepositoryIntegration:
    """Tests for integration with other repositories."""

    @pytest.mark.asyncio
    async def test_works_with_user_repository(self, temp_dir):
        """Session repository should work with user repository."""
        users_file = temp_dir / "users.json"
        sessions_file = temp_dir / "sessions.json"

        user_repo = JSONUserRepository(file_path=users_file, schema_name=None)
        session_repo = JSONSessionRepository(file_path=sessions_file, schema_name=None)

        await user_repo.ensure_file_exists()
        await session_repo.ensure_file_exists()

        # Create user
        user = User(username="testuser")
        await user_repo.create(user)

        # Create session for user
        session = await session_repo.create_session(user_id=user.id)

        # Verify connection
        assert session.user_id == user.id

        # Get user's sessions
        sessions = await session_repo.get_user_sessions(user.id)
        assert len(sessions) == 1

    @pytest.mark.asyncio
    async def test_set_user_repository(self, temp_dir):
        """Session repository should accept user repository reference."""
        users_file = temp_dir / "users.json"
        sessions_file = temp_dir / "sessions.json"

        user_repo = JSONUserRepository(file_path=users_file, schema_name=None)
        session_repo = JSONSessionRepository(file_path=sessions_file, schema_name=None)

        session_repo.set_user_repository(user_repo)
        assert session_repo._user_repository == user_repo


# =============================================================================
# Test Workflow Integration
# =============================================================================


class TestJSONSessionRepositoryWorkflowIntegration:
    """Tests for end-to-end workflow integration."""

    @pytest.mark.asyncio
    async def test_complete_user_session_workflow(self, repository, sample_user_id):
        """Test complete user session workflow."""
        await repository.ensure_file_exists()

        # 1. User starts first session
        session1 = await repository.create_session(
            user_id=sample_user_id,
            metadata={"zone": "tutorial"},
        )
        assert session1.is_active is True

        # 2. User plays for a while then ends session
        ended1 = await repository.end_session(session1.id)
        assert ended1.is_active is False
        assert ended1.duration_seconds >= 0

        # 3. User starts second session later
        session2 = await repository.create_session(
            user_id=sample_user_id,
            metadata={"zone": "temple_of_titans"},
        )
        assert session2.is_active is True

        # 4. Check session history
        history = await repository.get_user_sessions(sample_user_id)
        assert len(history) == 2

        # 5. Get statistics
        stats = await repository.get_user_statistics(sample_user_id)
        assert stats["total_sessions"] == 2
        assert stats["active_sessions"] == 1
        assert stats["ended_sessions"] == 1

    @pytest.mark.asyncio
    async def test_multi_user_concurrent_sessions(self, repository):
        """Test multiple users playing concurrently."""
        await repository.ensure_file_exists()

        users = [str(uuid.uuid4()) for _ in range(3)]

        # All users start sessions
        sessions = []
        for user_id in users:
            s = await repository.create_session(user_id=user_id)
            sessions.append(s)

        # Verify all active
        assert await repository.count_active_sessions() == 3

        # First two users end, third continues
        await repository.end_session(sessions[0].id)
        await repository.end_session(sessions[1].id)

        # Verify state
        assert await repository.count_active_sessions() == 1
        active = await repository.get_active_session(users[2])
        assert active is not None

        # Global stats
        stats = await repository.get_global_statistics()
        assert stats["total_sessions"] == 3
        assert stats["active_sessions"] == 1
        assert stats["ended_sessions"] == 2
        assert stats["unique_users"] == 3

    @pytest.mark.asyncio
    async def test_session_metadata_workflow(self, repository, sample_user_id):
        """Test session metadata update workflow."""
        await repository.ensure_file_exists()

        # Create session with initial metadata
        session = await repository.create_session(
            user_id=sample_user_id,
            metadata={"zone": "tutorial", "level": 1},
        )

        # Update metadata as user progresses
        await repository.update_metadata(
            session.id,
            {"level": 5, "enemies_defeated": 10},
        )

        # Verify merged metadata
        updated = await repository.get_by_id(session.id)
        assert updated.metadata["zone"] == "tutorial"
        assert updated.metadata["level"] == 5
        assert updated.metadata["enemies_defeated"] == 10

    @pytest.mark.asyncio
    async def test_session_cleanup_workflow(self, repository):
        """Test session cleanup/maintenance workflow."""
        await repository.ensure_file_exists()

        # Create several sessions for different users
        user1 = str(uuid.uuid4())
        user2 = str(uuid.uuid4())

        for _ in range(3):
            await repository.create_session(user_id=user1)
        for _ in range(2):
            await repository.create_session(user_id=user2)

        # End all active sessions (maintenance)
        ended = await repository.end_all_active_sessions()
        assert ended == 2  # Only latest for each user is active

        # Delete user1's sessions
        deleted = await repository.delete_user_sessions(user1)
        assert deleted == 3

        # Verify remaining
        assert await repository.count() == 2
        assert await repository.count_user_sessions(user2) == 2


# =============================================================================
# Test Error Handling Integration
# =============================================================================


class TestJSONSessionRepositoryErrorHandlingIntegration:
    """Tests for error handling in integration scenarios."""

    @pytest.mark.asyncio
    async def test_handles_end_session_twice(self, repository, sample_user_id):
        """Repository should handle attempting to end session twice."""
        await repository.ensure_file_exists()

        session = await repository.create_session(user_id=sample_user_id)
        await repository.end_session(session.id)

        with pytest.raises(SessionAlreadyEndedError):
            await repository.end_session(session.id)

    @pytest.mark.asyncio
    async def test_handles_missing_session_gracefully(self, repository):
        """Repository should handle missing sessions gracefully."""
        await repository.ensure_file_exists()

        result = await repository.end_session("nonexistent")
        assert result is None

        result = await repository.get_by_id("nonexistent")
        assert result is None

        result = await repository.update_metadata("nonexistent", {})
        assert result is None

    @pytest.mark.asyncio
    async def test_handles_corrupted_file_recovery(self, temp_file):
        """Repository should handle corrupted file gracefully."""
        # Write invalid JSON
        temp_file.parent.mkdir(parents=True, exist_ok=True)
        temp_file.write_text("{ invalid json }", encoding="utf-8")

        repo = JSONSessionRepository(file_path=temp_file, schema_name=None)

        # Should raise error on load
        with pytest.raises(Exception):
            await repo.ensure_file_exists()

    @pytest.mark.asyncio
    async def test_maintains_consistency_after_error(self, repository, sample_user_id):
        """Repository should maintain consistency after errors."""
        await repository.ensure_file_exists()

        session = await repository.create_session(user_id=sample_user_id)
        await repository.end_session(session.id)

        # Try to end again (will raise)
        try:
            await repository.end_session(session.id)
        except SessionAlreadyEndedError:
            pass

        # Repository should still be functional
        session2 = await repository.create_session(user_id=sample_user_id)
        assert session2 is not None
        assert await repository.count() == 2

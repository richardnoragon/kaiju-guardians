"""Unit tests for SchemaValidator module."""

import json
import tempfile
from pathlib import Path
from typing import Generator

import pytest

from kaiju_guardians.accounts.exceptions import SchemaValidationError
from kaiju_guardians.accounts.schemas.validators import SchemaValidator


class TestSchemaValidator:
    """Test cases for SchemaValidator class."""

    def test_init_with_valid_directory(self, tmp_path: Path) -> None:
        """Test initialization with valid schema directory."""
        # Create schema directory
        schema_dir = tmp_path / "schemas"
        schema_dir.mkdir()

        # Create minimal valid schema files for all schemas
        for schema_name in [
            "user",
            "role",
            "achievement",
            "session",
            "feature_flag",
            "audit_entry",
        ]:
            schema_file = schema_dir / f"{schema_name}.schema.json"
            schema_file.write_text(
                json.dumps(
                    {
                        "$schema": "http://json-schema.org/draft-07/schema#",
                        "type": "object",
                        "properties": {"id": {"type": "string"}},
                    }
                )
            )

        # Initialize validator
        validator = SchemaValidator(schema_dir)

        # Verify schemas were loaded
        assert "user" in validator.schemas
        assert len(validator.schemas) == 6

    def test_init_with_nonexistent_directory(self, tmp_path: Path) -> None:
        """Test initialization with non-existent directory raises error."""
        non_existent = tmp_path / "nonexistent"

        with pytest.raises(FileNotFoundError):
            SchemaValidator(non_existent)

    def test_init_with_missing_schema_file(self, tmp_path: Path) -> None:
        """Test initialization with missing schema file raises error."""
        schema_dir = tmp_path / "schemas"
        schema_dir.mkdir()

        # Don't create any schema files

        with pytest.raises(SchemaValidationError) as exc_info:
            SchemaValidator(schema_dir)

        assert "Schema file not found" in str(exc_info.value)

    def test_init_with_invalid_json(self, tmp_path: Path) -> None:
        """Test initialization with invalid JSON raises error."""
        schema_dir = tmp_path / "schemas"
        schema_dir.mkdir()

        # Create invalid JSON file
        schema_file = schema_dir / "user.schema.json"
        schema_file.write_text("{ invalid json }")

        with pytest.raises(SchemaValidationError) as exc_info:
            SchemaValidator(schema_dir)

        assert "Invalid JSON" in str(exc_info.value)

    def test_validate_user_with_valid_data(self, tmp_path: Path) -> None:
        """Test validating valid user data."""
        validator = self._create_validator(tmp_path)

        valid_user = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "username": "testuser",
            "pin_hash": "hashed_pin",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
            "is_active": True,
            "is_developer": False,
        }

        # Should not raise any exception
        validator.validate_user(valid_user)

    def test_validate_user_with_missing_required_field(self, tmp_path: Path) -> None:
        """Test validating user data with missing required field."""
        validator = self._create_validator(tmp_path)

        invalid_user = {
            "id": "550e8400-e29b-41d4-a716-4466554400000",
            "username": "testuser",
            # Missing required fields
        }

        with pytest.raises(SchemaValidationError) as exc_info:
            validator.validate_user(invalid_user)

        assert "Schema validation failed" in str(exc_info.value)

    def test_validate_user_with_invalid_type(self, tmp_path: Path) -> None:
        """Test validating user data with invalid type."""
        validator = self._create_validator(tmp_path)

        invalid_user = {
            "id": "550e8400-e29b-41d4-a716-4466554400000",
            "username": "testuser",
            "pin_hash": "hashed_pin",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
            "is_active": "not_a_boolean",  # Invalid type
            "is_developer": False,
        }

        with pytest.raises(SchemaValidationError) as exc_info:
            validator.validate_user(invalid_user)

        assert "Schema validation failed" in str(exc_info.value)

    def test_validate_role_with_valid_data(self, tmp_path: Path) -> None:
        """Test validating valid role data."""
        validator = self._create_validator(tmp_path)

        valid_role = {
            "id": "550e8400-e29b-41d4-a716-4466554400000",
            "name": "player",
            "description": "Regular player role",
            "is_protected": False,
            "created_at": "2024-01-01T00:00:00Z",
        }

        # Should not raise any exception
        validator.validate_role(valid_role)

    def test_validate_role_with_invalid_enum_value(self, tmp_path: Path) -> None:
        """Test validating role data with invalid enum value."""
        validator = self._create_validator(tmp_path)

        invalid_role = {
            "id": "550e8400-e29b-41d4-a716-4466554400000",
            "name": "invalid_role",  # Not in enum
            "description": "Invalid role",
            "is_protected": False,
            "created_at": "2024-01-01T00:00:00Z",
        }

        with pytest.raises(SchemaValidationError) as exc_info:
            validator.validate_role(invalid_role)

        assert "Schema validation failed" in str(exc_info.value)

    def test_validate_achievement_with_valid_data(self, tmp_path: Path) -> None:
        """Test validating valid achievement data."""
        validator = self._create_validator(tmp_path)

        valid_achievement = {
            "id": "550e8400-e29b-41d4-a716-4466554400000",
            "name": "First Victory",
            "description": "Win your first battle",
            "category": "combat",
            "points": 100,
            "is_hidden": False,
            "created_at": "2024-01-01T00:00:00Z",
        }

        # Should not raise any exception
        validator.validate_achievement(valid_achievement)

    def test_validate_session_with_valid_data(self, tmp_path: Path) -> None:
        """Test validating valid session data."""
        validator = self._create_validator(tmp_path)

        valid_session = {
            "id": "550e8400-e29b-41d4-a716-4466554400000",
            "user_id": "550e8400-e29b-41d4-a716-4466554400001",
            "started_at": "2024-01-01T00:00:00Z",
            "ended_at": "2024-01-01T02:30:00Z",
            "duration_seconds": 9000.0,
            "is_active": False,
            "metadata": {"game_mode": "story"},
        }

        # Should not raise any exception
        validator.validate_session(valid_session)

    def test_validate_feature_flag_with_valid_data(self, tmp_path: Path) -> None:
        """Test validating valid feature flag data."""
        validator = self._create_validator(tmp_path)

        valid_flag = {
            "id": "550e8400-e29b-41d4-a716-4466554400000",
            "name": "new_feature",
            "description": "A new experimental feature",
            "is_enabled": True,
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
        }

        # Should not raise any exception
        validator.validate_feature_flag(valid_flag)

    def test_validate_audit_entry_with_valid_data(self, tmp_path: Path) -> None:
        """Test validating valid audit entry data."""
        validator = self._create_validator(tmp_path)

        valid_audit = {
            "id": "550e8400-e29b-41d4-a716-4466554400000",
            "action": "create",
            "event_type": "USER_CREATED",
            "timestamp": "2024-01-01T00:00:00Z",
        }

        # Should not raise any exception
        validator.validate_audit_entry(valid_audit)

    def test_validate_with_unknown_schema(self, tmp_path: Path) -> None:
        """Test validating against unknown schema raises error."""
        validator = self._create_validator(tmp_path)

        with pytest.raises(SchemaValidationError) as exc_info:
            validator.validate("unknown_schema", {})

        assert "not found" in str(exc_info.value)
        assert "Available schemas" in str(exc_info.value)

    def test_validate_generic_method(self, tmp_path: Path) -> None:
        """Test generic validate method works correctly."""
        validator = self._create_validator(tmp_path)

        valid_user = {
            "id": "550e8400-e29b-41d4-a716-4466554400000",
            "username": "testuser",
            "pin_hash": "hashed_pin",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
            "is_active": True,
            "is_developer": False,
        }

        # Should not raise any exception
        validator.validate("user", valid_user)

    def test_get_available_schemas(self, tmp_path: Path) -> None:
        """Test getting list of available schemas."""
        validator = self._create_validator(tmp_path)

        schemas = validator.get_available_schemas()

        # Check that all expected schemas are present
        expected_schemas = [
            "user",
            "role",
            "achievement",
            "session",
            "feature_flag",
            "audit_entry",
        ]
        for schema in expected_schemas:
            assert schema in schemas

    def test_validation_error_message_includes_path(self, tmp_path: Path) -> None:
        """Test that validation error includes path information."""
        validator = self._create_validator(tmp_path)

        # Missing required field to trigger validation error
        invalid_user = {
            "id": "550e8400-e29b-41d4-a716-4466554400000",
            "username": "testuser",
            # Missing required fields: pin_hash, created_at, etc.
        }

        with pytest.raises(SchemaValidationError) as exc_info:
            validator.validate_user(invalid_user)

        error_msg = str(exc_info.value)
        assert "Path:" in error_msg
        assert "Message:" in error_msg
        assert "Validator:" in error_msg

    def _create_validator(self, tmp_path: Path) -> SchemaValidator:
        """Helper method to create a validator with test schemas.

        Args:
            tmp_path: Temporary path for schema files.

        Returns:
            Configured SchemaValidator instance.
        """
        schema_dir = tmp_path / "schemas"
        schema_dir.mkdir(exist_ok=True)

        # Copy actual schema files from config directory
        config_schema_dir = Path("config/accounts/schemas")
        if config_schema_dir.exists():
            for schema_file in config_schema_dir.glob("*.json"):
                target = schema_dir / schema_file.name
                target.write_text(schema_file.read_text())

        return SchemaValidator(schema_dir)


@pytest.fixture
def tmp_path() -> Generator[Path, None, None]:
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)

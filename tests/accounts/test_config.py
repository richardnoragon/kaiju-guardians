"""Unit tests for accounts configuration module.

This module contains comprehensive tests for AccountsConfig dataclass,
including default values, directory creation, file loading/saving,
and validation of constraints.
"""

import json
from pathlib import Path

import pytest

from kaiju_guardians.accounts.config import AccountsConfig


class TestAccountsConfigDefaults:
    """Test default values for AccountsConfig."""

    def test_default_path_settings(self) -> None:
        """Test default path settings."""
        config = AccountsConfig()
        assert config.data_directory == Path("data/accounts")
        assert config.config_directory == Path("config/accounts")

    def test_default_username_constraints(self) -> None:
        """Test default username constraints."""
        config = AccountsConfig()
        assert config.min_username_length == 3
        assert config.max_username_length == 20

    def test_default_pin_settings(self) -> None:
        """Test default PIN settings."""
        config = AccountsConfig()
        assert config.pin_min_length == 4
        assert config.pin_max_length == 8
        assert config.pin_max_attempts == 3

    def test_default_feature_toggles(self) -> None:
        """Test default feature toggles."""
        config = AccountsConfig()
        assert config.enable_achievements is True
        assert config.enable_sessions is True
        assert config.enable_audit_logging is True
        assert config.enable_feature_flags is True

    def test_default_developer_settings(self) -> None:
        """Test default developer settings."""
        config = AccountsConfig()
        assert config.developer_console_key is None
        assert config.developer_accounts == []


class TestEnsureDirectories:
    """Test directory creation functionality."""

    def test_ensure_directories_creates_missing_dirs(self, tmp_path: Path) -> None:
        """Test that ensure_directories creates missing directories."""
        config = AccountsConfig(
            data_directory=tmp_path / "data" / "accounts",
            config_directory=tmp_path / "config" / "accounts",
        )

        config.ensure_directories()

        assert config.data_directory.exists()
        assert config.data_directory.is_dir()
        assert config.config_directory.exists()
        assert config.config_directory.is_dir()

    def test_ensure_directories_idempotent(self, tmp_path: Path) -> None:
        """Test that ensure_directories is idempotent."""
        config = AccountsConfig(
            data_directory=tmp_path / "data" / "accounts",
            config_directory=tmp_path / "config" / "accounts",
        )

        # Create directories once
        config.ensure_directories()

        # Call again - should not raise errors
        config.ensure_directories()

        assert config.data_directory.exists()
        assert config.config_directory.exists()

    def test_ensure_directories_creates_parent_dirs(self, tmp_path: Path) -> None:
        """Test that ensure_directories creates parent directories."""
        nested_path = tmp_path / "level1" / "level2" / "level3"
        config = AccountsConfig(
            data_directory=nested_path / "data",
            config_directory=nested_path / "config",
        )

        config.ensure_directories()

        assert config.data_directory.exists()
        assert config.config_directory.exists()


class TestToDict:
    """Test configuration serialization to dictionary."""

    def test_to_dict_converts_paths_to_strings(self) -> None:
        """Test that to_dict converts Path objects to strings."""
        config = AccountsConfig(
            data_directory=Path("custom/data"),
            config_directory=Path("custom/config"),
        )

        result = config.to_dict()

        assert isinstance(result["data_directory"], str)
        assert isinstance(result["config_directory"], str)
        # Normalize path separators for cross-platform comparison
        assert result["data_directory"].replace("\\", "/") == "custom/data"
        assert result["config_directory"].replace("\\", "/") == "custom/config"

    def test_to_dict_includes_all_fields(self) -> None:
        """Test that to_dict includes all configuration fields."""
        config = AccountsConfig(
            min_username_length=5,
            max_username_length=25,
            pin_min_length=6,
            pin_max_length=10,
            pin_max_attempts=5,
            enable_achievements=False,
            enable_sessions=False,
            developer_console_key="secret_key",
            developer_accounts=["dev1", "dev2"],
        )

        result = config.to_dict()

        assert result["min_username_length"] == 5
        assert result["max_username_length"] == 25
        assert result["pin_min_length"] == 6
        assert result["pin_max_length"] == 10
        assert result["pin_max_attempts"] == 5
        assert result["enable_achievements"] is False
        assert result["enable_sessions"] is False
        assert result["developer_console_key"] == "secret_key"
        assert result["developer_accounts"] == ["dev1", "dev2"]


class TestLoadFromFile:
    """Test configuration loading from JSON file."""

    def test_load_from_file_creates_config(self, tmp_path: Path) -> None:
        """Test that load_from_file creates AccountsConfig instance."""
        config_file = tmp_path / "config.json"
        config_data = {
            "data_directory": "custom/data",
            "config_directory": "custom/config",
            "min_username_length": 4,
            "max_username_length": 15,
            "pin_min_length": 5,
            "pin_max_length": 9,
            "pin_max_attempts": 4,
            "enable_achievements": False,
            "developer_accounts": ["dev1"],
        }

        config_file.write_text(json.dumps(config_data))

        config = AccountsConfig.load_from_file(config_file)

        assert isinstance(config, AccountsConfig)
        assert config.data_directory == Path("custom/data")
        assert config.config_directory == Path("custom/config")
        assert config.min_username_length == 4
        assert config.max_username_length == 15
        assert config.pin_min_length == 5
        assert config.pin_max_length == 9
        assert config.pin_max_attempts == 4
        assert config.enable_achievements is False
        assert config.developer_accounts == ["dev1"]

    def test_load_from_file_converts_string_paths(self, tmp_path: Path) -> None:
        """Test that load_from_file converts string paths to Path objects."""
        config_file = tmp_path / "config.json"
        config_data = {
            "data_directory": "data/accounts",
            "config_directory": "config/accounts",
        }

        config_file.write_text(json.dumps(config_data))

        config = AccountsConfig.load_from_file(config_file)

        assert isinstance(config.data_directory, Path)
        assert isinstance(config.config_directory, Path)

    def test_load_from_file_handles_missing_fields(self, tmp_path: Path) -> None:
        """Test that load_from_file uses defaults for missing fields."""
        config_file = tmp_path / "config.json"
        config_data = {
            "min_username_length": 5,
        }

        config_file.write_text(json.dumps(config_data))

        config = AccountsConfig.load_from_file(config_file)

        assert config.min_username_length == 5
        # Other fields should use defaults
        assert config.max_username_length == 20
        assert config.pin_min_length == 4
        assert config.enable_achievements is True

    def test_load_from_file_raises_file_not_found(self, tmp_path: Path) -> None:
        """Test that load_from_file raises FileNotFoundError."""
        config_file = tmp_path / "nonexistent.json"

        with pytest.raises(FileNotFoundError):
            AccountsConfig.load_from_file(config_file)

    def test_load_from_file_raises_json_decode_error(self, tmp_path: Path) -> None:
        """Test that load_from_file raises JSONDecodeError."""
        config_file = tmp_path / "invalid.json"
        config_file.write_text("{ invalid json }")

        with pytest.raises(json.JSONDecodeError):
            AccountsConfig.load_from_file(config_file)


class TestSaveToFile:
    """Test configuration saving to JSON file."""

    def test_save_to_file_creates_file(self, tmp_path: Path) -> None:
        """Test that save_to_file creates configuration file."""
        config_file = tmp_path / "config.json"
        config = AccountsConfig(
            data_directory=Path("custom/data"),
            config_directory=Path("custom/config"),
        )

        config.save_to_file(config_file)

        assert config_file.exists()
        assert config_file.is_file()

    def test_save_to_file_creates_parent_directory(self, tmp_path: Path) -> None:
        """Test that save_to_file creates parent directories."""
        nested_path = tmp_path / "level1" / "level2" / "config.json"
        config = AccountsConfig()

        config.save_to_file(nested_path)

        assert nested_path.exists()
        assert nested_path.parent.exists()

    def test_save_to_file_writes_valid_json(self, tmp_path: Path) -> None:
        """Test that save_to_file writes valid JSON."""
        config_file = tmp_path / "config.json"
        config = AccountsConfig(
            min_username_length=5,
            max_username_length=25,
            developer_accounts=["dev1", "dev2"],
        )

        config.save_to_file(config_file)

        # Should not raise JSONDecodeError
        data = json.loads(config_file.read_text())
        assert data["min_username_length"] == 5
        assert data["max_username_length"] == 25
        assert data["developer_accounts"] == ["dev1", "dev2"]

    def test_save_to_file_converts_paths_to_strings(self, tmp_path: Path) -> None:
        """Test that save_to_file converts Path objects to strings."""
        config_file = tmp_path / "config.json"
        config = AccountsConfig(
            data_directory=Path("custom/data"),
            config_directory=Path("custom/config"),
        )

        config.save_to_file(config_file)

        data = json.loads(config_file.read_text())
        assert isinstance(data["data_directory"], str)
        assert isinstance(data["config_directory"], str)

    def test_save_and_load_roundtrip(self, tmp_path: Path) -> None:
        """Test that save and load operations are consistent."""
        config_file = tmp_path / "config.json"
        original_config = AccountsConfig(
            data_directory=Path("custom/data"),
            config_directory=Path("custom/config"),
            min_username_length=5,
            max_username_length=25,
            pin_min_length=6,
            pin_max_length=10,
            pin_max_attempts=5,
            enable_achievements=False,
            enable_sessions=False,
            developer_console_key="secret_key",
            developer_accounts=["dev1", "dev2", "dev3"],
        )

        original_config.save_to_file(config_file)
        loaded_config = AccountsConfig.load_from_file(config_file)

        assert loaded_config.data_directory == original_config.data_directory
        assert loaded_config.config_directory == original_config.config_directory
        assert loaded_config.min_username_length == original_config.min_username_length
        assert loaded_config.max_username_length == original_config.max_username_length
        assert loaded_config.pin_min_length == original_config.pin_min_length
        assert loaded_config.pin_max_length == original_config.pin_max_length
        assert loaded_config.pin_max_attempts == original_config.pin_max_attempts
        assert loaded_config.enable_achievements == original_config.enable_achievements
        assert loaded_config.enable_sessions == original_config.enable_sessions
        assert (
            loaded_config.developer_console_key == original_config.developer_console_key
        )
        assert loaded_config.developer_accounts == original_config.developer_accounts


class TestValidate:
    """Test configuration validation."""

    def test_validate_with_valid_config(self) -> None:
        """Test that validate passes for valid configuration."""
        config = AccountsConfig()
        # Should not raise any exception
        config.validate()

    def test_validate_min_username_length_too_low(self) -> None:
        """Test that validate raises error for min_username_length < 1."""
        config = AccountsConfig(min_username_length=0)

        with pytest.raises(ValueError) as exc_info:
            config.validate()

        assert "min_username_length must be at least 1" in str(exc_info.value)

    def test_validate_max_username_length_less_than_min(self) -> None:
        """Test that validate raises error when max < min username length."""
        config = AccountsConfig(min_username_length=10, max_username_length=5)

        with pytest.raises(ValueError) as exc_info:
            config.validate()

        assert "max_username_length must be >= min_username_length" in str(
            exc_info.value
        )

    def test_validate_pin_min_length_too_low(self) -> None:
        """Test that validate raises error for pin_min_length < 1."""
        config = AccountsConfig(pin_min_length=0)

        with pytest.raises(ValueError) as exc_info:
            config.validate()

        assert "pin_min_length must be at least 1" in str(exc_info.value)

    def test_validate_pin_max_length_less_than_min(self) -> None:
        """Test that validate raises error when max < min PIN length."""
        config = AccountsConfig(pin_min_length=8, pin_max_length=4)

        with pytest.raises(ValueError) as exc_info:
            config.validate()

        assert "pin_max_length must be >= pin_min_length" in str(exc_info.value)

    def test_validate_pin_max_attempts_too_low(self) -> None:
        """Test that validate raises error for pin_max_attempts < 1."""
        config = AccountsConfig(pin_max_attempts=0)

        with pytest.raises(ValueError) as exc_info:
            config.validate()

        assert "pin_max_attempts must be at least 1" in str(exc_info.value)

    def test_validate_developer_accounts_not_list(self) -> None:
        """Test that validate raises error when not a list."""
        config = AccountsConfig(developer_accounts="not_a_list")  # type: ignore

        with pytest.raises(ValueError) as exc_info:
            config.validate()

        assert "developer_accounts must be a list" in str(exc_info.value)

    def test_validate_developer_account_not_string(self) -> None:
        """Test that validate raises error when not a string."""
        config = AccountsConfig(developer_accounts=["valid", 123])  # type: ignore

        with pytest.raises(ValueError) as exc_info:
            config.validate()

        assert "All developer accounts must be strings" in str(exc_info.value)

    def test_validate_developer_account_empty_string(self) -> None:
        """Test that validate raises error for empty developer account."""
        config = AccountsConfig(developer_accounts=["valid", ""])

        with pytest.raises(ValueError) as exc_info:
            config.validate()

        assert "Developer account usernames cannot be empty" in str(exc_info.value)

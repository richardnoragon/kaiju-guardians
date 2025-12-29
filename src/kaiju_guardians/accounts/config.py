"""Configuration module for the accounts system.

This module provides the AccountsConfig dataclass which manages all
configuration settings for the accounts system including paths,
constraints, feature toggles, and developer settings.
"""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class AccountsConfig:
    """Configuration settings for the accounts system.

    This dataclass contains all configurable parameters for the accounts
    system, including file paths, validation constraints, feature toggles,
    and developer settings.

    Attributes:
        data_directory: Path to data storage directory
        config_directory: Path to configuration directory
        min_username_length: Minimum username length
        max_username_length: Maximum username length
        pin_min_length: Minimum PIN length
        pin_max_length: Maximum PIN length
        pin_max_attempts: Maximum PIN attempts before lockout
        enable_achievements: Enable achievement system
        enable_sessions: Enable session management
        enable_audit_logging: Enable audit logging
        enable_feature_flags: Enable feature flag system
        developer_console_key: Key to unlock developer console
        developer_accounts: List of developer account usernames
    """

    # Path Settings
    data_directory: Path = field(default_factory=lambda: Path("data/accounts"))
    config_directory: Path = field(
        default_factory=lambda: Path("config/accounts")
    )

    # Username Constraints
    min_username_length: int = 3
    max_username_length: int = 20

    # PIN Settings
    pin_min_length: int = 4
    pin_max_length: int = 8
    pin_max_attempts: int = 3

    # Feature Toggles
    enable_achievements: bool = True
    enable_sessions: bool = True
    enable_audit_logging: bool = True
    enable_feature_flags: bool = True

    # Developer Settings
    developer_console_key: str | None = None
    developer_accounts: list[str] = field(default_factory=list)

    def ensure_directories(self) -> None:
        """Create data and config directories if they don't exist.

        This method ensures that both the data_directory and config_directory
        paths exist by creating them if necessary. Parent directories are
        created as needed.

        Raises:
            OSError: If directory creation fails due to permission issues
                or other filesystem errors.
        """
        self.data_directory.mkdir(parents=True, exist_ok=True)
        self.config_directory.mkdir(parents=True, exist_ok=True)

    def to_dict(self) -> dict[str, Any]:
        """Convert configuration to a dictionary.

        This method serializes the configuration to a dictionary suitable
        for JSON serialization. Path objects are converted to strings.

        Returns:
            Dictionary representation of the configuration with all
            Path objects converted to strings.
        """
        config_dict = asdict(self)
        # Convert Path objects to strings for JSON serialization
        config_dict["data_directory"] = str(self.data_directory)
        config_dict["config_directory"] = str(self.config_directory)
        return config_dict

    @classmethod
    def load_from_file(cls, path: Path) -> "AccountsConfig":
        """Load configuration from a JSON file.

        This classmethod reads a JSON configuration file and creates an
        AccountsConfig instance from its contents. Path strings in the file
        are converted to Path objects.

        Args:
            path: Path to the JSON configuration file.

        Returns:
            A new AccountsConfig instance populated with values from the file.

        Raises:
            FileNotFoundError: If the configuration file does not exist.
            json.JSONDecodeError: If the file contains invalid JSON.
            ValueError: If the configuration contains invalid values.
        """
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)

        # Convert string paths back to Path objects
        if (
            "data_directory" in data
            and isinstance(data["data_directory"], str)
        ):
            data["data_directory"] = Path(data["data_directory"])
        if (
            "config_directory" in data
            and isinstance(data["config_directory"], str)
        ):
            data["config_directory"] = Path(data["config_directory"])

        return cls(**data)

    def save_to_file(self, path: Path) -> None:
        """Save configuration to a JSON file.

        This method serializes the current configuration to JSON and writes
        it to the specified file. The file is created if it doesn't exist,
        and overwritten if it does.

        Args:
            path: Path where the JSON configuration file should be saved.

        Raises:
            OSError: If the file cannot be written due to permission issues
                or other filesystem errors.
            TypeError: If the configuration contains non-serializable values.
        """
        config_dict = self.to_dict()

        # Ensure parent directory exists
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", encoding="utf-8") as f:
            json.dump(config_dict, f, indent=2, ensure_ascii=False)

    def validate(self) -> None:
        """Validate configuration values.

        This method checks that all configuration values are within
        acceptable ranges and logically consistent.

        Raises:
            ValueError: If any configuration value is invalid.
        """
        # Validate username constraints
        if self.min_username_length < 1:
            raise ValueError("min_username_length must be at least 1")
        if self.max_username_length < self.min_username_length:
            raise ValueError(
                "max_username_length must be >= min_username_length"
            )

        # Validate PIN constraints
        if self.pin_min_length < 1:
            raise ValueError("pin_min_length must be at least 1")
        if self.pin_max_length < self.pin_min_length:
            raise ValueError("pin_max_length must be >= pin_min_length")
        if self.pin_max_attempts < 1:
            raise ValueError("pin_max_attempts must be at least 1")

        # Validate developer accounts
        if not isinstance(self.developer_accounts, list):
            raise ValueError("developer_accounts must be a list")
        for account in self.developer_accounts:
            if not isinstance(account, str):
                raise ValueError("All developer accounts must be strings")
            if not account:
                raise ValueError("Developer account usernames cannot be empty")

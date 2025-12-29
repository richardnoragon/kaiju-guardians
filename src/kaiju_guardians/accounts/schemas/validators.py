"""Schema validator module for Accounts system.

This module provides validation functionality for JSON data against
JSON schemas defined in config/accounts/schemas directory.
"""

import json
from pathlib import Path
from typing import Any, Dict

import jsonschema

from kaiju_guardians.accounts.exceptions import SchemaValidationError


class SchemaValidator:
    """Validator for JSON schemas in Accounts system.

    This class loads JSON schemas from a configuration directory and
    provides methods to validate data against those schemas.

    Attributes:
        config_directory: Path to the directory containing JSON schema files.
        schemas: Dictionary mapping schema names to loaded schema objects.
    """

    # Mapping of schema names to their file names
    _SCHEMA_FILES = {
        "user": "user.schema.json",
        "role": "role.schema.json",
        "achievement": "achievement.schema.json",
        "session": "session.schema.json",
        "feature_flag": "feature_flag.schema.json",
        "audit_entry": "audit_entry.schema.json",
    }

    def __init__(self, config_directory: Path) -> None:
        """Initialize SchemaValidator.

        Args:
            config_directory: Path to the directory containing JSON schema
                files.

        Raises:
            FileNotFoundError: If config directory does not exist.
            SchemaValidationError: If schemas cannot be loaded.
        """
        self.config_directory = Path(config_directory)
        self.schemas: Dict[str, Dict[str, Any]] = {}

        if not self.config_directory.exists():
            raise FileNotFoundError(
                f"Schema directory not found: {self.config_directory}"
            )

        self._load_schemas()

    def _load_schemas(self) -> None:
        """Load all JSON schemas from config directory.

        Raises:
            SchemaValidationError: If a schema file cannot be loaded
                or parsed.
        """
        for schema_name, filename in self._SCHEMA_FILES.items():
            schema_path = self.config_directory / filename

            if not schema_path.exists():
                raise SchemaValidationError(f"Schema file not found: {schema_path}")

            try:
                with open(schema_path, "r", encoding="utf-8") as f:
                    schema = json.load(f)
                    self.schemas[schema_name] = schema
            except json.JSONDecodeError as e:
                raise SchemaValidationError(
                    f"Invalid JSON in schema file {filename}: {e}"
                )
            except Exception as e:
                raise SchemaValidationError(
                    f"Failed to load schema file {filename}: {e}"
                )

    def _validate(self, schema_name: str, data: Dict[str, Any]) -> None:
        """Internal method to validate data against a schema.

        Args:
            schema_name: Name of the schema to validate against.
            data: Dictionary containing the data to validate.

        Raises:
            SchemaValidationError: If the schema is not found or
                validation fails.
        """
        if schema_name not in self.schemas:
            raise SchemaValidationError(
                f"Schema '{schema_name}' not found. "
                f"Available schemas: {list(self.schemas.keys())}"
            )

        schema = self.schemas[schema_name]

        try:
            jsonschema.validate(instance=data, schema=schema)
        except jsonschema.ValidationError as e:
            # Build a detailed error message
            error_path = " -> ".join(str(p) for p in e.path) if e.path else "root"
            error_message = (
                f"Schema validation failed for '{schema_name}':\n"
                f"  Path: {error_path}\n"
                f"  Message: {e.message}\n"
                f"  Validator: {e.validator}\n"
            )
            raise SchemaValidationError(error_message) from e
        except jsonschema.SchemaError as e:
            raise SchemaValidationError(
                f"Invalid schema '{schema_name}': {e.message}"
            ) from e

    def validate_user(self, data: Dict[str, Any]) -> None:
        """Validate user data against user schema.

        Args:
            data: Dictionary containing user data to validate.

        Raises:
            SchemaValidationError: If validation fails.
        """
        self._validate("user", data)

    def validate_role(self, data: Dict[str, Any]) -> None:
        """Validate role data against role schema.

        Args:
            data: Dictionary containing role data to validate.

        Raises:
            SchemaValidationError: If validation fails.
        """
        self._validate("role", data)

    def validate_achievement(self, data: Dict[str, Any]) -> None:
        """Validate achievement data against achievement schema.

        Args:
            data: Dictionary containing achievement data to validate.

        Raises:
            SchemaValidationError: If validation fails.
        """
        self._validate("achievement", data)

    def validate_session(self, data: Dict[str, Any]) -> None:
        """Validate session data against session schema.

        Args:
            data: Dictionary containing session data to validate.

        Raises:
            SchemaValidationError: If validation fails.
        """
        self._validate("session", data)

    def validate_feature_flag(self, data: Dict[str, Any]) -> None:
        """Validate feature flag data against feature_flag schema.

        Args:
            data: Dictionary containing feature flag data to validate.

        Raises:
            SchemaValidationError: If validation fails.
        """
        self._validate("feature_flag", data)

    def validate_audit_entry(self, data: Dict[str, Any]) -> None:
        """Validate audit entry data against audit_entry schema.

        Args:
            data: Dictionary containing audit entry data to validate.

        Raises:
            SchemaValidationError: If validation fails.
        """
        self._validate("audit_entry", data)

    def validate(self, schema_name: str, data: Dict[str, Any]) -> None:
        """Generic validation method that accepts a schema name.

        Args:
            schema_name: Name of the schema to validate against.
            data: Dictionary containing the data to validate.

        Raises:
            SchemaValidationError: If the schema is not found or
                validation fails.
        """
        self._validate(schema_name, data)

    def get_available_schemas(self) -> list[str]:
        """Get a list of available schema names.

        Returns:
            List of schema names that can be used for validation.
        """
        return list(self.schemas.keys())

"""Schema-backed validator for multiplayer configuration payloads."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Tuple
from uuid import UUID

from jsonschema import Draft7Validator, ValidationError

from ..config import MultiplayerConfig
from ..profile import MultiplayerConfigurationProfile

LOGGER = logging.getLogger(__name__)


class MultiplayerConfigValidationError(Exception):
    """Raised when a multiplayer configuration payload fails validation."""

    def __init__(self, message: str, *, errors: Optional[Iterable[str]] = None) -> None:
        super().__init__(message)
        self.errors = list(errors or [])

    def __str__(self) -> str:  # pragma: no cover - inherited repr
        if not self.errors:
            return super().__str__()
        joined = "; ".join(self.errors)
        return f"{super().__str__()} ({joined})"


class MultiplayerConfigValidator:
    """Validate multiplayer configuration payloads against the JSON schema."""

    def __init__(self, *, schema_path: Optional[Path] = None) -> None:
        self._schema_path = schema_path or self._default_schema_path()
        self._schema = self._load_schema(self._schema_path)
        self._validator = Draft7Validator(self._schema)

    @staticmethod
    def _default_schema_path() -> Path:
        """Determine the default schema path bundled with the repository."""

        module_path = Path(__file__).resolve()
        repo_root = module_path.parents[4]
        return repo_root / "config" / "multiplayer" / "multiplayer_config.schema.json"

    @staticmethod
    def _load_schema(path: Path) -> Dict[str, Any]:
        if not path.exists():
            raise FileNotFoundError(f"Multiplayer config schema not found: {path}")
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def validate(
        self,
        payload: Dict[str, Any],
        *,
        session_id: Optional[UUID] = None,
        source_fixture: Optional[str] = None,
    ) -> Tuple[MultiplayerConfigurationProfile, Dict[str, Any]]:
        """Validate payload and return a normalized profile plus payload."""

        normalized = self._normalize_payload(payload)
        errors = sorted(
            self._validator.iter_errors(normalized),
            key=lambda err: err.path,
        )

        if errors:
            formatted = [self._format_error(error) for error in errors]
            LOGGER.debug("Multiplayer config validation failed: %s", formatted)
            raise MultiplayerConfigValidationError(
                "Multiplayer configuration payload failed validation",
                errors=formatted,
            )

        config_kwargs = {
            "network": normalized["network"],
            "sync": normalized["sync"],
            "session": normalized["session"],
            "lobby": normalized["lobby"],
            "custom_settings": normalized.get("custom_settings", {}),
            "host_override": normalized.get("host_override"),
            "port_override": normalized.get("port_override"),
            "protocol_override": normalized.get("protocol_override"),
            "source_fixture": normalized.get("source_fixture"),
        }

        config = MultiplayerConfig(**config_kwargs)
        profile = MultiplayerConfigurationProfile.from_config(
            config,
            session_id=session_id,
            source_fixture=source_fixture or normalized.get("source_fixture"),
        )
        runtime_payload = profile.to_runtime_payload()
        return profile, runtime_payload

    def validate_file(
        self,
        file_path: Path,
        *,
        session_id: Optional[UUID] = None,
        source_fixture: Optional[str] = None,
    ) -> Tuple[MultiplayerConfigurationProfile, Dict[str, Any]]:
        """Validate payload content from a JSON file."""

        with file_path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        return self.validate(
            payload,
            session_id=session_id,
            source_fixture=source_fixture,
        )

    @staticmethod
    def _normalize_payload(raw: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize overrides while preserving original payload semantics."""

        payload = dict(raw)
        overrides = payload.get("overrides", {})

        if not isinstance(overrides, dict):
            overrides = {}

        for key in ("host", "port", "protocol"):
            top_level_key = f"{key}_override"
            if top_level_key not in payload and key in overrides:
                payload[top_level_key] = overrides[key]

        payload.setdefault("custom_settings", {})
        return payload

    @staticmethod
    def _format_error(error: ValidationError) -> str:
        """Render a human-friendly validation error."""

        location = " -> ".join(str(x) for x in error.path) or "root"
        return f"{location}: {error.message}"

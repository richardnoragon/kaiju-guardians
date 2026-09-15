"""Local named profiles and completed-level checkpoints."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from kaiju_guardians.gameplay.first_playable_content import LEVELS, ROLES

USERNAME_PATTERN = re.compile(r"[A-Za-z][A-Za-z0-9_-]{2,23}\Z")
DEV_USERNAME = "developer"
SAVE_ENV = "KAIJU_GUARDIANS_SAVE_DIR"
DEV_ENV = "KAIJU_GUARDIANS_DEV_MODE"


def default_profile_dir() -> Path:
    override = os.environ.get(SAVE_ENV)
    if override:
        return Path(override).expanduser()
    data_home = os.environ.get("XDG_DATA_HOME")
    base = Path(data_home) if data_home else Path.home() / ".local" / "share"
    return base / "kaiju-guardians" / "profiles"


def validate_username(username: str) -> str:
    if not USERNAME_PATTERN.fullmatch(username):
        raise ValueError(
            "Use 3-24 letters, numbers, _ or -; start with a letter"
        )
    if username.lower() == DEV_USERNAME:
        raise ValueError("The developer name is reserved")
    return username.lower()


@dataclass(frozen=True)
class Progress:
    """Start-of-level state saved after a beacon is completed."""

    level: int
    roles: tuple[str, str, str]
    active: tuple[bool, bool, bool]
    completed: bool = False

    def validate(self) -> None:
        if not isinstance(self.level, int) or isinstance(self.level, bool):
            raise ValueError("Saved level is invalid")
        if not 1 <= self.level <= len(LEVELS):
            raise ValueError("Saved level is unavailable")
        if sorted(self.roles) != sorted(ROLES):
            raise ValueError("Saved characters are invalid")
        if len(self.active) != 3 or not any(self.active):
            raise ValueError("Saved party is invalid")
        if any(not isinstance(value, bool) for value in self.active):
            raise ValueError("Saved party flags are invalid")
        if not isinstance(self.completed, bool):
            raise ValueError("Saved completion flag is invalid")


class ProfileStore:
    """Write one JSON file per username without replacing other profiles."""

    def __init__(self, directory: Path | None = None) -> None:
        self.directory = directory or default_profile_dir()

    def _path(self, username: str) -> Path:
        return self.directory / f"{validate_username(username)}.json"

    def create(self, username: str) -> None:
        """Create a named account once; leave an existing save untouched."""
        path = self._path(username)
        if path.exists():
            self._read(path)
            return
        self.directory.mkdir(parents=True, exist_ok=True)
        self._write(path, {"version": 1, "username": username, "save": None})

    def has_progress(self, username: str) -> bool:
        path = self._path(username)
        if not path.exists():
            return False
        return self._read(path)["save"] is not None

    def load(self, username: str) -> Progress:
        path = self._path(username)
        if not path.exists():
            raise FileNotFoundError("No account with that username")
        save = self._read(path)["save"]
        if save is None:
            raise FileNotFoundError("This username has no saved level yet")
        try:
            progress = Progress(
                level=save["level"],
                roles=tuple(save["roles"]),
                active=tuple(save["active"]),
                completed=save["completed"],
            )
            progress.validate()
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Saved progress is invalid") from exc
        return progress

    def save(self, username: str, progress: Progress) -> None:
        progress.validate()
        path = self._path(username)
        if not path.exists():
            raise FileNotFoundError("Create a username before saving")
        data = self._read(path)
        data["save"] = {
            "level": progress.level,
            "roles": list(progress.roles),
            "active": list(progress.active),
            "completed": progress.completed,
        }
        self._write(path, data)

    @staticmethod
    def _read(path: Path) -> dict:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError("Profile file cannot be read") from exc
        if not isinstance(data, dict) or data.get("version") != 1:
            raise ValueError("Profile format is unsupported")
        if "save" not in data or "username" not in data:
            raise ValueError("Profile file is incomplete")
        return data

    @staticmethod
    def _write(path: Path, data: dict) -> None:
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
        os.replace(temporary, path)

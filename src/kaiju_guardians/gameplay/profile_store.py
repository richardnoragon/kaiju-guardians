"""Local named profiles and completed-level checkpoints."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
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
        raise ValueError("Use 3-24 letters, numbers, _ or -; start with a letter")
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
    upgrades: dict = field(default_factory=dict)
    rewards: tuple[str, ...] = ()
    unlocked_level: int = field(default=0, compare=False)

    @property
    def highest_unlocked(self) -> int:
        return self.unlocked_level or self.level

    def validate(self) -> None:
        if not isinstance(self.level, int) or isinstance(self.level, bool):
            raise TypeError("Saved level is invalid")
        if not 1 <= self.level <= len(LEVELS):
            raise ValueError("Saved level is unavailable")
        if not isinstance(self.unlocked_level, int) or isinstance(
            self.unlocked_level, bool
        ):
            raise TypeError("Saved unlocked level is invalid")
        if not self.level <= self.highest_unlocked <= len(LEVELS):
            raise ValueError("Saved unlocked level is unavailable")
        if sorted(self.roles) != sorted(ROLES):
            raise ValueError("Saved characters are invalid")
        if len(self.active) != 3 or not any(self.active):
            raise ValueError("Saved party is invalid")
        if any(not isinstance(value, bool) for value in self.active):
            raise ValueError("Saved party flags are invalid")
        from kaiju_guardians.gameplay.upgrade_trees import Upgrades

        Upgrades.from_dict(self.upgrades, len(LEVELS))
        if not isinstance(self.rewards, tuple) or any(
            not isinstance(r, str) for r in self.rewards
        ):
            raise ValueError("Saved rewards are invalid")
        if not isinstance(self.completed, bool):
            raise TypeError("Saved completion flag is invalid")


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

    def training_completed(self, username: str) -> bool:
        """Old profiles default to needing the new introductory practice."""
        return self._read(self._path(username)).get("training_completed") is True

    def complete_training(self, username: str) -> None:
        """Persist onboarding without changing an existing level checkpoint."""
        path = self._path(username)
        data = self._read(path)
        data["training_completed"] = True
        self._write(path, data)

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
            if not isinstance(save, dict) or not isinstance(
                save.get("rewards", []), list
            ):
                raise ValueError("Saved checkpoint fields are invalid")
            progress = Progress(
                level=_saved_level(save),
                roles=tuple(save["roles"]),
                active=tuple(save["active"]),
                completed=save["completed"],
                upgrades=save.get("upgrades", {}),
                rewards=tuple(save.get("rewards", [])),
                unlocked_level=save.get("unlocked_level", _saved_level(save)),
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
            "campaign": "seven-zones-v1",
            "upgrades": progress.upgrades,
            "rewards": list(progress.rewards),
            "unlocked_level": progress.highest_unlocked,
        }
        self._write(path, data)

    @staticmethod
    def _read(path: Path) -> dict:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError("Profile file cannot be read") from exc
        if (
            not isinstance(data, dict)
            or type(data.get("version")) is not int
            or data["version"] != 1
        ):
            raise ValueError("Profile format is unsupported")
        if "save" not in data or "username" not in data:
            raise ValueError("Profile file is incomplete")
        return data

    @staticmethod
    def _write(path: Path, data: dict) -> None:
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
        os.replace(temporary, path)


def _saved_level(save: dict) -> int:
    level = save["level"]
    if type(level) is not int:
        raise TypeError("Saved level must be an integer")
    campaign = save.get("campaign")
    if campaign == "seven-zones-v1":
        return level
    if campaign is not None:
        raise ValueError("Unknown saved campaign")
    return {1: 1, 2: 3, 3: 2, 4: 4, 5: 7}[level]

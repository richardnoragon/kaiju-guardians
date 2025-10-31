#!/usr/bin/env python3
"""Utility support for remediation artifact generation and tracking."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable, Optional, Tuple, Union

PathLike = Union[str, Path]


@dataclass(frozen=True)
class ArtifactMetadata:
    """Metadata describing an emitted remediation artifact."""

    path: Path
    checksum: str
    created_at: datetime


class ArtifactHelper:
    """Helper for writing remediation artifacts with deterministic naming."""

    _DEFAULT_CHUNK_SIZE = 65536

    def __init__(
        self,
        base_directory: PathLike = Path("reports"),
        *,
        base_dir: Optional[PathLike] = None,
        project_name: Optional[str] = None,
        clock: Optional[Callable[[], datetime]] = None,
        chunk_size: int = _DEFAULT_CHUNK_SIZE,
    ) -> None:
        if base_dir is not None:
            if base_directory != Path("reports"):
                raise ValueError(
                    "Specify either base_directory or base_dir, not both",
                )
            base_directory = base_dir

        self._base_directory = Path(base_directory)
        self._clock = clock or self._utc_now
        self._chunk_size = max(1, chunk_size)
        self._project_name = project_name or "kaiju_guardians"

    @staticmethod
    def _utc_now() -> datetime:
        """Return the current UTC timestamp without microseconds."""

        return datetime.now(timezone.utc).replace(microsecond=0)

    @property
    def base_directory(self) -> Path:
        """Expose the root directory used for artifact publication."""

        return self._base_directory

    def timestamped_name(
        self,
        prefix: str,
        *,
        extension: str = ".json",
        timestamp: Optional[datetime] = None,
    ) -> str:
        """Generate a timestamped artifact filename using UTC semantics."""

        safe_extension = extension if extension.startswith(".") else f".{extension}"
        formatted = self._format_timestamp(timestamp)
        return f"{prefix}_{formatted}{safe_extension}"

    def ensure_directory(self, *relative_parts: PathLike) -> Path:
        """Create (if needed) and return a reports-relative directory."""

        directory = self._base_directory.joinpath(
            *self._normalize_parts(relative_parts)
        )
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def build_artifact_path(
        self,
        *relative_parts: PathLike,
        filename: str,
        create_dirs: bool = True,
    ) -> Path:
        """Resolve an artifact path under the base directory."""

        if not filename:
            raise ValueError("filename must be provided")

        if create_dirs:
            directory = self.ensure_directory(*relative_parts)
        else:
            directory = self._base_directory.joinpath(
                *self._normalize_parts(relative_parts)
            )

        return directory / filename

    def write_text_artifact(
        self,
        *relative_parts: PathLike,
        filename: str,
        content: str,
        encoding: str = "utf-8",
    ) -> ArtifactMetadata:
        """Write text content to an artifact and return metadata."""

        created_at = self._clock()
        path = self.build_artifact_path(
            *relative_parts,
            filename=filename,
            create_dirs=True,
        )
        path.write_text(content, encoding=encoding)
        checksum = self.compute_checksum_for_path(path)
        return ArtifactMetadata(
            path=path,
            checksum=checksum,
            created_at=created_at,
        )

    def write_bytes_artifact(
        self,
        *relative_parts: PathLike,
        filename: str,
        data: bytes,
    ) -> ArtifactMetadata:
        """Write binary content to an artifact and return metadata."""

        created_at = self._clock()
        path = self.build_artifact_path(
            *relative_parts,
            filename=filename,
            create_dirs=True,
        )
        path.write_bytes(data)
        checksum = self.compute_checksum_for_bytes(data)
        return ArtifactMetadata(
            path=path,
            checksum=checksum,
            created_at=created_at,
        )

    def create_artifact_path(
        self,
        prefix: str,
        extension: str = "json",
    ) -> Path:
        """Legacy helper for creating an empty artifact path."""

        filename = self.timestamped_name(prefix, extension=extension)
        path = self.build_artifact_path(
            self._project_name,
            prefix,
            filename=filename,
            create_dirs=True,
        )
        path.touch(exist_ok=True)
        return path

    def generate_checksum(self, path: PathLike) -> str:
        """Legacy alias for computing a checksum for an artifact file."""

        target = Path(path)
        if not target.exists():
            raise FileNotFoundError(target)
        return self.compute_checksum_for_path(target)

    def compute_checksum_for_path(self, path: Path) -> str:
        """Compute a SHA-256 checksum for an existing file."""

        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(self._chunk_size), b""):
                digest.update(chunk)
        return digest.hexdigest()

    @staticmethod
    def compute_checksum_for_bytes(data: bytes) -> str:
        """Compute a SHA-256 checksum for in-memory bytes."""

        digest = hashlib.sha256()
        digest.update(data)
        return digest.hexdigest()

    @staticmethod
    def compute_checksum_for_text(
        content: str,
        *,
        encoding: str = "utf-8",
    ) -> str:
        """Compute a SHA-256 checksum for textual content."""

        return ArtifactHelper.compute_checksum_for_bytes(content.encode(encoding))

    def _format_timestamp(self, timestamp: Optional[datetime]) -> str:
        """Format a timestamp in UTC for use in filenames."""

        ts = timestamp or self._clock()
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        else:
            ts = ts.astimezone(timezone.utc)
        ts = ts.replace(microsecond=0)
        return ts.strftime("%Y%m%dT%H%M%SZ")

    @staticmethod
    def _normalize_parts(parts: Iterable[PathLike]) -> Tuple[str, ...]:
        """Normalize input path parts, removing empties for safe joins."""

        normalized = []
        for part in parts:
            text = str(part).strip()
            if text:
                normalized.append(text)
        return tuple(normalized)

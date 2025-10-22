#!/usr/bin/env python3
"""Unit coverage for the remediation artifact helper utilities."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from src.kaiju_guardians.core.artifacts import ArtifactHelper


def _fixed_time() -> datetime:
    return datetime(2025, 10, 9, 12, 30, 45, tzinfo=timezone.utc)


def test_timestamped_name_uses_utc_clock() -> None:
    helper = ArtifactHelper(base_directory="reports", clock=_fixed_time)

    filename = helper.timestamped_name("service_graph", extension="json")

    assert filename == "service_graph_20251009T123045Z.json"


def test_text_artifact_creation_creates_directories_and_checksum(
    tmp_path: Path,
) -> None:
    helper = ArtifactHelper(base_directory=tmp_path, clock=_fixed_time)
    content = '{"warnings": []}'

    metadata = helper.write_text_artifact(
        "qa",
        "2025-10-09",
        "final",
        filename="warnings.json",
        content=content,
    )

    expected_dir = tmp_path / "qa" / "2025-10-09" / "final"
    assert metadata.path == expected_dir / "warnings.json"
    assert metadata.path.exists()
    assert metadata.path.read_text(encoding="utf-8") == content
    assert metadata.checksum == ArtifactHelper.compute_checksum_for_text(content)
    assert metadata.created_at == _fixed_time()


def test_binary_artifact_records_sha256(tmp_path: Path) -> None:
    helper = ArtifactHelper(base_directory=tmp_path, clock=_fixed_time)
    payload = b"artifact-bytes"

    metadata = helper.write_bytes_artifact(
        "di",
        filename="service_graph.bin",
        data=payload,
    )

    expected_path = tmp_path / "di" / "service_graph.bin"
    assert metadata.path == expected_path
    assert metadata.path.read_bytes() == payload
    assert metadata.checksum == ArtifactHelper.compute_checksum_for_bytes(payload)
    assert metadata.created_at == _fixed_time()


def test_build_artifact_path_without_directory_creation(tmp_path: Path) -> None:
    helper = ArtifactHelper(base_directory=tmp_path, clock=_fixed_time)

    target_path = helper.build_artifact_path(
        "qa",
        "2025-10-09",
        filename="checksums.txt",
        create_dirs=False,
    )

    assert target_path == tmp_path / "qa" / "2025-10-09" / "checksums.txt"
    assert not target_path.exists()

    # Ensure ensure_directory still creates nested structure when invoked.
    created_dir = helper.ensure_directory("qa", "2025-10-09", "final")
    assert created_dir == tmp_path / "qa" / "2025-10-09" / "final"
    assert created_dir.exists()

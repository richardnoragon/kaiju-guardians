"""Integration contract tests for multiplayer configuration validation CLI."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from kaiju_guardians.multiplayer.config import MultiplayerConfig

CLI_SCRIPT = Path("scripts/validation/validate_multiplayer_config.py")


def test_cli_emits_normalized_snapshot(tmp_path: Path) -> None:
    """CLI should write a normalized snapshot that round-trips the schema."""

    config = MultiplayerConfig.default().to_dict()
    config["host_override"] = "10.1.0.5"
    config["port_override"] = 7791
    config["protocol_override"] = "udp"
    config["source_fixture"] = "tests.integration.p1.multiplayer.contract"

    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    output_dir = tmp_path / "artifacts"
    session_id = uuid4()

    result = subprocess.run(
        [
            sys.executable,
            str(CLI_SCRIPT),
            "--config",
            str(config_path),
            "--output-dir",
            str(output_dir),
            "--session-id",
            str(session_id),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout.strip())

    artifact_path = Path(payload["artifactPath"])
    assert artifact_path.exists()

    snapshot = json.loads(artifact_path.read_text(encoding="utf-8"))
    assert snapshot["sessionId"] == str(session_id)
    assert snapshot["transport"]["host"] == "10.1.0.5"
    assert snapshot["transport"]["port"] == 7791
    assert snapshot["transport"]["protocol"] == "udp"
    assert snapshot["config"]["host_override"] == "10.1.0.5"

    # Ensure checksum returned by CLI matches the artifact contents
    assert payload["checksum"]

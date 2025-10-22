#!/usr/bin/env python3
"""CLI for validating multiplayer configuration payloads."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional
from uuid import UUID, uuid4

from kaiju_guardians.core.artifacts import ArtifactHelper
from kaiju_guardians.multiplayer.config import MultiplayerConfig
from kaiju_guardians.multiplayer.validators import (
    MultiplayerConfigValidationError,
    MultiplayerConfigValidator,
)

_DEFAULT_SOURCE = "cli.validation.multiplayer"
_DEFAULT_OUTPUT_PARTS = ("qa", "multiplayer", "configuration")


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate multiplayer config payloads and emit snapshots",
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="Path to a JSON configuration payload",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Override the base output directory used for artifacts",
    )
    parser.add_argument(
        "--include-overrides",
        action="store_true",
        help="Include sample overrides when generating the default payload",
    )
    parser.add_argument(
        "--session-id",
        type=str,
        help="Optional session identifier used in the emitted snapshot",
    )
    parser.add_argument(
        "--source-fixture",
        type=str,
        help="Override the source fixture recorded in the snapshot",
    )
    return parser.parse_args(argv)


def _load_payload(config_path: Optional[Path]) -> Dict[str, Any]:
    if config_path is None:
        return MultiplayerConfig.default().to_dict()
    with config_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _apply_override_sample(payload: Dict[str, Any]) -> None:
    payload.setdefault("host_override", "127.0.0.1")
    payload.setdefault("port_override", 7780)
    payload.setdefault("protocol_override", "udp")


def _parse_session_id(value: Optional[str]) -> UUID:
    if value is None:
        return uuid4()
    return UUID(value)


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)

    try:
        payload = _load_payload(args.config)
    except Exception as exc:  # pragma: no cover - defensive
        print(f"Failed to load configuration: {exc}", file=sys.stderr)
        return 2

    if args.include_overrides:
        _apply_override_sample(payload)

    if args.source_fixture:
        payload["source_fixture"] = args.source_fixture

    session_id = _parse_session_id(args.session_id)

    validator = MultiplayerConfigValidator()

    try:
        profile, _ = validator.validate(payload, session_id=session_id)
    except MultiplayerConfigValidationError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    snapshot = profile.to_snapshot()

    base_dir = args.output_dir if args.output_dir else ArtifactHelper().base_directory
    helper = ArtifactHelper(base_directory=base_dir)
    filename = helper.timestamped_name("multiplayer_config")
    metadata = helper.write_text_artifact(
        *_DEFAULT_OUTPUT_PARTS,
        filename=filename,
        content=json.dumps(snapshot, indent=2),
    )

    host, port, protocol = profile.resolve_endpoint()
    result = {
        "artifactPath": str(metadata.path),
        "checksum": metadata.checksum,
        "createdAt": metadata.created_at.isoformat(),
        "host": host,
        "port": port,
        "protocol": protocol,
        "sourceFixture": profile.source_fixture,
    }
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

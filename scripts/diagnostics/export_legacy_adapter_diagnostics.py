#!/usr/bin/env python3
"""CLI entrypoint for exporting legacy adapter diagnostics artifacts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from kaiju_guardians.core.artifacts import ArtifactHelper
from kaiju_guardians.core.configuration_provider import ConfigurationProvider
from kaiju_guardians.core.dependency_injection.compat import (
    ContainerMode,
    DiagnosticsClient,
    DiagnosticsClientError,
    LegacyServiceRegistryAdapter,
    resolve_container_mode,
)
from kaiju_guardians.core.dependency_injection.master_container import (
    MasterContainer,
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Emit local diagnostics for the legacy DI adapter",
    )
    parser.add_argument(
        "--adapter-id",
        default="legacy-service-adapter",
        help="Identifier recorded in diagnostics metadata",
    )
    parser.add_argument(
        "--reports-dir",
        type=Path,
        help="Optional override for the reports directory",
    )
    parser.add_argument(
        "--emit-remote",
        action="store_true",
        help=("Invoke the internal diagnostics API after generating the artifact"),
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="Override diagnostics API base URL",
    )
    return parser.parse_args(argv)


def build_artifact_helper(base_dir: Path | None) -> ArtifactHelper:
    if base_dir is None:
        return ArtifactHelper()
    return ArtifactHelper(base_directory=base_dir)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    provider = ConfigurationProvider()
    mode = resolve_container_mode(provider)

    if mode is ContainerMode.MASTER:
        print(
            "KJ_DI_CONTAINER_MODE=master detected; adapter diagnostics may be"
            " bypassed",
            file=sys.stderr,
        )

    helper = build_artifact_helper(args.reports_dir)
    container = MasterContainer("legacy_adapter_cli")
    adapter = LegacyServiceRegistryAdapter(
        container=container,
        configuration_provider=provider,
        artifact_helper=helper,
        adapter_id=args.adapter_id,
        enable_diagnostics=True,
        emit_deprecation_warning=False,
    )

    metadata = adapter.emit_diagnostics()
    if metadata is None:
        print("Diagnostics disabled via KJ_DIAG_ENABLE; no artifact emitted.")
    else:
        payload = {
            "artifactPath": str(metadata.path),
            "checksum": metadata.checksum,
            "createdAt": metadata.created_at.isoformat(),
        }
        print(json.dumps(payload, indent=2))

    if args.emit_remote:
        client = (
            DiagnosticsClient(base_url=args.base_url)
            if args.base_url
            else DiagnosticsClient()
        )
        try:
            response = client.trigger_adapter_diagnostics(
                adapter_id=args.adapter_id,
                diagnostics_enabled=metadata is not None,
                include_warnings=True,
            )
        except DiagnosticsClientError as exc:
            print(f"Remote diagnostics failed: {exc}", file=sys.stderr)
            return 2

        remote_payload = {
            "reportPath": response.report_path,
            "warningsCount": response.warnings_count,
            "statusCode": response.status_code,
        }
        print(json.dumps(remote_payload, indent=2))

    return 0


if __name__ == "__main__":
    sys.exit(main())

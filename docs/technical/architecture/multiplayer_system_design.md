# Multiplayer System Design – Configuration Normalization

## Overview

The multiplayer stack exposes reusable configuration objects that hydrate the
network transport, sync controller, session manager, and lobby coordinator. The
remediation effort extends the baseline configuration to support optional
transport overrides while preserving legacy defaults for existing automation
and gameplay flows.

## Transport Overrides

- `host_override`, `port_override`, and `protocol_override` appear on
  `MultiplayerConfig` and default to the legacy host/port/UDP values when not
  supplied.
- `MultiplayerConfig.resolve_host()`, `.resolve_port()`, and `.resolve_protocol()`
  consolidate defaults with overrides for runtime callers.
- `MultiplayerConfigurationProfile` captures the normalized configuration
  alongside a generated `session_id` and the originating `source_fixture`
  metadata required by remediation reporting.

## Schema Validation

- Authoritative schema: `config/multiplayer/multiplayer_config.schema.json`.
- `MultiplayerConfigValidator` loads the schema, normalizes override payloads,
  and returns a `MultiplayerConfigurationProfile` plus runtime-ready payload.
- Validation errors surface actionable messages (e.g., out-of-range ports or
  unsupported protocols) that downstream tooling records in QA reports.

## CLI Workflow

- Command: `python scripts/validation/validate_multiplayer_config.py`.
- Default payload: `MultiplayerConfig.default()` with overrides injected when
  `--include-overrides` is supplied.
- Artifacts: normalized snapshot emitted via `ArtifactHelper` under
  `reports/qa/multiplayer/configuration/` with checksum metadata for auditors.
- Output: JSON payload containing artifact path, checksum, resolved transport
  endpoint, and fixture attribution.

## Test Coverage

- Unit tests validate override resolution, schema acceptance, and rejection
  paths (`tests/unit/p1/multiplayer/test_multiplayer_config__unit__v1.py`).
- Multiplayer manager tests exercise profile inputs and schema-backed dict
  payloads, verifying overrides across async paths
  (`tests/unit/p1/multiplayer/test_multiplayer_multiplayer_manager__unit__v1.py`).
- Integration contract test executes the CLI and asserts snapshot invariants
  (`tests/integration/p1/multiplayer/test_multiplayer_configuration_contract__integration__v1.py`).

# Telemetry Export Guide

Updated: 2025-10-31

This guide explains how UX telemetry moves from runtime collectors to the batch upload endpoint while preserving diagnostics for the 15-minute SLA. Use it when onboarding new QA analysts, validating regression fixes, or triaging telemetry outages.

## Pipeline Overview

1. **SessionTracker** (`src/kaiju_guardians/telemetry/ux/session_tracker.py`) starts sessions, timestamps lifecycle events, and enforces validation (durations, satisfaction bounds).
2. **UXTelemetryCollector** (`src/kaiju_guardians/telemetry/ux/collector.py`) aggregates menu clicks, tutorial completion, accessibility snapshots, and satisfaction prompts.
3. **TelemetryExporter** (`src/kaiju_guardians/telemetry/ux/exporter.py`) writes JSON payloads under `reports/ux/telemetry/session_<uuid>.json`, rotating processed files after uploads succeed.
4. **TelemetryBatchUploader** (`src/kaiju_guardians/telemetry/ux/batch_upload.py`) bundles pending sessions, writes batch manifests in `reports/ux/uploads/`, posts to `/api/v1/ux/sessions`, and schedules retries on failure.
5. **TelemetryErrorRecoveryLogger** (`src/kaiju_guardians/telemetry/ux/error_recovery.py`) records network issues, save corruptions, and throttling signals for after-action review.

Consent snapshots from the beta registry propagate through `SessionTracker.attach_consent_status`, ensuring every exported `UXSessionMetric` carries the `consent_status` payload required for dashboard correlation.

## File Layout

```text
reports/ux/
  telemetry/
    session_<uuid>.json        # Exported sessions awaiting upload
    processed/session_*.json   # Successfully uploaded archives
  uploads/
    batch_<timestamp>_manifest.json  # Manifest per batch run
  logs/
    error_recovery.jsonl       # Structured diagnostics from TelemetryErrorRecoveryLogger
  telemetry/test_run_events.log # Shared pytest event log
```

## Event Reference

- `telemetry_batch_not_due`
- `telemetry_batch_no_sessions`
- `telemetry_batch_upload_started`
- `telemetry_batch_upload_succeeded`
- `telemetry_batch_manifest_written`
- `telemetry_batch_upload_failed`
- `telemetry_batch_backoff_scheduled`
- `session_consent_attached`
- `error_recovery_event` (network/save/throttle contexts)

All automated tests call `record_test_event("telemetry_event", details=...)` or `payload=` variants so you can align test runs with log timestamps stored in `reports/ux/telemetry/test_run_events.log`.

## Operational Playbook

- **Cadence Control**: `TelemetryBatchUploader.seconds_until_next_upload()` returns the remaining delay; tests simulate time via a controlled clock to avoid sleeping.
- **Backoff Policy**: The uploader retries configurable times (`max_retries`) and uses exponential backoff. Failed attempts append to `error_recovery.jsonl` with response codes and reasons.
- **Manifest Auditing**: Each manifest includes session count, status code, attempt totals, and file list. Upload these artifacts with QA bug reports to recreate server behaviour.
- **Manual Flush**: Call `TelemetryExporter.flush_pending()` or run `python -m kaiju_guardians.telemetry.ux.batch_upload` to force an immediate attempt when investigating dashboard delays.

## Test Coverage

| Scope       | File                                                                    | Focus                                                       |
| ----------- | ----------------------------------------------------------------------- | ----------------------------------------------------------- |
| Unit        | `tests/unit/telemetry/ux/test_batch_upload__unit__v1.py`                | Interval gating, manifest creation, retry behaviour         |
| Integration | `tests/integration/ux/test_telemetry_export__integration__v1.py`        | Collector-to-uploader pipeline with manifest validation     |
| Integration | `tests/integration/ux/test_error_recovery__integration__v1.py`          | Network failures, error recovery logging, throttling events |
| Contract    | `tests/integration/contracts/test_ux_api_contracts__integration__v1.py` | Confirms `/api/v1/ux/sessions` contract alignment           |

Run the suite with:

```powershell
venv\Scripts\python.exe -m pytest tests/unit/telemetry/ux/test_batch_upload__unit__v1.py
venv\Scripts\python.exe -m pytest tests/integration/ux/test_telemetry_export__integration__v1.py
venv\Scripts\python.exe -m pytest tests/integration/ux/test_error_recovery__integration__v1.py
```

## Troubleshooting Checklist

1. Verify new session JSON files appear under `reports/ux/telemetry/` after gameplay flows (use Step 1 quickstart tests).
2. Confirm manifests are generated per batch run and archived JSON files move into `processed/`.
3. Inspect `error_recovery.jsonl` for recent entries when uploads fail; cross-reference event names to identify network vs. corruption issues.
4. Reproduce suspected bugs with the integration suite above to capture consistent event logs and artifacts for developers.

Keep this guide synchronized with Step 3 of the quickstart and update the task tracker (T113–T120) when behaviour changes.

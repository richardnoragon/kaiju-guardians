# Feedback System Architecture

Updated: 2025-10-31

The feedback collection stack delivers structured UX reports from the in-game menu to the analytics dashboard while preserving local recovery artifacts for QA triage. The workflow spans UI capture, queue management, persistence, upload retries, and dashboard confirmation.

## Components and Responsibilities

- **Feedback Menu (`src/kaiju_guardians/ui/menus/feedback_menu.py`)** – Collects tester input, category, severity, attachments, and optional screenshots. Emits `ui_feedback_*` events for run-time diagnostics.
- **FeedbackService (`src/kaiju_guardians/qa/feedback/feedback_service.py`)** – Owns the enqueue queue, duplicate detection, throttling, persistence to `reports/ux/feedback/queue.json`, and event history (`feedback_service_*`).
- **ScreenshotCapture (`src/kaiju_guardians/qa/feedback/screenshot_capture.py`)** – Produces redacted PNGs and manifests attachment metadata with consent-aware logging.
- **SyncClient (`src/kaiju_guardians/qa/feedback/sync_client.py`)** – Posts submissions to `/api/v1/feedback` with exponential backoff, raising `FeedbackSyncError` on non-retryable failures.
- **Dashboard Portal (`src/kaiju_guardians/beta/portal_client.py`)** – (Phase 6) Confirms submissions reach the QA portal alongside consent state.

## Data Flow Lifecycle

1. Feedback menu instantiates `FeedbackSubmission` dataclasses and delegates to `FeedbackService.enqueue_submission`.
2. Service deduplicates by `feedback_id`, merges attachments, and flushes updated queue snapshots to disk.
3. Periodic sync (manual trigger or background task) pulls pending records, posts them via `FeedbackSyncClient`, and marks successful records `RESOLVED`.
4. Error conditions (throttling, duplicate detection, network failures) raise structured events and append to `reports/ux/feedback/error_recovery.jsonl` via `TelemetryErrorRecoveryLogger`.
5. Downstream analytics portal ingests 202 responses; local manifest retention ensures replay on transient failures.

## Storage Layout

```text
reports/ux/
  feedback/
    queue.json              # Active queue persisted by FeedbackService
    archive/                # Historical submissions rotated by retention policy
    screenshots/            # Redacted captures linked from submissions
  uploads/
    feedback_manifest_*.json # Batch metadata per sync attempt
  telemetry/test_run_events.log # Shared structured event log (pytest fixture)
```

## Event Instrumentation

All components surface structured breadcrumbs through either the shared pytest fixture (`record_test_event`) or their internal event histories. Key event names include:

- `feedback_service_initialized`
- `feedback_submission_enqueued`
- `feedback_duplicate_detected`
- `feedback_submission_sync_succeeded`
- `feedback_submission_status_updated`
- `feedback_service_restored`
- `feedback_sync_attempt`
- `feedback_sync_retry_scheduled`
- `feedback_sync_failed`
- `error_recovery_event` payloads for throttling and corruption diagnostics

When debugging QA runs, cross-reference these events in `reports/ux/telemetry/test_run_events.log` with local timestamps. Tests in this feature group inject `payload=` dictionaries to keep the log JSON serializable.

## Testing Matrix

| Scope             | File                                                                    | Focus                                                        |
| ----------------- | ----------------------------------------------------------------------- | ------------------------------------------------------------ |
| Unit              | `tests/unit/qa/feedback/test_feedback_service__unit__v1.py`             | Queue behaviour, duplicate merges, persistence restore       |
| Integration       | `tests/integration/ux/test_feedback_submission__integration__v1.py`     | End-to-end submission through sync client with event logging |
| Contract          | `tests/integration/contracts/test_ux_api_contracts__integration__v1.py` | OpenAPI path coverage and payload constraints                |
| UX Batch Coupling | `tests/integration/ux/test_error_recovery__integration__v1.py`          | Error recovery logging for feedback throttle scenarios       |

Execute the suite with:

```powershell
venv\Scripts\python.exe -m pytest tests/unit/qa/feedback/test_feedback_service__unit__v1.py
venv\Scripts\python.exe -m pytest tests/integration/ux/test_feedback_submission__integration__v1.py
venv\Scripts\python.exe -m pytest tests/integration/contracts/test_ux_api_contracts__integration__v1.py
```

## Operational Guidance

- **Throttling**: When queue size exceeds the configured threshold (`max_persisted_records`), `TelemetryErrorRecoveryLogger.log_feedback_throttled` emits a throttling event. Review the log before increasing limits.
- **Restoration**: On startup, `FeedbackService` restores from disk and emits `feedback_service_restored`. If restoration fails, inspect `queue.json` for malformed records before manual edits.
- **Duplicate Attachments**: Attachments deduplicate by path. Retain unique filenames per submission to avoid merge collisions.
- **Sync Failures**: Diagnostic events capture response codes and retry windows. Combine with HTTP traces (enable with `KAJU_FEEDBACK_DEBUG=1`) when engaging backend teams.

## Dashboard Verification Checklist

1. Submit sample reports across severity levels and ensure `queue.json` clears after sync.
2. Confirm 202 responses in the event log and manifests under `reports/ux/uploads/`.
3. Validate the analytics portal shows the new entries with correct category, severity, and satisfaction metrics within 15 minutes.
4. Archive logs (`queue.json`, `error_recovery.jsonl`, manifest JSON) for retrospective QA reports.

Document updates in `specs/002-ux-beta-readiness/quickstart.md` Step 3 and the task tracker (T112–T120) whenever workflow changes occur.

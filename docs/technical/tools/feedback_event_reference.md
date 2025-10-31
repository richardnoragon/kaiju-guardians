# Feedback Event Reference

This reference captures the troubleshooting events emitted by the feedback data, UI, and service layers completed for tasks T100-T106. Keep this updated as additional flows are wired so automated logs remain easy to interpret.

## Menu Events

| Event name                          | Trigger                                            | Details payload               |
| ----------------------------------- | -------------------------------------------------- | ----------------------------- |
| `feedback_menu_initialized`         | Menu constructed and panel assets created.         | `category`, `severity`        |
| `feedback_menu_shown`               | Menu visibility toggled to `True`.                 | _None_                        |
| `feedback_menu_hidden`              | Menu visibility toggled to `False`.                | _None_                        |
| `feedback_menu_reset`               | `reset_form` clears the UI and state.              | _None_                        |
| `feedback_category_selected`        | Category dropdown set.                             | `category`                    |
| `feedback_severity_selected`        | Severity dropdown set.                             | `severity`                    |
| `feedback_description_changed`      | Summary text edited.                               | `length` (character count)    |
| `feedback_attachment_limit_reached` | Screenshot button pressed when at max attachments. | `limit`                       |
| `feedback_screenshot_failed`        | Placeholder capture raised an exception.           | `error`                       |
| `feedback_screenshot_attached`      | Screenshot capture succeeded.                      | `path`, `count`               |
| `feedback_submission_built`         | `build_submission` validated payload.              | Serialized submission payload |

## Screenshot Capture Events

| Event name                     | Trigger                                          | Details payload                                               |
| ------------------------------ | ------------------------------------------------ | ------------------------------------------------------------- |
| `feedback_screenshot_captured` | Screenshot capture produced a redacted asset.    | `path`, `tester_id`, `session_id`, `reference_id`, `redacted` |
| `feedback_screenshot_blocked`  | Capture skipped because consent was unavailable. | `tester_id`, `session_id`                                     |

## Service Events

| Event name                             | Trigger                                         | Details payload                                                    |
| -------------------------------------- | ----------------------------------------------- | ------------------------------------------------------------------ |
| `feedback_service_initialized`         | Service created and storage configured.         | `storage_dir`, `max_persisted_records`, `persist_throttle_seconds` |
| `feedback_service_restored`            | Existing queue restored from disk.              | `record_count`, `queue_length`                                     |
| `feedback_restore_failed`              | Queue restore hit JSON decode errors.           | `error`                                                            |
| `feedback_restore_record_skipped`      | Individual record failed validation on restore. | `error`, `payload`                                                 |
| `feedback_submission_enqueued`         | New submission queued.                          | `feedback_id`, `tester_id`, `category`, `severity`                 |
| `feedback_submission_consent_attached` | Consent payload attached before queueing.       | `feedback_id`, `tester_id`                                         |
| `feedback_duplicate_detected`          | Submission matched an existing `feedback_id`.   | `feedback_id`                                                      |
| `feedback_submission_dequeued`         | Pending submission surfaced for sync.           | `feedback_id`                                                      |
| `feedback_submission_status_updated`   | Status updated after sync or manual action.     | `feedback_id`, `status`, `synced_at`, `error`                      |
| `feedback_submission_sync_succeeded`   | Sync attempt succeeded.                         | `feedback_id`, `attempt`, `status_code`                            |
| `feedback_submission_sync_failed`      | Sync attempt failed.                            | `feedback_id`, `attempt`, `status_code`, `error`                   |
| `feedback_queue_persisted`             | Queue snapshot flushed to disk.                 | `record_count`, `force`, `path`                                    |
| `feedback_archive_trimmed`             | Old archive entries removed.                    | `removed`                                                          |
| `feedback_submission_removed`          | Submission deleted from the queue.              | `feedback_id`                                                      |

## Sync Client Events

| Event name                         | Trigger                                      | Details payload                                                 |
| ---------------------------------- | -------------------------------------------- | --------------------------------------------------------------- |
| `feedback_sync_client_initialized` | Sync client constructed.                     | `base_url`, `max_retries`, `backoff_seconds`, `timeout_seconds` |
| `feedback_sync_attempt_started`    | Sync attempt begins.                         | `feedback_id`, `attempt`                                        |
| `feedback_sync_attempt_succeeded`  | Server returned a 2xx response.              | `feedback_id`, `attempt`, `status_code`                         |
| `feedback_sync_attempt_failed`     | Attempt failed or non-2xx response.          | `feedback_id`, `attempt`, `status_code`, `error`, `will_retry`  |
| `feedback_sync_backoff_scheduled`  | Exponential backoff introduced before retry. | `feedback_id`, `attempt`, `delay_seconds`                       |
| `feedback_sync_client_closed`      | Client session closed by service shutdown.   | _None_                                                          |

## Telemetry Batch Uploader Events

| Event name                             | Trigger                                                     | Details payload                                                |
| -------------------------------------- | ----------------------------------------------------------- | -------------------------------------------------------------- |
| `telemetry_batch_uploader_initialized` | Uploader constructed and directories prepared.              | `endpoint`, `batch_interval_seconds`, `max_sessions_per_batch` |
| `telemetry_batch_not_due`              | Upload skipped because the cadence window has not elapsed.  | `seconds_remaining`                                            |
| `telemetry_batch_no_sessions`          | No session exports detected during a run.                   | _None_                                                         |
| `telemetry_batch_no_valid_sessions`    | All selected sessions failed validation.                    | `selected`                                                     |
| `telemetry_batch_session_skipped`      | Individual export skipped due to JSON or validation errors. | `path`, `error`                                                |
| `telemetry_batch_empty`                | Batch file creation aborted because no sessions were valid. | _None_                                                         |
| `telemetry_batch_file_created`         | JSONL batch written to disk.                                | `path`, `session_count`                                        |
| `telemetry_batch_upload_started`       | HTTP upload attempt initiated.                              | `path`, `attempt`, `session_count`                             |
| `telemetry_batch_upload_succeeded`     | Upload returned a 2xx response.                             | `status_code`, `attempt`                                       |
| `telemetry_batch_upload_failed`        | Upload failed or returned a non-success status.             | `status_code`, `attempt`, `error`, `will_retry`                |
| `telemetry_batch_backoff_scheduled`    | Exponential backoff delay scheduled before retrying upload. | `attempt`, `delay_seconds`, `error_type`                       |
| `telemetry_batch_manifest_written`     | Post-upload manifest stored alongside the batch artifact.   | `manifest_path`, `status_code`                                 |

## Telemetry Error Recovery Events

| Event name                     | Trigger                                            | Details payload                                |
| ------------------------------ | -------------------------------------------------- | ---------------------------------------------- |
| `telemetry_network_failure`    | Network incident recorded through retry/backoff.   | `endpoint`, `attempts`, `status_code`, `error` |
| `telemetry_save_corruption`    | Save-state corruption encountered during recovery. | `file_path`, `action`                          |
| `telemetry_feedback_throttled` | Feedback queue throttling detected.                | `queue_size`                                   |
| _custom name via `log_custom`_ | Custom error recovery logged by callers.           | `error_type`, `details` as provided            |

All error recovery entries include `recovered` and `recovery_duration_ms` fields plus UTC timestamps via `ErrorRecoveryDiagnostic`.

## Crash Reporter Events

| Event name                      | Trigger                                                    | Details payload              |
| ------------------------------- | ---------------------------------------------------------- | ---------------------------- |
| `crash_reporter_initialized`    | Reporter instantiated and output directory prepared.       | `output_dir`, `history_size` |
| `crash_report_action_recorded`  | User action appended to the crash history buffer.          | `action`                     |
| `crash_report_captured`         | Crash report written to disk after capturing an exception. | `report_id`, `path`          |
| `crash_reporter_hook_installed` | Global `sys.excepthook` replacement successfully applied.  | _None_                       |

Crash report payloads include the most recent 10 user actions, sanitized stack traces, and any caller-provided `context` metadata.

## Satisfaction Prompt HUD Events

| Event name                              | Trigger                                                             | Details payload                     |
| --------------------------------------- | ------------------------------------------------------------------- | ----------------------------------- |
| `satisfaction_prompt_shown`             | Prompt displayed after tutorial or level completion.                | `prompt_id`, `auto_dismiss_seconds` |
| `satisfaction_prompt_dismissed`         | Prompt hidden without a rating (timeout, dismiss, or remind later). | `prompt_id`, `reason`               |
| `satisfaction_prompt_rating_selected`   | Tester clicked a rating button.                                     | `prompt_id`, `rating`               |
| `satisfaction_prompt_response_recorded` | Rating persisted and callbacks invoked.                             | `prompt_id`, `response_value`       |

The HUD records all events with UTC timestamps and exposes `get_event_history()` for integration tests and debugging tools.

All timestamps are recorded in UTC via `datetime.now(timezone.utc)` so the events can be correlated with telemetry exports and troubleshooting logs.

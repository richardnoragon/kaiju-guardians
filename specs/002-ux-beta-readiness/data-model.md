# Data Model – UX/UI Beta Testing Readiness

## UXSessionMetric

Purpose: Capture per-session UX telemetry needed for FR-001, SC-001, and SC-002 while preserving anonymized linkage to testers and settings state.

| Field                       | Type                     | Constraints / Notes                                                |
| --------------------------- | ------------------------ | ------------------------------------------------------------------ |
| session_id                  | UUID                     | Generated on session start; unique per gameplay run                |
| tester_id                   | UUID                     | Foreign key to `BetaTesterRecord.tester_id` (anonymized GUID)      |
| start_timestamp             | datetime                 | UTC; used for export batching and SLA checks                       |
| duration_seconds            | int                      | Total session duration; must be ≥ tutorial completion time         |
| tutorial_completion_time_ms | int                      | Required to validate ≤30 second onboarding target                  |
| menu_navigation_clicks      | int                      | Total clicks to reach key features; supports FR-001                |
| error_recovery_events       | list[ErrorRecoveryEvent] | Structured records capturing type + duration                       |
| accessibility_profile_id    | UUID                     | References `AccessibilityProfile.profile_id` active during session |
| satisfaction_rating         | Optional[int]            | 1–5 scale; null until feedback submitted                           |
| export_path                 | str                      | Relative path within `reports/ux/telemetry/` for audit             |
| system_snapshot             | dict                     | Hardware + input metadata; redacted for privacy                    |

Relationships:

- `UXSessionMetric.accessibility_profile_id` → `AccessibilityProfile.profile_id`
- `UXSessionMetric.tester_id` → `BetaTesterRecord.tester_id`
- Aggregated nightly for analytics dashboard (link to feedback records by composite key `session_id`)

## AccessibilityProfile

Purpose: Store the active accessibility configuration for a tester, enabling audit of WCAG compliance coverage and runtime toggles.

| Field                  | Type                                                              | Constraints / Notes                              |
| ---------------------- | ----------------------------------------------------------------- | ------------------------------------------------ |
| profile_id             | UUID                                                              | Unique, immutable identifier                     |
| tester_id              | UUID                                                              | Foreign key to `BetaTesterRecord.tester_id`      |
| colorblind_mode        | Enum('off','protanopia','deuteranopia','tritanopia','monochrome') | Default `off`; drives shader selection           |
| text_scale             | Enum(100, 125, 150, 200)                                          | Percent scaling; validated against layout checks |
| high_contrast_enabled  | bool                                                              | Toggles `ui/themes/high_contrast_theme.py`       |
| motion_reduction_level | Enum('off','reduced','minimal')                                   | Mapped to rendering/motion module                |
| input_modality         | Enum('keyboard','controller','mixed')                             | Supports controller prompt switching             |
| last_updated           | datetime                                                          | ISO 8601; must be ≥ consent timestamp            |

Relationships:

- One-to-many from `BetaTesterRecord`; testers can maintain historical profiles (retain last N changes for audits)
- Snapshot referenced by telemetry exports and feedback submissions

## FeedbackSubmission

Purpose: Persist structured feedback packets required by FR-006 with traceability to sessions, telemetry, and export cadence.

| Field                  | Type                                                                | Constraints / Notes                                    |
| ---------------------- | ------------------------------------------------------------------- | ------------------------------------------------------ |
| feedback_id            | UUID                                                                | Primary key                                            |
| session_id             | UUID                                                                | Optional link if submitted immediately after play      |
| tester_id              | UUID                                                                | References `BetaTesterRecord`; required for throttling |
| category               | Enum('bug','ux_ui','accessibility','feature_request')               | Drives routing to triage boards                        |
| description            | str                                                                 | 500-character limit; sanitized for HTML                |
| satisfaction_rating    | Optional[int]                                                       | Mirror of in-game quick rating (1–5)                   |
| attachments            | list[str]                                                           | Relative paths to screenshot/video artifacts           |
| status                 | Enum('new','triaged','in_progress','resolved','duplicate','closed') | Managed by analytics dashboard                         |
| submitted_at           | datetime                                                            | UTC                                                    |
| synced_to_dashboard_at | Optional[datetime]                                                  | Must be ≤ 15 minutes delta per FR-006                  |

Relationships:

- Links to `UXSessionMetric` via `session_id`
- Aggregated for analytics portal (SC-005); duplicates tracked via `status='duplicate'`

## BetaTesterRecord

Purpose: Maintain consent, demographics, and enrollment data for beta cohort in compliance with FR-009 and success criteria.

| Field                           | Type                                                               | Constraints / Notes                              |
| ------------------------------- | ------------------------------------------------------------------ | ------------------------------------------------ |
| tester_id                       | UUID                                                               | Primary key (anonymized)                         |
| enrollment_status               | Enum('invited','pending_consent','active','suspended','withdrawn') | Drives portal gating                             |
| age_band                        | Enum('under_13','13_15','16_plus')                                 | Determine COPPA workflow                         |
| region                          | Enum('na','eu','asia','latam','oceania','other')                   | Localization targeting                           |
| accessibility_needs             | list[str]                                                          | Free-form tags sourced from signup               |
| guardian_verification_status    | Enum('not_required','pending','verified','rejected')               | Compliance indicator                             |
| guardian_verification_timestamp | Optional[datetime]                                                 | Required when status `verified`                  |
| consent_artifact_path           | Optional[str]                                                      | Secure reference to consent proof                |
| participation_milestones        | dict[str, datetime]                                                | Tracks tutorial completion, first feedback, etc. |

Relationships:

- One-to-many to `AccessibilityProfile`, `UXSessionMetric`, and `FeedbackSubmission`
- Synced with beta portal to expose feedback history and onboarding materials; consent artifacts are hashed JSON payloads stored at `reports/ux/uploads/coppa/guardian_consents/` (timestamps in UTC).

## SettingsProfile

Purpose: Persist player-configurable settings for FR-005 with resilience against corruption.

| Field         | Type     | Constraints / Notes                                          |
| ------------- | -------- | ------------------------------------------------------------ |
| profile_id    | UUID     | Primary key (per local device)                               |
| video         | dict     | Resolution, fullscreen, vsync, quality preset                |
| audio         | dict     | Master/music/sfx/voice volumes, device IDs                   |
| accessibility | dict     | Mirrors subset of `AccessibilityProfile` for local overrides |
| controls      | dict     | Key bindings, sensitivity, dead zones                        |
| gameplay      | dict     | Difficulty, tutorial toggles, co-op preferences              |
| checksum      | str      | Hash used for corruption detection                           |
| updated_at    | datetime | Local timezone; used for backup rotation                     |

Relationships:

- Backed up to `saves/settings/user_settings.backup.json`
- Syncs relevant fields into `AccessibilityProfile` when exporting telemetry

## ErrorRecoveryEvent (Embedded Value Object)

Purpose: Describe resilience incidents tied to FR-001 metrics and edge cases.

| Field                | Type                                                                          | Constraints / Notes                                               |
| -------------------- | ----------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| error_type           | Enum('network','save_corrupt','settings_restore','feedback_throttle','other') | Enumerated for reporting                                          |
| occurred_at          | datetime                                                                      | Timestamp relative to session start                               |
| recovery_duration_ms | int                                                                           | Duration until resolution                                         |
| recovered            | bool                                                                          | Should be true for successful recovery; false triggers escalation |

Usage:

- Nested inside `UXSessionMetric.error_recovery_events`
- Exports to telemetry artifacts for offline replay validation

## Contracts Between Entities

- `BetaTesterRecord` is the root aggregate for tester-specific data; all externally facing APIs reference tester IDs.
- `AccessibilityProfile` changes trigger events that propagate to `SettingsProfile` and `UXSessionMetric` snapshots.
- `FeedbackSubmission` optionally links to `UXSessionMetric` via `session_id`; absence indicates portal-only feedback.
- `SettingsProfile` updates emit `settings.updated` events consumed by telemetry collectors and persistence services.

## State Transitions Summary

- `BetaTesterRecord.enrollment_status`: `invited` → `pending_consent` → `active` (primary path), `pending_consent` → `suspended` (if guardian rejects), any state → `withdrawn` upon tester request.
- `FeedbackSubmission.status`: `new` → `triaged` → `in_progress` → `resolved` (happy path) with detours to `duplicate` or `closed`.
- `AccessibilityProfile` retains immutable snapshots; updates append new records rather than mutating history to guarantee audit fidelity.

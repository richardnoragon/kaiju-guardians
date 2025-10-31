# Quickstart – UX/UI Beta Testing Readiness

## Overview

This guide accelerates implementation of the UX/UI beta readiness feature by covering environment setup, telemetry instrumentation, accessibility verification, and contract testing required for FR-001 through FR-009.

## Prerequisites

- Python 3.10 or 3.11 (matching project toolchain)
- Virtual environment with `pip install -r requirements-dev.txt`
- Access to beta analytics staging credentials (`X-Kaiju-Api-Key`)
- Git branch `002-ux-beta-readiness` checked out

## Step 0 - Daily Setup and Automation

1. Activate the virtual environment (run once per shell):

   ```powershell
   & venv\Scripts\Activate.ps1
   ```

2. Refresh dependencies when requirements change:

   ```powershell
   pip install -r requirements-dev.txt
   ```

3. Regenerate the UX beta checklist before starting task work so feature directories and docs remain in sync:

   ```powershell
   python -m scripts.ux.update_ux_checklist
   ```

   The automation now captures `.specify` prerequisite output, writes the JSON payload to `checklists/raw/check_prerequisites.json`, and refreshes `checklists/ux_beta.md` with FEATURE_DIR, AVAILABLE_DOCS, Python runtime details, and a trimmed dependency snapshot. Use the `make update-ux-checklist` alias or the **Update UX Checklist** VS Code task when you prefer a single-click workflow.

4. Bootstrap UX beta configuration assets when creating a fresh workspace or after schema revisions:

   ```powershell
   python -m scripts.setup.create_directories
   python -m scripts.ux.bootstrap_beta_profile  # writes config/test_profiles/ux_beta.yaml
   ```

   Configuration templates now live under `config/game/ux_beta_settings.yaml`, `config/build/ux_beta*.toml`, and `config/test_profiles/ux_beta.template.yaml`. After editing any of these files or the bootstrap script, rerun `python -m scripts.ux.bootstrap_beta_profile --force` to refresh the generated profile and execute `python -m pytest tests/unit/config/test_ux_beta_profile__unit__v1.py` to confirm timestamp and accessibility values remain string-typed. Keep the template aligned with future telemetry and packaging tasks (T020–T031, T194+).

5. Run the marker-scoped test suites locally before pushing. The pytest markers `integration`, `visual`, and `performance` mirror the scheduled CI workflow (`.github/workflows/ux_verification.yml`) and emit structured events to `reports/ux/telemetry/test_run_events.log` for troubleshooting:

   ```powershell
   python -m pytest tests/integration -m integration
   $Env:SDL_VIDEODRIVER = "dummy"
   python -m pytest tests/visual -m visual
   Remove-Item Env:SDL_VIDEODRIVER
   python -m pytest tests/performance -m performance
   ```

   Pytest now records session lifecycle events and per-test outcomes in the shared log; include the latest log when triaging failures or comparing CI runs. Scoping the commands to their suite directories bypasses import collisions introduced by pytest 8’s importlib loader. Follow up with any focused commands that apply to your change set:

   ```powershell
   python -m pytest tests/unit tests/integration -m "not slow"
   python -m pytest --cov=src/kaiju_guardians --cov-report=html
   python -m scripts.validation.validate_openapi specs/002-ux-beta-readiness/contracts/openapi.yaml
   python -m pytest tests/unit/p0/beta/test_beta_enrollment_service__unit__v1.py -q
   python -m pytest tests/integration/beta/test_consent_pipeline__integration__v1.py -q
   ```

   CI executes the full marker suites nightly and on mainline merges; keep local runs focused on changed areas to preserve cycle time while still capturing the event log for diagnostics.

## Step 1 - Beta Profile Launch and Telemetry Validation

1. Launch the build with the UX beta profile to exercise onboarding flows:

   ```powershell
   python -m kaiju_guardians --profile ux_beta
   ```

2. While the build is running, execute the automated UX harness to replay the main menu, settings, and tutorial flows under the same profile:

   ```powershell
   python -m pytest tests/integration/ux/test_menu_navigation__integration__v1.py \
                    tests/integration/ux/test_settings_persistence__integration__v1.py \
                    tests/integration/ux/test_tutorial_telemetry__integration__v1.py
   ```

   Each test pipes detailed breadcrumbs into `reports/ux/telemetry/test_run_events.log` via `record_test_event`. Cross-check this log while reproducing issues so manual and automated runs share a single troubleshooting timeline.

3. Complete the FTUE flow manually and verify that new `reports/ux/telemetry/session_*.json` artifacts include session metadata, tutorial completion timestamps, settings change snapshots, and `menu_transitions` entries for every navigation path.

4. Toggle the debug overlay (`F9`) to validate FPS and input latency probes, then navigate menus (story, arcade, settings, tutorial) to ensure telemetry events fire for each transition. Inspect the latest JSON export and the shared event log to confirm the probe toggles (`debug_overlay`) and menu transitions were captured.

5. Validate the launch time budget by running the performance check:

   ```powershell
   python -m pytest tests/performance/p0/ux/test_onboarding_performance__performance__v1.py -q
   ```

   The test asserts that `GameModeRuntime.launch_story_mode()` reaches gameplay in under 30 seconds and records the measured duration in the shared event log for auditability.

6. Review telemetry exporter logs for batch intervals, confirm that `SessionTracker` associates satisfaction prompts with tutorial completion, and document notable findings or anomalies in `reports/ux/telemetry/release_readiness.md` ahead of sign-off reviews.

## Step 2 - Accessibility Verification Workflow

1. From the settings menu, exercise colorblind modes, text scaling (100%, 125%, 150%, 200%), motion reduction, and input modality toggles. Confirm real-time persistence through `SettingsManager` and instant preview/undo behavior.

2. Capture updated baselines and run the visual regression suites across target resolutions:

   ```powershell
   $Env:SDL_VIDEODRIVER = "dummy"
   python -m pytest tests/visual -m visual
   Remove-Item Env:SDL_VIDEODRIVER
   ```

   The run regenerates baselines in each test directory (`tests/visual/test_resolution_layouts__visual__v1/`, `tests/visual/test_text_scaling__visual__v1/`, `tests/visual/test_accessibility_modes__visual__v1/`). You can also call `python -m scripts.visual.capture_visual_baselines` when you only need to refresh the PNGs without executing the full suite.

   The following tests capture frames and write per-scenario events (`resolution_visual_frame_captured`, `text_scaling_visual_frame_captured`, `accessibility_mode_visual_frame_captured`) to `reports/ux/telemetry/test_run_events.log` for troubleshooting:

   - `tests/visual/test_resolution_layouts__visual__v1.py`
   - `tests/visual/test_text_scaling__visual__v1.py`
   - `tests/visual/test_accessibility_modes__visual__v1.py`

3. Validate runtime toggles and contrast automation:

   ```powershell
   python -m pytest tests/integration/ux/test_accessibility_runtime_toggles__integration__v1.py -q
   python -m scripts.validation.validate_wcag_contrast --theme high-contrast
   ```

4. Execute related unit coverage when accessibility models or services change:

   ```powershell
   python -m pytest tests/unit/rendering/accessibility tests/unit/ui -k "text_scaling or accessibility"
   ```

5. Record accessibility verification outcomes, including WCAG AA contrast checks and responsive layout notes, in the technical documentation set (`docs/technical/accessibility/*`, `docs/technical/ui/responsive_layout_guide.md`).

## Step 3 - Feedback and Dashboard Workflow

1. Run the automated regression bundle before manual verification. These commands capture structured events in `reports/ux/telemetry/test_run_events.log` and surface any contract drift early:

   ```powershell
   venv\Scripts\python.exe -m pytest tests/unit/qa/feedback/test_feedback_service__unit__v1.py
   venv\Scripts\python.exe -m pytest tests/unit/telemetry/ux/test_batch_upload__unit__v1.py
   venv\Scripts\python.exe -m pytest tests/integration/ux/test_feedback_submission__integration__v1.py
   venv\Scripts\python.exe -m pytest tests/integration/ux/test_telemetry_export__integration__v1.py
   venv\Scripts\python.exe -m pytest tests/integration/ux/test_error_recovery__integration__v1.py
   venv\Scripts\python.exe -m pytest tests/integration/contracts/test_ux_api_contracts__integration__v1.py
   ```

   Inspect the appended JSON entries to confirm `feedback_service_event`, `telemetry_batch_upload_*`, and `error_recovery_event` payloads were captured for the run.

2. Exercise the in-game feedback menu to submit reports covering multiple categories and severity levels. Attach at least one screenshot to validate duplicate attachment merging. After submission, verify:

   - `reports/ux/feedback/queue.json` contains the pending entry.
   - `reports/ux/feedback/screenshots/` stores the new asset.
   - `feedback_service_*` events appear in the shared log.

3. Trigger an upload cycle to satisfy the 15-minute telemetry SLA:

   ```powershell
   python -m kaiju_guardians.telemetry.ux.batch_upload --endpoint https://staging.beta.kaijuguardians.com/api/v1/ux/sessions
   ```

   Confirm a `batch_<timestamp>_manifest.json` file under `reports/ux/uploads/` and that processed sessions move into `reports/ux/telemetry/processed/`.

4. Review diagnostics for anomalies:

   - `reports/ux/logs/error_recovery.jsonl` for network or throttling entries.
   - `reports/ux/feedback/error_recovery.jsonl` (emitted via `TelemetryErrorRecoveryLogger.log_feedback_*`).
   - Event names in the shared log to correlate retries or throttles with timestamps.

5. Validate dashboard ingress: confirm the staging analytics portal shows the submitted sessions and feedback records within 15 minutes, including satisfaction rating metadata. Capture screenshots or export CSV evidence for QA archives.

6. Document outcomes and any deviations:

   - Update `docs/technical/tools/feedback_system_architecture.md` with architectural changes or new edge cases.
   - Append telemetry findings, manifest paths, and troubleshooting notes to `docs/technical/tools/telemetry_export_guide.md`.
   - Record unresolved issues in the QA tracker and reference the relevant event log entries.

## Documentation Checklist

- Update the design system reference (`docs/design/ui/design_system_v1.md`) with final components.
- Record responsive layout notes in `docs/technical/ui/responsive_layout_guide.md`.
- Append accessibility implementation details to `docs/technical/accessibility/colorblind_support.md` and `docs/technical/accessibility/motion_reduction_guide.md`.
- Publish telemetry and feedback integration notes in `docs/technical/tools/feedback_system_architecture.md`.
- Log changes and decisions in `docs/next_steps_2025_10_22.md` and roadmap trackers.

## Sign-off Criteria

- UX telemetry exports validated against baselines (`reports/ux/baselines/*`).
- Accessibility toggles verified at 100%, 150%, and 200% scaling with WCAG AA contrast checks recorded.
- Co-op host/drop-in/out acceptance tests pass using the seeded beta profile.
- Feedback submissions reach the dashboard in 15 minutes or less with satisfaction metrics captured.
- Beta portal displays tester consent status and feedback history without data mismatches.

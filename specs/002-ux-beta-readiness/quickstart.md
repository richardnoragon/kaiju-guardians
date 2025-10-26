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
   python scripts/ux/update_ux_checklist.py
   ```

   The automation now captures `.specify` prerequisite output, writes the JSON payload to `checklists/raw/check_prerequisites.json`, and refreshes `checklists/ux_beta.md` with FEATURE_DIR, AVAILABLE_DOCS, Python runtime details, and a trimmed dependency snapshot. Use the `make update-ux-checklist` alias or the **Update UX Checklist** VS Code task when you prefer a single-click workflow.

4. Bootstrap UX beta configuration assets when creating a fresh workspace or after schema revisions:

   ```powershell
   python scripts/setup/create_directories.py
   python scripts/ux/bootstrap_beta_profile.py  # writes config/test_profiles/ux_beta.yaml
   ```

   Configuration templates now live under `config/game/ux_beta_settings.yaml`, `config/build/ux_beta*.toml`, and `config/test_profiles/ux_beta.template.yaml`. After editing any of these files or the bootstrap script, rerun `python scripts/ux/bootstrap_beta_profile.py --force` to refresh the generated profile and execute `python -m pytest tests/unit/config/test_ux_beta_profile__unit__v1.py` to confirm timestamp and accessibility values remain string-typed. Keep the template aligned with future telemetry and packaging tasks (T020–T031, T194+).

5. Run targeted test suites locally using the new markers before pushing changes, and reference the scheduled CI jobs (`ux_verification.yml`) for visual/performance coverage. Include the consent flow regressions to confirm hashed evidence remains stable:

   ```powershell
   python -m pytest tests/unit tests/integration -m "not slow"
   python -m pytest tests/visual --image-regression
   python -m pytest --cov=src/kaiju_guardians --cov-report=html
   python scripts/validation/validate_openapi.py specs/002-ux-beta-readiness/contracts/openapi.yaml
   python -m pytest tests/unit/p0/beta/test_beta_enrollment_service__unit__v1.py -q
   python -m pytest tests/integration/beta/test_consent_pipeline__integration__v1.py -q
   ```

   CI executes full `integration`, `visual`, and `performance` suites nightly and on mainline merges; keep local runs focused on changed areas to preserve cycle time.

## Step 1 - Beta Profile Launch and Telemetry Validation

1. Launch the build with the UX beta profile to exercise onboarding flows:

   ```powershell
   python -m kaiju_guardians --profile ux_beta
   ```

2. Complete the FTUE flow; confirm that `reports/ux/telemetry/session_*.json` entries are generated and contain session metadata, tutorial completion timestamps, and accessibility snapshots.

3. Toggle the debug overlay (`F9`) to validate FPS and input latency probes, then navigate menus (story, arcade, settings, tutorial) to ensure telemetry events fire for each transition.

4. Review telemetry exporter logs for batch intervals and verify that `session_tracker` associates satisfaction prompts with tutorial completion.

5. Document notable findings or anomalies in `reports/ux/telemetry/release_readiness.md` ahead of sign-off reviews.

## Step 2 - Accessibility Verification Workflow

1. From the settings menu, exercise colorblind modes, text scaling (100%, 125%, 150%, 200%), motion reduction, and input modality toggles. Confirm real-time persistence through `SettingsManager` and instant preview/undo behavior.

2. Capture updated baselines and run the visual regression suites across target resolutions:

   ```powershell
   python -m pytest tests/visual --image-regression
   ```

3. Execute related unit coverage when accessibility models or services change:

   ```powershell
   python -m pytest tests/unit/rendering/accessibility tests/unit/ui -k "text_scaling or accessibility"
   ```

4. Record accessibility verification outcomes, including WCAG AA contrast checks and responsive layout notes, in the technical documentation set (`docs/technical/accessibility/*`, `docs/technical/ui/responsive_layout_guide.md`).

## Step 3 - Feedback and Dashboard Workflow

1. Exercise the feedback menu (`feedback_menu.py`) to submit category-tagged reports with screenshots; validate duplicate detection and local persistence under `reports/ux/uploads/`.

2. Start the telemetry and feedback batch upload service during QA passes to verify the 15-minute SLA:

   ```powershell
   python -m kaiju_guardians.telemetry.ux.batch_upload --endpoint https://staging.beta.kaijuguardians.com/api/v1/ux/sessions
   ```

3. Monitor logs for accepted responses (`202`) and error recovery messaging. Investigate throttling or retry events through `telemetry/ux/error_recovery.py` outputs.

4. Confirm dashboard ingress by checking the analytics portal for the submitted sessions and feedback entries, and annotate results in `docs/technical/tools/feedback_system_architecture.md` or associated QA trackers.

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

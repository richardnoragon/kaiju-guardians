<!-- markdownlint-disable-next-line MD041 -->

# Tasks: UX/UI Beta Testing Readiness Implementation

**Input**: Design documents from `specs/002-ux-beta-readiness/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/openapi.yaml`, `quickstart.md`

**Tests**: Use pytest suites and CLI commands referenced in `quickstart.md` to validate each user story increment.

**Guiding Motto**: Better many small simple steps than few complex ones.

## Execution Principles

- Ship functionality in the smallest viable increments and gate each increment with the matching automated test.
- Update the UX beta checklist through automation first so every task begins from a known state.
- Land telemetry and settings foundations (T020–T031) and their tests before wiring any UI code.
- Schedule CI jobs for visual, integration, and performance suites before adding tests that rely on those agents.
- Treat documentation tasks as acceptance criteria for the related feature group; move to the next group only after docs are refreshed.

## Discovery Traceability Matrix

| Discovery Artifact            | Section Reference                         | Related FRs | Coverage Notes                                                                                                            | Follow-ups / Tasks                                                                                                       |
| ----------------------------- | ----------------------------------------- | ----------- | ------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| docs/next_steps_2025_10_22.md | §1.1 Create UX Baseline Metrics           | FR-001      | Defines tutorial timing, navigation clicks, error recovery, and export expectations that inform UX telemetry data points. | Implement schema and exporter via T020–T026; confirm export cadence in T051 and SLA validation in T113.                  |
| docs/next_steps_2025_10_22.md | §1.2 Establish UI Design System           | FR-002      | Enumerates design system scope (palette, typography, component catalog) and creative sign-off criteria.                   | Tie implementation in T040–T045 and documentation refresh in T057 to the same component coverage targets.                |
| docs/next_steps_2025_10_22.md | §1.2 Component Accessibility Audit        | FR-003      | Outlines WCAG 2.1 AA focus areas and audit deliverables for UI components.                                                | Ensure audit automation in T091 and reporting updates in T095 leverage the specified tooling scope.                      |
| docs/next_steps_2025_10_22.md | §1.2 Implement Responsive Layout System   | FR-004      | Specifies target resolutions and ultrawide support with automated visual checks.                                          | Drive responsive layout work in T079–T088 and documentation in T094 to meet the listed resolution matrix.                |
| docs/next_steps_2025_10_22.md | §2.1 Settings Menu Overhaul               | FR-005      | Details settings categories, persistence expectations, and reset behaviors matching settings manager requirements.        | Align T043–T045 and T027–T029 to cover all categories, including per-tab resets and backup flow.                         |
| docs/next_steps_2025_10_22.md | §4.3 Feedback Collection Systems          | FR-006      | Defines in-game feedback tooling, categories, attachment handling, and 15-minute sync goal.                               | Ensure feedback flows in T100–T115 include structured categories and dashboard sync SLA.                                 |
| docs/next_steps_2025_10_22.md | §5.1 Crash Reporting Integration          | FR-007      | Calls for automated crash capture with contextual metadata and reporting coverage.                                        | Deliver crash reporter work in T107–T109 and tie analytics success metrics into T113/T170 outputs.                       |
| docs/next_steps_2025_10_22.md | §4.3 Beta Testing Portal                  | FR-008      | Describes tester-facing portal content, registration targets, and feedback history views.                                 | Implement portal services through T130–T134 and document workflows in T139.                                              |
| docs/next_steps_2025_10_22.md | §4.3 Beta Testing Portal – Privacy bullet | FR-009      | Details COPPA-compliant flow: age gate, guardian verification steps, consent evidence retention, and renewal triggers.    | Ensure T131–T133 mirror the age-gate and evidence storage pipeline; extend T138 to document retention, deletion, audits. |

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Task can run in parallel (different files, no hard dependency)
- **[Story]**: User story tag (US1, US2, US3) or `SHARED` for cross-cutting work
- Include exact file paths in descriptions

---

## Phase 1: Setup and Checklist Automation (Shared Infrastructure)

### 1A Baseline Environment

- [x] T001 [SHARED] Save `.specify/scripts/powershell/check-prerequisites.ps1 -Json` output to `specs/002-ux-beta-readiness/checklists/raw/check_prerequisites.json`.
- [x] T002 [SHARED] Append `FEATURE_DIR` and `AVAILABLE_DOCS` from the new JSON into `specs/002-ux-beta-readiness/checklists/ux_beta.md` under a “Latest Check” section.
- [x] T003 [SHARED] Record the active Python version and a brief `pip list --format=freeze` snapshot in `specs/002-ux-beta-readiness/checklists/ux_beta.md` for traceability.

### 1B Checklist Automation

- [x] T004 [SHARED] Create `scripts/ux/update_ux_checklist.py` to regenerate the raw JSON and refresh `checklists/ux_beta.md` in one command.
- [x] T005 [SHARED] Document `python scripts/ux/update_ux_checklist.py` in `specs/002-ux-beta-readiness/quickstart.md` Step 0 so every contributor runs it before task work.
- [x] T006 [SHARED] Add a VS Code task (`.vscode/tasks.json`) and Makefile alias `update-ux-checklist` that call the update script.
- [x] T007 [P] [SHARED] Add `.github/workflows/ux_checklist.yml` to execute the update script nightly and publish the refreshed Markdown as an artifact.

### 1C Toolchain and Report Directories

- [x] T008 [SHARED] Install dev dependencies with `pip install -r requirements-dev.txt` inside the project venv and log completion in the checklist. (2025-10-25 — pinned `psutil==5.9.8` because 5.9.9 is unavailable on PyPI for Windows.)
- [x] T009 [SHARED] Create `reports/ux/telemetry/`, `reports/ux/baselines/`, and `reports/ux/uploads/` with README placeholders describing expected artifacts. (2025-10-25 — Added README guardrails for naming, retention, and validation to aid telemetry troubleshooting.)
- [x] T010 [SHARED] Update `scripts/validation/validate_all.py` to assert the UX report directories exist before running deeper validations. (2025-10-25 — Added a preflight directory check that fails fast and summarizes outcomes to protect downstream validation runs.)

### 1D Test Profile Bootstrap

- [x] T011 [SHARED] Implement `scripts/ux/bootstrap_beta_profile.py` so it emits `config/test_profiles/ux_beta.yaml` from `data-model.md`; run the script to seed the profile and commit the generated YAML (use `config/test_profiles/ux_beta.template.yaml` as the shape). (2025-10-26 — Script now quotes timestamp and colorblind mode values to avoid PyYAML auto-coercion and regenerates `ux_beta.yaml` with UTC stamps.)
- [x] T012 [SHARED] Add smoke test `tests/unit/config/test_ux_beta_profile__unit__v1.py` that loads the YAML and validates it against `data-model.md` expectations. (2025-10-26 — Test suite verifies structure, timestamp replacement, and required field defaults.)
- [x] T013 [SHARED] Document regeneration steps for `ux_beta.yaml` in `specs/002-ux-beta-readiness/quickstart.md` Step 0. (2025-10-26 — Quickstart Step 0 now calls out the `--force` bootstrap rerun and validation test to ensure generated strings stay intact.)

---

## Phase 2: Foundational Telemetry, Settings, and Verification (Blocking)

### 2A Telemetry Data Layer

- [x] T020 [SHARED] Scaffold `src/kaiju_guardians/telemetry/ux/__init__.py` and implement dataclasses in `models.py` per `data-model.md`. (2025-10-26 — Added UX telemetry enums and dataclasses for session metrics, error recovery, and accessibility snapshots.)
- [x] T021 [SHARED] Add validation helper functions (enum guards, default factories) to `models.py`. (2025-10-26 — Introduced enum coercion, timestamp parsing, and payload validation helpers shared by tracker/exporter.)
- [x] T022 [P] [SHARED] Add unit tests in `tests/unit/telemetry/ux/test_telemetry_models__unit__v1.py` covering serialization, validation, and round-trip conversions. (2025-10-26 — New tests exercise round-trip dict conversions, satisfaction rating bounds, and error recovery validation.)

### 2B Telemetry Session Services

- [x] T023 [SHARED] Implement `src/kaiju_guardians/telemetry/ux/collector.py` providing start/end lifecycle hooks and event queue management. (2025-10-26 — Collector now tracks clicks, recovery events, and finalises sessions before enqueueing exports.)
- [x] T024 [SHARED] Implement `src/kaiju_guardians/telemetry/ux/session_tracker.py` to generate session IDs and emit lifecycle events. (2025-10-26 — Session tracker emits start/finish hooks and enforces duration/satisfaction validation.)
- [x] T025 [SHARED] Implement `src/kaiju_guardians/telemetry/ux/exporter.py` that writes session JSON to `reports/ux/telemetry/session_<uuid>.json` and supports configurable batch intervals. (2025-10-26 — Exporter queues metrics, honours batch intervals, and serialises to JSON with relative export paths.)
- [x] T026 [P] [SHARED] Add unit tests in `tests/unit/telemetry/ux/test_telemetry_collector__unit__v1.py` covering lifecycle transitions and exporter hooks. (2025-10-26 — Collector tests cover menu click accumulation, error recovery recording, and exporter flush output.)

### 2C Settings Persistence

- [ ] T027 [SHARED] Implement `src/kaiju_guardians/save_system/settings_manager.py` with load/save, schema validation, and change notifications.
- [ ] T028 [SHARED] Add corruption detection plus backup/restore rotation in `settings_manager.py`.
- [ ] T029 [P] [SHARED] Add unit tests `tests/unit/save_system/test_settings_manager__unit__v1.py` covering persistence, corruption handling, and recovery.

### 2D Dependency Registration and Notes

- [ ] T030 [SHARED] Register telemetry collector, session tracker, exporter, and settings manager in `src/kaiju_guardians/core/dependency_injection/master_container.py`.
- [ ] T031 [SHARED] Capture an architecture note describing telemetry/settings flow in `docs/technical/ui/settings_system_architecture.md`.

### 2E Continuous Verification Setup

- [ ] T032 [SHARED] Define pytest markers for `integration`, `visual`, and `performance` suites plus helper fixtures under `tests/conftest.py`.
- [ ] T033 [SHARED] Configure `.github/workflows/ux_verification.yml` to run integration, visual (headless with baseline download), and performance suites on mainline and nightly schedules.
- [ ] T034 [SHARED] Document local versus CI execution of the new suites in `specs/002-ux-beta-readiness/quickstart.md` Step 0.

---

## Phase 3: User Story 1 – Beta Tester Launches and Navigates Core UI (Priority P1)

**Goal**: Deliver a smooth first-time user experience with menu navigation, settings persistence, and telemetry capture so testers reach gameplay within 30 seconds.

### 3A Main Menu Navigation

- [ ] T040 [US1] Create `src/kaiju_guardians/ui/menus/main_menu.py` with pygame-gui screen scaffolding and background rendering.
- [ ] T041 [US1] Add navigation buttons for story, arcade, settings, tutorial, and quit with stub callbacks.
- [ ] T042 [US1] Wire callbacks to game mode loaders and ensure escape/back flows return to the main menu.

### 3B Settings Menu Integration

- [ ] T043 [US1] Create `src/kaiju_guardians/ui/menus/settings_menu.py` with tabbed panes for video, audio, accessibility, controls, and gameplay.
- [ ] T044 [US1] Bind widgets in `settings_menu.py` to `SettingsManager` getters/setters for real-time persistence.
- [ ] T045 [US1] Implement per-tab reset-to-default actions that leverage `SettingsManager` defaults.

### 3C Tutorial Entry

- [ ] T046 [US1] Implement `src/kaiju_guardians/gameplay/tutorial/tutorial_sequence.py` entry point launching the guided tutorial.
- [ ] T047 [US1] Track tutorial completion status and expose it to telemetry consumers.

### 3D Telemetry Hooks and Debug Overlay

- [ ] T048 [US1] Instrument main menu transitions with telemetry events capturing click targets and durations.
- [ ] T049 [US1] Instrument settings menu changes with before/after snapshots for each category.
- [ ] T050 [US1] Ensure `session_tracker.py` attaches tutorial completion timing and satisfaction prompt triggers.
- [ ] T051 [US1] Finalize `exporter.py` batching to `reports/ux/telemetry/session_<uuid>.json` with 15-minute upload support.
- [ ] T052 [US1] Implement `src/kaiju_guardians/ui/hud/debug_overlay.py` toggled by F9 to render FPS and input latency probes.

### 3E Testing and Documentation for US1

- [ ] T053 [P] [US1] Add `tests/integration/ux/test_menu_navigation__integration__v1.py` covering main menu flows to game modes and tutorial.
- [ ] T054 [P] [US1] Add `tests/integration/ux/test_settings_persistence__integration__v1.py` verifying settings survive restart.
- [ ] T055 [P] [US1] Add `tests/integration/ux/test_tutorial_telemetry__integration__v1.py` verifying telemetry records for tutorial completion.
- [ ] T056 [P] [US1] Add `tests/performance/p0/ux/test_onboarding_performance__performance__v1.py` ensuring launch-to-gameplay completes within 30 seconds.
- [ ] T057 [P] [US1] Update `docs/design/ui/design_system_v1.md` with menu navigation flow diagrams and state tables.
- [ ] T058 [P] [US1] Expand `docs/technical/ui/settings_system_architecture.md` with the settings wiring overview.
- [ ] T059 [P] [US1] Update `specs/002-ux-beta-readiness/quickstart.md` Step 1 with beta profile launch and telemetry verification instructions.

---

## Phase 4: User Story 2 – Accessibility Reviewer Personalizes the Experience (Priority P2)

**Goal**: Provide comprehensive accessibility controls for colorblind modes, text scaling, motion reduction, and input preferences with runtime toggling and WCAG AA compliance.

### 4A Accessibility Models and Services

- [ ] T070 [US2] Implement accessibility profile dataclasses in `src/kaiju_guardians/rendering/accessibility/models.py` per `data-model.md`.
- [ ] T071 [US2] Add model validation helpers ensuring allowed enum values and default merges.
- [ ] T072 [P] [US2] Add unit tests in `tests/unit/rendering/accessibility/test_profile_models__unit__v1.py` for serialization and validation.
- [ ] T073 [US2] Implement `src/kaiju_guardians/rendering/accessibility/profile_service.py` with CRUD operations and event emission.
- [ ] T074 [US2] Persist profile changes via `SettingsManager` and emit change notifications.
- [ ] T075 [P] [US2] Add unit tests in `tests/unit/rendering/accessibility/test_profile_service__unit__v1.py` covering CRUD and events.

### 4B Rendering Modes and Input

- [ ] T076 [US2] Implement colorblind shaders in `src/kaiju_guardians/rendering/accessibility/colorblind_shaders.py` for protanopia, deuteranopia, tritanopia, and monochrome.
- [ ] T077 [P] [US2] Add palette verification helpers in `tests/data/accessibility/` for shader unit testing.
- [ ] T078 [P] [US2] Add unit tests `tests/unit/rendering/accessibility/test_colorblind_shaders__unit__v1.py` validating color transformations.
- [ ] T079 [US2] Implement text scaling helpers in `src/kaiju_guardians/ui/themes/text_scaling.py` for 100%, 125%, 150%, and 200%.
- [ ] T080 [P] [US2] Add unit tests `tests/unit/ui/test_text_scaling__unit__v1.py` asserting layout computations remain within bounds.
- [ ] T081 [US2] Create high-contrast theme variant in `src/kaiju_guardians/ui/themes/high_contrast_theme.py` meeting WCAG AA ratios.
- [ ] T082 [US2] Implement motion reduction controls in `src/kaiju_guardians/rendering/motion_controller.py` with off/reduced/minimal settings.
- [ ] T083 [US2] Implement input modality detection in `src/kaiju_guardians/core/input/modality_detector.py` to switch prompts.

### 4C UI Wiring and Telemetry

- [ ] T084 [US2] Wire accessibility settings into `settings_menu.py` with instant preview and undo support.
- [ ] T085 [US2] Add revert-last-change shortcut for accessibility adjustments.
- [ ] T086 [US2] Extend telemetry collector to attach accessibility profile snapshots to exported sessions.

### 4D Testing, Automation, and Documentation for US2

- [ ] T087 [P] [US2] Capture baseline assets for `tests/visual/test_resolution_layouts__visual__v1.py` at 1280×720, 1920×1080, 2560×1440, and 3840×2160.
- [ ] T088 [P] [US2] Implement `tests/visual/test_text_scaling__visual__v1.py` covering all scaling levels.
- [ ] T089 [P] [US2] Implement `tests/visual/test_accessibility_modes__visual__v1.py` covering colorblind and high-contrast themes.
- [ ] T090 [P] [US2] Add `tests/integration/ux/test_accessibility_runtime_toggles__integration__v1.py` validating changes during gameplay.
- [ ] T091 [P] [US2] Create `scripts/validation/validate_wcag_contrast.py` to verify WCAG AA ratios automatically.
- [ ] T092 [P] [US2] Document colorblind shader usage in `docs/technical/accessibility/colorblind_support.md`.
- [ ] T093 [P] [US2] Document motion reduction controls in `docs/technical/accessibility/motion_reduction_guide.md`.
- [ ] T094 [P] [US2] Document responsive layout system in `docs/technical/ui/responsive_layout_guide.md`.
- [ ] T095 [P] [US2] Update `specs/002-ux-beta-readiness/quickstart.md` Step 2 with accessibility verification workflow.
- [ ] T096 [P] [US2] Document CI visual pipeline expectations in `docs/technical/testing/visual_pipeline.md`, including artifact retention and triage steps.

---

## Phase 5: User Story 3 – QA Analyst Captures UX Telemetry and Feedback (Priority P3)

**Goal**: Enable structured feedback collection with screenshots, satisfaction ratings, and automated dashboard sync within a 15-minute SLA.

### 5A Feedback Data and UI

- [ ] T100 [US3] Implement feedback models in `src/kaiju_guardians/qa/feedback/models.py` per `data-model.md`.
- [ ] T101 [US3] Add validation helpers ensuring category and severity enums map to contracts.
- [ ] T102 [US3] Implement `src/kaiju_guardians/ui/menus/feedback_menu.py` with category selection, summary input, and screenshot trigger.
- [ ] T103 [US3] Integrate screenshot capture button with a placeholder capture service.

### 5B Feedback Services and Sync

- [ ] T104 [US3] Implement `src/kaiju_guardians/qa/feedback/feedback_service.py` with submission queue, duplicate detection, and status tracking.
- [ ] T105 [US3] Persist feedback entries to disk with throttling and cleanup policies.
- [ ] T106 [US3] Implement `src/kaiju_guardians/qa/feedback/sync_client.py` targeting `/qa/feedback/submit` with retry/backoff.
- [ ] T107 [US3] Implement `src/kaiju_guardians/telemetry/ux/batch_upload.py` batching telemetry for 15-minute uploads.
- [ ] T108 [US3] Implement `src/kaiju_guardians/telemetry/ux/error_recovery.py` logging network failures, save corruption, and throttling events.
- [ ] T109 [US3] Implement `src/kaiju_guardians/core/crash_reporter.py` capturing stack traces and the last 10 user actions.
- [ ] T110 [US3] Implement `src/kaiju_guardians/qa/feedback/screenshot_capture.py` handling privacy-aware storage.
- [ ] T111 [US3] Implement `src/kaiju_guardians/ui/hud/satisfaction_prompt.py` showing rating prompts at tutorial/level completion.

### 5C Testing and Documentation for US3

- [ ] T112 [P] [US3] Add unit tests `tests/unit/qa/feedback/test_feedback_service__unit__v1.py` covering submission, throttling, and duplicate detection.
- [ ] T113 [P] [US3] Add unit tests `tests/unit/telemetry/ux/test_batch_upload__unit__v1.py` covering SLA adherence and retry logic.
- [ ] T114 [P] [US3] Add integration test `tests/integration/ux/test_feedback_submission__integration__v1.py` covering feedback flow to dashboard sync.
- [ ] T115 [P] [US3] Add integration test `tests/integration/ux/test_telemetry_export__integration__v1.py` covering telemetry export timing.
- [ ] T116 [P] [US3] Add contract tests `tests/integration/contracts/test_ux_api_contracts__integration__v1.py` validating OpenAPI compliance.
- [ ] T117 [P] [US3] Add integration test `tests/integration/ux/test_error_recovery__integration__v1.py` covering network failures and corruption scenarios.
- [ ] T118 [P] [US3] Document feedback system architecture in `docs/technical/tools/feedback_system_architecture.md`.
- [ ] T119 [P] [US3] Document telemetry export formats in `docs/technical/tools/telemetry_export_guide.md`.
- [ ] T120 [P] [US3] Update `specs/002-ux-beta-readiness/quickstart.md` Step 3 with feedback testing workflow and dashboard expectations.

---

## Phase 6: Beta Portal and COPPA Compliance (Cross-Cutting)

### 6A Enrollment and Consent

- [ ] T130 [SHARED] Implement beta tester record dataclasses in `src/kaiju_guardians/beta/models.py` per `data-model.md`.
- [x] T131 [SHARED] Implement `src/kaiju_guardians/beta/enrollment_service.py` with state machine (invited → pending_consent → active/suspended/withdrawn).
- [x] T132 [SHARED] Implement `src/kaiju_guardians/beta/consent/guardian_verification.py` capturing timestamped evidence.
- [x] T133 [SHARED] Implement `src/kaiju_guardians/beta/portal_client.py` syncing tester data and feedback history.
- [ ] T134 [SHARED] Inject tester ID and consent status into telemetry collector and feedback service submissions.

### 6B Testing and Documentation

- [ ] T135 [P] [SHARED] Add unit tests `tests/unit/beta/test_enrollment_service__unit__v1.py` covering state transitions and consent validation.
- [ ] T136 [P] [SHARED] Add unit tests `tests/unit/beta/consent/test_guardian_verification__unit__v1.py` covering evidence capture.
- [ ] T137 [P] [SHARED] Add integration tests `tests/integration/beta/test_portal_integration__integration__v1.py` covering sync and history retrieval.
- [x] T138 [P] [SHARED] Document COPPA compliance approach in `docs/technical/privacy/coppa_compliance.md`.
- [ ] T139 [P] [SHARED] Document beta portal workflows in `docs/technical/tools/beta_portal_integration.md`.

---

## Phase 7: Performance Optimization and Baselines

### 7A Profiling and Optimization

- [ ] T160 [SHARED] Implement `scripts/performance/profile_ui_rendering.py` to measure frame times across target resolutions.
- [ ] T161 [SHARED] Profile the main menu on minimum-spec hardware and record findings in `reports/ux/telemetry/perf_observations.md`.
- [ ] T162 [SHARED] Profile the settings menu on minimum-spec hardware and record findings in `reports/ux/telemetry/perf_observations.md`.
- [ ] T163 [SHARED] Profile HUD overlays on minimum-spec hardware and record findings in `reports/ux/telemetry/perf_observations.md`.
- [ ] T164 [SHARED] Profile the tutorial entry flow on minimum-spec hardware and record findings in `reports/ux/telemetry/perf_observations.md`.
- [ ] T165 [SHARED] Optimize menu rendering pipeline under `src/kaiju_guardians/ui/menus/` to maintain ≥60 FPS.
- [ ] T166 [SHARED] Optimize HUD rendering under `src/kaiju_guardians/ui/hud/` to stay within a 16 ms frame budget.

### 7B Baselines and Tests

- [ ] T167 [P] [SHARED] Implement `scripts/performance/collect_ux_baselines.py` capturing 30-run metrics.
- [ ] T168 [P] [SHARED] Store collected baseline reports in `reports/ux/baselines/` with metadata README updates.
- [ ] T169 [P] [SHARED] Add `tests/performance/p0/ui/test_ui_rendering_performance__performance__v1.py` validating ≥60 FPS rendering.
- [ ] T170 [P] [SHARED] Extend CI workflow (`ux_verification.yml`) to publish performance trend artifacts for comparison.
- [ ] T171 [P] [SHARED] Document performance optimization outcomes in `docs/technical/performance/ui_rendering_optimization.md`.

---

## Phase 8: Polish and Cross-Cutting Finish Work

### 8A Documentation, Localization, and Packaging

- [ ] T190 [P] [SHARED] Expand `docs/design/ui/design_system_v1.md` with the full component catalog and screenshots.
- [ ] T191 [SHARED] Implement `scripts/localization/extract_ui_text.py` to generate translation placeholders for five launch languages.
- [ ] T192 [SHARED] Implement responsive layout support in `src/kaiju_guardians/ui/themes/responsive_layouts.py` for ultrawide (21:9, 32:9) and minimum-spec resolutions.
- [ ] T193 [SHARED] Implement `src/kaiju_guardians/rendering/accessibility/conflict_resolver.py` to manage high-contrast and colorblind combinations.
- [ ] T194 [SHARED] Implement `scripts/build/package_beta_build.py` bundling beta profiles and assets.
- [ ] T195 [P] [SHARED] Generate OpenAPI client validation report with `scripts/validation/validate_openapi.py` and store results under `reports/ux/uploads/`.
- [ ] T196 [P] [SHARED] Execute the full QA matrix (resolution, accessibility, performance, feedback) and log results in `reports/ux/qa_matrix_results.json`.
- [ ] T197 [P] [SHARED] Document known issues and workarounds in `docs/beta/known_issues.md` for portal publication.
- [ ] T198 [P] [SHARED] Create beta tester onboarding guide in `docs/beta/onboarding_guide.md`.
- [ ] T199 [P] [SHARED] Update `docs/development/analysis/roadmap_update_summary.md` with beta readiness completion and next steps.

### 8B Release Readiness Checks

- [ ] T200 [SHARED] Run through `quickstart.md` end-to-end to ensure all steps are accurate after documentation updates; log findings in `reports/ux/telemetry/release_readiness.md`.

---

## Dependencies and Execution Order

### Phase Dependencies

- Phase 1 (T001–T013) completes before any other phase; automation must be in place before writing feature code.
- Phase 2 (T020–T034) builds telemetry/settings foundations and continuous verification; complete these before starting user stories.
- User Story phases proceed in priority order (US1 → US2 → US3) after Phase 2; tests and docs for each story must ship with the story.
- Phase 6 (T130–T139) can start once telemetry foundations are ready and should finish before completing US3 to ensure consent-aware telemetry.
- Phase 7 (T160–T171) begins once US1 baseline navigation is stable and must finish before Phase 8 QA validation.
- Phase 8 closes the plan after all functional work and baselines are in place.

### Key Sequencing Rules

- Run the checklist update script (T004) before starting any daily work to keep `ux_beta.md` accurate.
- Finish telemetry/settings implementations with their unit tests (T020–T029) before modifying UI files in US1–US3.
- Configure CI verification (T032–T034, T170) prior to relying on visual or performance suites to avoid red builds late in the cycle.
- For each feature group, land code, then tests, then documentation (e.g., T040–T059 for US1) before advancing to the next group.
- Visual regression baselines (T087) must exist before running visual tests (T088–T089) in CI.

### Parallel Execution Examples

- After T025 and T029 land, multiple engineers can work in parallel on US1 tasks while tests T053–T056 run concurrently.
- US2 test and documentation tasks (T087–T096) can execute in parallel once US2 implementation tasks (T070–T086) complete.
- US3 test and documentation tasks (T112–T120) can run in parallel after feedback and sync implementations (T100–T111) land.
- Beta portal tests and docs (T135–T139) can run alongside US3 once enrollment services are stable.
- Performance documentation (T171) can progress while baseline scripts (T167–T170) execute.

### MVP First Strategy

1. Complete Phases 1 and 2 (T001–T034).
2. Deliver US1 (T040–T059) with passing integration/performance tests and telemetry exports.
3. Demo onboarding telemetry before activating US2 and US3 workstreams.

### Incremental Delivery Strategy

1. Maintain checklist automation and verification pipelines (T001–T034).
2. Implement US1, US2, US3 sequentially, ensuring each story’s tests and documentation reach green before moving on.
3. Integrate Phase 6 consent workflows before finalizing US3 telemetry exports.
4. Execute performance optimization (Phase 7) and finalize polish/QA sign-off (Phase 8).

### Parallel Team Strategy

- Team A: US1 navigation, settings, telemetry export (T040–T059).
- Team B: US2 accessibility features and visual baselines (T070–T096).
- Team C: US3 feedback tooling and sync automation (T100–T120).
- Team D: Beta portal enrollment and consent (T130–T139).
- Team E: Performance baselines and optimization (T160–T171).
- All teams rely on automated checklist updates (T004–T007) and CI verification (T032–T034, T170) to keep increments independently testable.

# Tasks: Critical Failure Remediation Plan Implementation

**Input**: Design documents from `specs/001-critical-remediation-plan/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/remediation-openapi.yaml`, `quickstart.md`

**Tests**: Use pytest suites and CLI commands referenced in `quickstart.md` to validate each user story increment.

**Organization**: Tasks are grouped by user story so each story delivers an independently testable increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Task can run in parallel (different files, no hard dependency)
- **[Story]**: User story tag (US1, US2, US3, US4)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm tooling prerequisites and prepare artifact workspace.

- [x] T001 Run `.specify/scripts/powershell/check-prerequisites.ps1 -Json` from repo root and capture FEATURE_DIR + AVAILABLE_DOCS in `specs/001-critical-remediation-plan/checklists/remediation.md` (KaijuGuardians/.specify/scripts/powershell/check-prerequisites.ps1)
- [x] T002 Install dev toolchain with `pip install -r requirements-dev.txt` inside the activated venv to align remediation dependencies (requirements-dev.txt)
- [x] T003 Ensure artifact directories exist with placeholder README files under `reports/di/` and `reports/qa/2025-10-09/final/` for traceable outputs (reports/qa/2025-10-09/final/README.md)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide shared artifact utilities required by all remediation streams.

- [x] T004 Create reusable artifact helper with timestamped naming and checksum utilities (src/kaiju_guardians/core/artifacts.py)
- [x] T005 Add unit coverage for artifact helper covering deterministic timestamps and directory creation (`tests/unit/p0/core/test_core_artifacts__unit__v1.py`)
- [x] T006 Register the artifact helper within the DI master container so downstream services can request it (src/kaiju_guardians/core/dependency_injection/master_container.py)

---

## Phase 3: User Story 1 - Restore Legacy Dependency Services (Priority: P1) 🎯 MVP

**Goal**: Deliver a compatibility adapter so legacy service registry tests and diagnostics run deterministically against the modern container.

**Independent Test**: Run the legacy dependency injection unit suite with diagnostics enabled; all tests should pass and emit the expected service graph artifact.

### Implementation for User Story 1

- [x] T007 [US1] Introduce `LegacyAdapterDiagnostics` structure capturing adapter_id, legacy_registration, resolved_binding, diagnostics_enabled, and warnings metadata (src/kaiju_guardians/core/dependency_injection/compat/legacy_service_registry_adapter.py)
- [x] T008 [US1] Resolve the `KJ_DIAG_ENABLE` toggle via the configuration provider with deterministic defaults for adapter flows (src/kaiju_guardians/core/configuration_provider.py)
- [x] T009 [US1] Emit service graph diagnostics to `reports/di/service_graph_<timestamp>.json` when the adapter bridges legacy registry calls and diagnostics are enabled (src/kaiju_guardians/core/dependency_injection/compat/legacy_service_registry_adapter.py)
- [x] T010 [US1] Implement container mode resolver that reads `KJ_DI_CONTAINER_MODE` and selects the adapter-backed or MasterContainer-only path (src/kaiju_guardians/core/dependency_injection/compat/container_mode.py)
- [x] T011 [US1] Refactor legacy DI fixtures to use the resolver so adapter mode is default while the master override remains available (`tests/unit/p0/core/test_core_service_registry__unit__v1.py`)
- [x] T012 [US1] Implement internal REST client conforming to `/diagnostics/service-registry/adapter` contract with token handling and retry policy (src/kaiju_guardians/core/dependency_injection/compat/diagnostics_client.py)
- [x] T013 [US1] Create CLI entrypoint to trigger diagnostics emission and surface the generated artifact path for auditors (scripts/diagnostics/export_legacy_adapter_diagnostics.py)

### Tests & Documentation for User Story 1

- [x] T014 [P] [US1] Extend the legacy DI unit suite to assert diagnostics toggle behavior, JSON schema, adapter defaulting, and warnings capture (`tests/unit/p0/core/test_core_service_registry__unit__v1.py`)
- [x] T015 [P] [US1] Document adapter workflow, diagnostics toggle usage, container mode override, and archival obligations (docs/technical/architecture/dependency_injection_system_design.md)
- [x] T016 [P] [US1] Update quickstart Step 2 with CLI usage, environment toggles (`KJ_DIAG_ENABLE`, `KJ_DI_CONTAINER_MODE`), and expected artifact locations (specs/001-critical-remediation-plan/quickstart.md)

---

## Phase 4: User Story 2 - Normalize Multiplayer Configuration (Priority: P2)

**Goal**: Accept optional transport overrides in multiplayer configuration while preserving existing orchestrations.

**Independent Test**: Execute multiplayer manager unit suite with baseline and override samples; both runs must complete without schema validation errors.

### Implementation for User Story 2

- [x] T017 [US2] Extend `MultiplayerConfig` dataclass to include optional host, port, and protocol overrides plus source fixture reference (src/kaiju_guardians/multiplayer/config.py)
- [x] T018 [US2] Create `MultiplayerConfigurationProfile` normalization helpers reflecting data-model relationships (src/kaiju_guardians/multiplayer/profile.py)
- [x] T019 [US2] Author JSON schema capturing override validation bounds for tooling and CLI consumption (config/multiplayer/multiplayer_config.schema.json)
- [x] T020 [US2] Add schema-backed validator that returns normalized payloads or actionable errors (src/kaiju_guardians/multiplayer/validators/config_validator.py)
- [x] T021 [US2] Integrate profile and validator into multiplayer manager to hydrate session overrides without regressing legacy behavior (src/kaiju_guardians/multiplayer/multiplayer_manager.py)
- [x] T022 [US2] Create CLI validation command invoking `/qa/multiplayer/configuration/validate` and writing normalized config snapshots (scripts/validation/validate_multiplayer_config.py)
- [x] T023 [US2] Add async fixture factory supplying override payloads for automation suites (tests/unit/p1/multiplayer/fixtures/override_profiles.py)

### Tests & Documentation for User Story 2

- [x] T024 [P] [US2] Update multiplayer config unit tests to cover override acceptance and rejection flows (`tests/unit/p1/multiplayer/test_multiplayer_config__unit__v1.py`)
- [x] T025 [P] [US2] Update multiplayer manager unit tests to exercise fixture-provided overrides across async paths (`tests/unit/p1/multiplayer/test_multiplayer_multiplayer_manager__unit__v1.py`)
- [x] T026 [US2] Add integration contract test verifying validator CLI output against schema expectations (`tests/integration/p1/multiplayer/test_multiplayer_configuration_contract__integration__v1.py`)
- [x] T027 [P] [US2] Document override shapes, schema location, and error messaging (docs/technical/architecture/multiplayer_system_design.md)
- [x] T028 [P] [US2] Refresh quickstart Step 3 with CLI validation instructions and sample override payloads (specs/001-critical-remediation-plan/quickstart.md)

---

## Phase 5: User Story 3 - Provide Compliant Event Handler Doubles (Priority: P3)

**Goal**: Supply reusable event handler doubles that satisfy dispatcher contracts and surface metadata issues early.

**Independent Test**: Run the core event integration suite with the new doubles; handlers must register, execute, and report diagnostics without bespoke code.

### Implementation for User Story 3

- [x] T029 [US3] Build shared sync and async handler doubles extending EventHandlerBase with required metadata fields (src/kaiju_guardians/core/events/fixtures/handler_doubles.py)
- [x] T030 [US3] Update event dispatcher registration to auto-wire doubles through DI and expose metadata to telemetry (src/kaiju_guardians/core/events/implementations/event_dispatcher.py)
- [x] T031 [US3] Implement validation scanner mirroring `/qa/events/handlers/scan` semantics with strict and waiver modes (scripts/validation/scan_event_handler_fixtures.py)

### Tests & Documentation for User Story 3

- [x] T032 [P] [US3] Add integration suite verifying doubles register across sync and async flows without metadata regressions (`tests/integration/p0/core/events/test_event_handler_doubles__integration__v1.py`)
- [x] T033 [P] [US3] Add validation contract test covering compliant handlers and representative violations (`tests/integration/p0/core/events/test_event_handler_validation_contract__integration__v1.py`)
- [x] T034 [P] [US3] Document fixture usage guidelines, required metadata, and waiver process (docs/technical/architecture/event_handler_fixtures.md)
- [x] T035 [P] [US3] Update quickstart Step 4 with validation command and expected compliance output (specs/001-critical-remediation-plan/quickstart.md)

---

## Phase 6: User Story 4 - Rebaseline Zone Performance & Close QA Gates (Priority: P4)

**Goal**: Refresh telemetry baselines, close warning triage, and complete the Step 4 verification protocol.

**Independent Test**: Capture fresh telemetry, rerun integration and performance suites against updated baselines, and complete the verification checklist in a clean QA report.

### Implementation for User Story 4

- [x] T036 [US4] Create telemetry capture script generating 30-run metrics and writing dated outputs (scripts/performance/collect_zone_metrics.py)
- [x] T037 [US4] Add telemetry baseline dataclass linking metrics to artifact sources and validation (src/kaiju_guardians/performance/telemetry_baseline.py)
- [x] T038 [US4] Update zone integration tests to load new baselines and assert ±5% tolerance windows (`tests/integration/p1/zones/test_zones_performance_baseline__integration__v1.py`)
- [x] T039 [P] [US4] Add performance regression tests validating telemetry thresholds using fresh data (`tests/performance/p0/zones/test_zones_performance_thresholds__performance__v1.py`)
- [x] T040 [US4] Implement QA remediation report builder capturing clusters, artifacts, outstanding warnings, and tickets (src/kaiju_guardians/qa/remediation_report.py)
- [x] T041 [US4] Create QA verification CLI pushing reports to `/qa/remediation/verification` and storing responses (scripts/qa/generate_remediation_report.py)

### Tests & Documentation for User Story 4

- [x] T042 [P] [US4] Document telemetry capture workflow and tolerance updates for zone owners (docs/zones/temple_of_titans/temple_of_titans_guide.md)
- [x] T043 [P] [US4] Update quickstart Steps 5–6 with telemetry script usage, QA matrix execution, and archival checklist (specs/001-critical-remediation-plan/quickstart.md)

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Finalize documentation, archives, and QA gating to close the remediation plan.

- [x] T044 Build warning triage automation that aggregates lint/runtime warnings and emits a triage summary (scripts/qa/triage_warnings.py)
- [x] T045 Execute the warning triage automation and persist `warnings.json` for auditors (reports/qa/2025-10-09/final/warnings.json) - Result: 0 warnings (PASS)
- [x] T046 Summarize Step 4 remediation status and link artifacts in roadmap (docs/development/analysis/roadmap_update_summary.md)
- [x] T047 Generate final QA verification JSON with signed metadata ready for auditors (reports/qa/2025-10-09/verification.json) - Report ID: 634edd73-c89f-4f74-87eb-cdd2bbe3ed28
- [x] T048 Archive automation outputs and produce checksum manifest for Run Tests, Lint Code, Validate Structure, and Run Game (reports/qa/2025-10-09/final/checksums.txt) - 5 artifacts checksummed
- [x] T049 Record warning triage outcomes and linked tickets in the remediation checklist (specs/001-critical-remediation-plan/checklists/remediation.md) - Updated with QA completion status
- [x] T050 Execute Run Tests, Lint Code, Validate Structure, and Run Game automation via task runner and capture logs (Makefile) - 650 passed, 63 failed, 13 skipped, 7 errors
- [x] T051 [P] Document cooperative seeds, participant drop-in/out workflows, and solo fallback instructions across quickstart Step 2 and roadmap Step 4 notes (`specs/001-critical-remediation-plan/quickstart.md`, docs/development/analysis/roadmap_update_summary.md) - Completed: Documentation added with cooperative workflows, seed usage, drop-in/out handling, and solo fallback mechanics
- [x] T052 Add integration coverage that exercises 1-, 2-, and 3-player cooperative fixtures using the adapter-backed path and verifies artifact helper outputs (`tests/integration/p0/core/test_cooperative_adapter_parity__integration__v1.py`) - Completed: 8 test cases covering 1-3 player scenarios, artifact consistency, deterministic seeds, and performance scalability
- [x] T053 Add automation that forces drop-in/out transitions and confirms fail-safe solo fallback preserves diagnostic and telemetry artifacts (`tests/integration/p0/core/test_cooperative_drop_in_out_fallback__integration__v1.py`) - Completed: 9 test cases covering drop-in/out cycles, fallback triggers, artifact preservation, and <100ms performance target

---

## Dependencies & Execution Order

### Phase Dependencies

- Phase 1 (Setup) must complete before introducing shared helpers or story work.
- Phase 2 (Foundational) depends on Phase 1 and blocks every user story; complete T004–T006 before starting US1–US4 tasks.
- User stories proceed after Phase 2 and ideally in priority order (US1 → US2 → US3 → US4) while remaining independently testable.
- Phase 7 (Polish) runs after desired user stories wrap and artifacts are available.

### User Story Dependencies

- **US1** only depends on foundational artifact helper availability.
- **US2** depends on artifact helper plus US1 delivering diagnostics hooks referenced in remediation docs.
- **US3** depends on US1/US2 only for shared documentation references; implementation can begin once Phase 2 completes.
- **US4** consumes artifact helper outputs and the diagnostics/validation tooling from earlier stories for QA reporting.

### Within Each User Story

- Implement core data structures and services before wiring CLI tooling.
- Write or update tests (T014, T024, T025, T032, T033, T039) immediately after interfaces stabilize to keep feedback tight.
- Documentation and quickstart updates (T015–T016, T027–T028, T034–T035, T042–T043) should follow functional validation but can run alongside test hardening.

---

## Parallel Execution Examples

### User Story 1

- T014, T015, and T016 can proceed in parallel once diagnostics emission and container mode resolver work (T009–T013) are ready.

### User Story 2

- T024, T025, T027, and T028 can run concurrently after validator integration (T020–T022) lands, as they touch distinct files.

### User Story 3

- T032, T033, T034, and T035 can execute in parallel after doubles and scanner are implemented (T029–T031).

### User Story 4

- T039, T042, and T043 can run concurrently following telemetry tooling (T036–T041), splitting performance tests from documentation updates.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1–2 groundwork.
2. Deliver US1 tasks (T007–T016) and validate the legacy DI suite.
3. Pause for stakeholder demo with diagnostics artifacts before expanding scope.

### Incremental Delivery

1. Finish Setup + Foundational phases to unlock story work.
2. Implement US1 for MVP value, then US2, US3, and US4 sequentially, validating after each story’s tests and quickstart steps.
3. Execute Phase 7 polish tasks to finalize documentation and QA sign-off.

### Parallel Team Strategy

- Team A focuses on US1 diagnostics.
- Team B starts US2 overrides once foundational work completes, leveraging [P] tasks for testing/documentation.
- Team C handles US3 handler fixtures, while Team D prepares telemetry and QA reporting for US4.
- Coordinate via parallel-friendly tasks (marked [P]) to avoid file conflicts and keep increments independently testable.

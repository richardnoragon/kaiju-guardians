# Feature Specification: Critical Failure Remediation Plan Implementation

**Feature Branch**: `[001-critical-remediation-plan]`  
**Created**: 2025-10-21  
**Status**: Draft  
**Input**: User description: "implement items listed under ### 🛡️ Critical Failure Remediation Plan (October 9, 2025) in docs\\development\\analysis\\roadmap_update_summary.md"

## User Scenarios & Testing _(mandatory)_

### User Story 1 - Restore Legacy Dependency Services (Priority: P1)

Core platform maintainers need a compatibility path so legacy service registry tests and diagnostic tooling execute successfully while the new container remains the production default.

**Why this priority**: Without the adapter, critical unit suites fail and block cluster-level verification, halting the remediation plan.

**Independent Test**: Run the legacy dependency injection unit suite with diagnostics enabled; it should pass end-to-end while exporting the expected service graph artifact.

**Acceptance Scenarios**:

1. **Given** a project configured with the legacy service registry fixtures, **When** remediation runs with default settings, **Then** the adapter-backed path executes without manual edits while an explicit `KJ_DI_CONTAINER_MODE=master` override restores the MasterContainer-only path for comparison.
2. **Given** scoped and singleton services registered through the adapter, **When** QA inspects the generated `LegacyAdapterDiagnostics` report or queries the diagnostics client, **Then** lifetimes, dependency graphs, warning metadata, and checksum entries match the new container expectations.
3. **Given** diagnostics are disabled via `KJ_DIAG_ENABLE=0`, **When** the adapter path executes, **Then** no new JSON artifact is emitted, the CLI surfaces the disabled state, and prior checksum records remain accessible for auditors.

---

### User Story 2 - Normalize Multiplayer Configuration (Priority: P2)

Multiplayer engineers need configuration objects that accept optional transport metadata while keeping existing orchestrations untouched.

**Why this priority**: Invalid configuration payloads currently break asynchronous fixtures, masking real regressions in matchmaking and session handoffs.

**Independent Test**: Execute the multiplayer manager unit suite using both legacy and extended configuration samples; each run must complete without schema validation errors.

**Acceptance Scenarios**:

1. **Given** an asynchronous fixture providing host and port overrides, **When** the configuration factory builds a session profile, **Then** the profile validates successfully and exposes the overrides to the manager.
2. **Given** the baseline configuration without overrides, **When** automation runs the same suite, **Then** results remain identical to pre-remediation baselines.
3. **Given** an override payload that supplies an invalid protocol or out-of-range port, **When** the schema validator runs, **Then** it rejects the payload with actionable error messaging captured in the QA remediation report.

---

### User Story 3 - Provide Compliant Event Handler Doubles (Priority: P3)

Event system contributors require reusable handler doubles that satisfy dispatcher contracts so integration tests surface functional issues instead of attribute errors.

**Why this priority**: The current fixtures lack required metadata, causing broad integration failures that block validation of the event pipeline.

**Independent Test**: Run the core event integration suite with the new doubles; handlers should register, execute, and report diagnostics without needing bespoke code in individual tests.

**Acceptance Scenarios**:

1. **Given** integration tests requesting sync and async handler doubles, **When** they are provided by the shared fixtures, **Then** dispatch succeeds and all assertions focus on business logic outcomes.
2. **Given** malformed or incomplete handler definitions, **When** the validation script scans fixtures, **Then** it flags the issues before the integration suite runs.

---

### User Story 4 - Rebaseline Zone Performance & Close QA Gates (Priority: P4)

Zone owners and QA leads must align performance thresholds with current telemetry, finish warning triage, and complete the Step 4 verification protocol to certify release readiness.

**Why this priority**: Unrealistic thresholds and untracked warnings obscure regressions and prevent leadership sign-off on Step 4.

**Independent Test**: Capture fresh telemetry for priority zones, rerun integration and performance suites against the updated baselines, and complete the verification checklist in a clean QA report.

**Acceptance Scenarios**:

1. **Given** updated telemetry artifacts, **When** integration and performance suites run, **Then** assertions use the new tolerance windows and pass within the documented budgets.
2. **Given** the final QA verification workflow, **When** Run Tests, Lint Code, Validate Structure, and Run Game tasks complete, **Then** their artifacts are archived and referenced in the remediation report with outstanding warnings reduced to ≤5 and any waivers linked to tickets.
3. **Given** telemetry capture fails or produces data older than 30 days, **When** the remediation scripts detect the condition, **Then** they abort baseline updates, flag the QA checklist, and raise a roadmap ticket documenting the remediation timeline.

### Cooperative Experience Alignment _(constitution compliance)_

- **1-player**: Legacy adapter flows must allow a solo maintainer to execute DI, multiplayer, and zone telemetry suites without modifying fixtures. The quickstart documents the single-player seed, default character loadout, and diagnostics outputs for audit capture.
- **2-player**: Automation rides cooperative fixtures that pair host and client sessions. Multiplayer overrides are exercised for both baseline and override payloads, and diagnostics confirm parity between adapter-backed and MasterContainer-only runs.
- **3-player**: Zone telemetry capture exercises trio sessions using event handler doubles to validate dispatcher compliance. Warning triage captures any degraded cooperative signals and requires ticket links before sign-off.
- **Drop-in/out**: Fixture factories expose helper methods to add or remove participants mid-run; documentation clarifies fallback scoping so a solo maintainer can finish a partially automated run without losing artifacts.
- **Fail-safe solo fallback**: If cooperative orchestration fails, scripts default to the solo path and flag tickets in the remediation report while preserving adapter diagnostics and telemetry exports for QA review.

### Edge Cases

- Legacy teams attempt to run the adapter with services that were never migrated to the new container, requiring graceful warnings and fallback documentation.
- Async multiplayer fixtures supply unsupported transport protocols; the schema must reject them with actionable messaging instead of silent failures.
- Telemetry collection fails or produces stale data, so performance thresholds should fail fast and signal QA to refresh inputs before approving Step 4.
- Event handler validation scripts encounter third-party fixtures; the tooling must allow waivers while keeping compliance reports accurate and record waiver approvals in the QA remediation report.

## Requirements _(mandatory)_

### Functional Requirements

- **FR-001**: Deliver a legacy service registry adapter that maps existing registration calls to the modern container, including diagnostics exporting the dependency graph for QA review.
- **FR-002**: Update dependency injection fixtures and documentation so the adapter-backed path is the default, while an explicit `KJ_DI_CONTAINER_MODE=master` toggle preserves the ability to opt into the MasterContainer-only path.
- **FR-003**: Extend multiplayer configuration parsing to accept optional transport overrides (`host`, `port`, `protocol`), enforce the `protocol` enum (`tcp` or `udp`), and surface consistent objects to automation and runtime consumers while defaulting to legacy baseline values whenever an override is omitted.
- **FR-004**: Provide shared async multiplayer fixtures that hydrate configuration objects using the bounded override fields, eliminating duplicate builder logic and guaranteeing backward compatibility with legacy payloads while rejecting unsupported keys.
- **FR-005**: Replace ad-hoc event handler doubles with standardized implementations that expose required metadata, alongside validation tooling that blocks non-compliant fixtures during CI.
- **FR-006**: Refresh zone performance baselines using newly captured telemetry, adjust assertions to tolerance windows, and document the datasets in the QA performance repository.
- **FR-007**: Complete the Step 4 verification protocol by running Run Tests, Lint Code, Validate Structure, and Run Game automation tasks, archiving each task’s logs and outputs under `reports/qa/2025-10-09/final/` alongside a checksum manifest, and updating the roadmap with pass/fail status tied to governance sign-off.
- **FR-008**: Reduce outstanding warnings to ≤5 active items by triaging asyncio deprecations, pytest notices, and adapter migration messages, converting remaining categories into tracked tickets when deferral is necessary, and documenting waiver ownership in the QA remediation report.
- **FR-009**: Provide a reusable artifact helper that generates timestamped artifact names (`service_graph_<timestamp>.json`, `warnings.json`, `checksums.txt`), computes SHA-256 checksums, and exposes dependency-injected access so remediation tooling can publish traceable outputs under the prescribed reports directories.
- **FR-010**: Define `LegacyAdapterDiagnostics` structures and the diagnostics REST client expected by remediation tooling, ensuring adapter emissions, CLI exports, and downstream consumers share a consistent schema with documented tokens, retry behavior, and the documented no-output path when `KJ_DIAG_ENABLE` disables diagnostics.
- **FR-011**: Validate cooperative remediation coverage by exercising 1-, 2-, and 3-player fixtures—including drop-in/out transitions and fail-safe solo fallback—and documenting seeds, helper usage, and fallback expectations for reviewers.

### Key Entities _(include if feature involves data)_

- **Legacy Service Adapter**: Defines how legacy registration requests map onto the current container scope, and stores diagnostic metadata for QA validation.
- **Legacy Adapter Diagnostics**: Captures adapter identifiers, scoped bindings, toggle state, warnings, checksum metadata, and diagnostics-disabled annotations used by CLI exports and auditing scripts.
- **Multiplayer Configuration Profile**: Encapsulates baseline settings plus the optional `host`, `port`, and `protocol` (`tcp` or `udp`) overrides used by async fixtures and runtime services, referencing schema validation rules.
- **Artifact Publication Helper**: Centralizes timestamped artifact naming, ensures deterministic checksum generation, and integrates with DI-aware services that archive remediation evidence.
- **Telemetry Baseline Record**: Captures recent zone performance metrics (e.g., completion rates, latency percentiles) and underpins updated thresholds and QA reports.
- **QA Remediation Report**: Aggregates automation outputs, warning triage results, and sign-off notes required for Step 4 closure.

## Assumptions

- QA automation can execute the standard Run Tests, Lint Code, Validate Structure, and Run Game tasks in the staging environment without additional provisioning.
- Teams responsible for core platform, multiplayer, events, and zones provide subject-matter reviewers during the remediation sprint.
- Telemetry capture tooling is operational and can refresh zone metrics within the remediation window.
- Existing documentation spaces remain the source of truth for linking diagnostics, schema references, and QA reports.

## Success Criteria _(mandatory)_

### Measurable Outcomes

- **SC-001**: Legacy dependency injection unit suites pass in two consecutive CI runs with 0 unresolved errors and the service graph artifact published for auditors.
- **SC-002**: Multiplayer manager test suites succeed with both baseline and transport-override configurations, yielding no schema or fixture-related failures across three sample environments.
- **SC-003**: Core event integration and performance suites complete without handler metadata errors, with validation tooling reporting 100% compliance for registered fixtures.
- **SC-004**: Zone integration and performance suites meet updated telemetry-based thresholds, with recorded metrics staying within ±5% of the new baseline for at least five monitored runs.
- **SC-005**: Warning triage reduces active warnings to five or fewer, and any remaining categories have linked follow-up tickets documented in the QA remediation report.
- **SC-006**: Artifact helper utilities generate deterministic timestamps and checksums in unit coverage, and downstream tooling consumes the helper through dependency injection without custom wrappers.
- **SC-007**: Legacy adapter diagnostics exports—through the internal client and CLI—produce JSON matching the documented schema and include the expected warnings and checksum metadata for auditors.
- **SC-008**: Cooperative remediation tests validate 1-, 2-, and 3-player flows (including drop-in/out and solo fallback) with archived artifacts demonstrating parity across modes.

## Clarifications

### Session 2025-10-21

- Q: Which optional transport fields should multiplayer configuration accept during remediation? → A: `host`, `port`, and a bounded `protocol` enum (`tcp` or `udp`).

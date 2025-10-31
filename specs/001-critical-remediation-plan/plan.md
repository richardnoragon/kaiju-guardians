# Implementation Plan: Critical Failure Remediation Plan Implementation

**Feature Branch**: `001-critical-remediation-plan`  
**Spec Reference**: `specs/001-critical-remediation-plan/spec.md`  
**Last Updated**: 2025-10-21  
**Plan Owner**: Core Platform & QA Automation (paired)

## Technical Context

| Area                    | Details                                                                                                                                                                                                         |
| ----------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Cooperative Impact      | Remediation restores deterministic Step 4 validation so 1–3 player cooperative regressions surface through legacy DI, multiplayer, and zone telemetry suites.                                                   |
| Dependency Injection    | Legacy adapter must proxy into `MasterContainer` while exporting diagnostics to `reports/di/service_graph_*.json` for auditors and documenting the disabled-path behavior when `KJ_DIAG_ENABLE=0`.              |
| Diagnostics & Artifacts | `LegacyAdapterDiagnostics` schema and the internal diagnostics REST client must align with CLI tooling while checksum-capable artifact helpers publish outputs.                                                 |
| Multiplayer Config      | Async fixtures will pass `host`, `port`, `protocol` overrides; schema must enforce `tcp`/`udp` enum and document rejection messaging.                                                                           |
| Event System            | Shared handler doubles must extend `EventHandlerBase`, expose `handler_name`, `supports_async`, `metadata`, and register through dispatcher factories.                                                          |
| Telemetry & Performance | Zones rely on fresh telemetry (<30 days) captured via `scripts/performance/collect_zone_metrics.py`; assertions use ±5% tolerance against new baselines.                                                        |
| Warning Governance      | QA triage targets ≤5 active warnings; remaining items require tickets in roadmap Step 4 tracker.                                                                                                                |
| Instrumentation Hooks   | Run Tests, Lint Code, Validate Structure, and Run Game outputs archived under `reports/qa/2025-10-09/final/` with `checksums.txt`, `warnings.json`, and CLI logs for traceability.                              |
| Documentation           | Updates span roadmap, DI architecture doc, multiplayer system design, event handler fixture guide, telemetry playbook, and QA remediation report, with roadmap changes queued for governance approval sign-off. |

## Constitution Check (Pre-Design)

| Principle                               | Compliance Notes                                                                                                             |
| --------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| Cooperative Experience Integrity        | Plan revalidates cooperative tests (legacy DI, multiplayer, zones) and logs parity evidence in QA report.                    |
| Deterministic Systems & QA Baselines    | All suites receive deterministic seeds/fixtures plus updated telemetry artifacts under `reports/`.                           |
| Architecture Integration Contracts      | Adapter, handlers, and fixtures register through DI container and dispatcher per governance.                                 |
| Performance & Accessibility Budget      | Zone baseline refresh enforces ≤16.7 ms avg, ≤18 ms P95; quickstart documents accessibility validation checklists.           |
| Documentation & Traceability Discipline | Each remediation change references roadmap cluster sections and archives artifacts in dated directories.                     |
| Engineering Constraints                 | Python 3.10+ / pytest alignment maintained; telemetry stored under `reports/`; configuration flows through provider schemas. |

## Phase 0 – Research Summary

See `research.md` for decisions on diagnostics format, telemetry sampling cadence, warning triage thresholds, and cooperative verification workflow. All prior unknowns resolved.

## Phase 1 – Design & Contracts

- `data-model.md` defines Legacy Service Adapter, Multiplayer Configuration Profile, Telemetry Baseline Record, and QA Remediation Report structures with validations and relationships.
- `contracts/remediation-openapi.yaml` captures service endpoints for diagnostics export, configuration validation, event handler auditing, and QA verification orchestration.
- `quickstart.md` instructs engineers on executing remediation tasks, running suites, and publishing artifacts.
- Agent context updated via `.specify/scripts/powershell/update-agent-context.ps1 -AgentType copilot` to include new telemetry and diagnostics vocabulary.

## Phase 2 – Implementation Outline

1. **Shared Artifact Utilities (Core Platform + QA Automation)**

   - Build the artifact helper providing timestamped naming, checksum calculation, and DI registration to standardize outputs referenced across remediation tasks.
   - Cover helper behavior with deterministic tests and document usage patterns in quickstart/architecture notes to unblock downstream phases.

2. **Legacy Adapter Delivery (Core Platform)**

   - Implement compatibility layer under `src/kaiju_guardians/core/dependency_injection/compat/` with logging to JSON diagnostics.
   - Define `LegacyAdapterDiagnostics` structures and implement the internal diagnostics REST client so adapter emissions, CLI tooling, and auditors share a consistent contract, including explicit handling when diagnostics are disabled.
   - Update DI fixtures and add adapter-focused unit tests + new adapter regression suite.
   - Switch remediation defaults so fixtures resolve through the adapter while a documented `KJ_DI_CONTAINER_MODE=master` toggle keeps the MasterContainer-only path available.
   - Document usage in architecture docs and quickstart.

3. **Multiplayer Configuration Normalization (Multiplayer Team)**

   - Extend dataclass/schema for override fields; add async fixture factory and tests.
   - Update validation messaging and ensure schema CLI script covers overrides.

4. **Event Handler Fixtures (Events Team)**

   - Create reusable doubles extending `EventHandlerBase`; integrate validation script into CI.
   - Replace existing fixtures across integration suites, document waiver approval workflows, and ensure QA remediation report captures any third-party fixture waivers.

5. **Zone Performance & QA Gates (Zones + QA)**

   - Collect fresh telemetry, update JSON baselines, and refactor tests to tolerance windows.
   - Execute warning triage to reach the ≤5 threshold, convert remaining warnings into tracked tickets, run the full automation matrix, archive outputs, and update roadmap.
   - Detect stale or failed telemetry captures, halt baseline publication, and raise roadmap tickets documenting remediation timelines before sign-off.

6. **Cooperative Coverage Hardening (Cross-Team)**
   - Extend integration suites to exercise 1-, 2-, and 3-player flows, including drop-in/out transitions and fail-safe solo fallback paths while verifying artifact helper outputs.
   - Document cooperative seeds, helper usage, and fallback guidance in quickstart materials and roadmap Step 4 notes so reviewers can validate constitution compliance.

## Risks & Mitigations

| Risk                                             | Impact                 | Mitigation                                                                             |
| ------------------------------------------------ | ---------------------- | -------------------------------------------------------------------------------------- |
| Adapter logging introduces performance overhead  | Slower unit suite runs | Use lazy diagnostics toggle and cap JSON size; document when to enable.                |
| Multiplayer overrides conflict with prod configs | Misconfigured sessions | Validate overrides against schema; add quickstart examples and guardrails in fixtures. |
| Telemetry capture unavailable in timeframe       | Baselines stale        | Schedule fallback capture window and flag gating checklists if data >30 days old.      |
| Warning triage exceeds sprint capacity           | QA gate slip           | Prioritize warnings by severity, convert lower impact to tickets with due dates.       |

## QA Gates & Validation

- Targeted pytest invocations for each cluster with `--maxfail=1`.
- Full matrix: Run Tests, Lint Code, Validate Structure, Run Game.
- Archive logs, coverage, and telemetry in `reports/qa/2025-10-09/final/`.
- Cooperative parity check: ensure 1–3 player flows exercised in legacy DI, multiplayer, and zone suites before sign-off.
- Warning threshold audit ensuring ≤5 active warnings with documented exceptions and linked tickets for any deferred items.

## Documentation & Traceability

- Roadmap Step 4 remediation section updated with pass/fail status and artifact links.
- Technical docs refreshed (`dependency_injection_system_design.md`, `multiplayer_system_design.md`, `event_handler_fixtures.md`, `temple_of_titans/temple_of_titans_guide.md`).
- QA remediation report compiled in `reports/qa/2025-10-09/verification.json` with checklist attachment.
- Change log entry created referencing branch `001-critical-remediation-plan` and roadmap clusters.
- Quickstart cross-references CLI commands and scripts required for reproducibility.

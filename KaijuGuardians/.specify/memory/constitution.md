<!--
Sync Impact Report
Version change: N/A → 1.0.0
Modified principles: New foundation (established v1.0.0)
Added sections: Non-Negotiable Engineering Constraints; Workflow & Quality Gates
Removed sections: None
Templates requiring updates:
	✅ .specify/templates/plan-template.md
	✅ .specify/templates/spec-template.md
	✅ .specify/templates/tasks-template.md
Follow-up TODOs: None
-->

# Kaiju Guardians Constitution

## Core Principles

### I. Cooperative Experience Integrity (NON-NEGOTIABLE)

- Every feature, spec, and plan MUST document how drop-in/out cooperative play functions for one to three players, including character role coverage and fail-safe solo fallbacks.
- Implementation MUST provide automated or manual acceptance tests that exercise cooperative flows (e.g., paired fixtures or QA checklist items) before a feature is considered complete.
- Changes that reduce cooperative parity require explicit sign-off from narrative, gameplay, and QA leads with a mitigation timeline captured in project docs.

### II. Deterministic Systems & QA Baselines

- Game systems MUST expose deterministic seeds or configuration toggles so unit, integration, performance, and telemetry tests can be repeated with identical results.
- New or modified features MUST land baseline data under `tests/` or `reports/` (e.g., performance snapshots, telemetry JSON) that the CI suite validates against drift.
- Any non-deterministic behavior MUST include instrumentation that records variance, plus guidance in the spec on how to interpret the results during reviews.

### III. Architecture Integration Contracts

- All code contributions MUST register services through the dependency injection container and publish/consume events via the core event dispatcher unless a documented exemption is approved.
- Contributors MUST document service lifetimes, threading expectations, and event payload contracts inside the related spec or module README before merge.
- Contract or API changes MUST ship with regression coverage (unit + integration) and update shared fixtures to keep downstream teams unblocked.

### IV. Performance & Accessibility Budget

- Features MUST preserve the 60 FPS frame target with ≤ 16.7 ms average frame time and ≤ 18 ms P95 in performance fixtures unless a signed waiver is attached to the plan.
- Input handling MUST remain ≤ 200 ms P95 end-to-end latency and comply with accessibility requirements (rebindable controls, color-safe UI cues) documented in `docs/`.
- Each spec MUST identify instrumentation hooks (logging, metrics, capture scripts) and tests MUST assert budget adherence or capture the variance and remediation plan.

### V. Documentation & Traceability Discipline

- Specs, plans, tasks, and relevant technical docs MUST be updated in the same change set that modifies code, ensuring every decision has a traceable reference.
- Feature work MUST cite the governing roadmap section or ticket and link to updated telemetry/performance reports inside the plan and follow-up docs.
- All approvals MUST confirm that documentation, changelog entries, and QA records reflect the shipped behavior before a release is tagged.

## Non-Negotiable Engineering Constraints

- Primary language is Python 3.10+ with pygame and the existing DI/event architecture; alternate runtimes require architecture lead approval recorded in the plan.
- Tests MUST execute via `pytest` with the standardized `tests/<type>/<priority>/<component>` hierarchy; new suites MUST keep this layout.
- Telemetry artifacts MUST live under `reports/` with dated directories and be referenced in specs and plans for traceability.
- Configuration MUST be loaded through the configuration provider and validated against existing schemas before runtime use.

## Workflow & Quality Gates

1. `/speckit.spec` defines user stories that map to independent cooperative scenarios and lists deterministic seeds and performance expectations.
2. `/speckit.plan` captures architecture integration points (DI registrations, event contracts), cooperative acceptance gates, and instrumentation tasks prior to implementation.
3. `/speckit.tasks` organizes work by user story, including baseline data capture, documentation updates, and cooperative QA checkpoints.
4. Reviews MUST verify principles, constraints, and documentation alignment before merge; blockers MUST be tracked with remediation owners and dates.
5. Releases MUST rerun the full test matrix (`make test`, `Run Tests`, `Validate Structure`, `Run Game`) and attach updated reports referenced by the roadmap.

## Governance

- This constitution supersedes conflicting process guidance. Amendments require consensus from Core Platform, Gameplay, QA Automation, and Production leads, plus documentation of the rationale in the roadmap.
- Semantic versioning governs constitution updates: MAJOR for incompatible process shifts, MINOR for new principles or sections, PATCH for clarifications.
- Ratification and amendments MUST be recorded with ISO dates. The `plan`, `spec`, and `tasks` templates MUST be reviewed for alignment each time the constitution changes.
- Compliance checks occur during code review and at release readiness reviews; unresolved violations block merges and release tagging.

**Version**: 1.0.0 | **Ratified**: 2025-10-21 | **Last Amended**: 2025-10-21

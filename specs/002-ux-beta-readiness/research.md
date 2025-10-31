# Research Log – UX/UI Beta Testing Readiness

## Telemetry Exporter Strategy

Decision: Implement a local UX session spooler that writes JSON artifacts under `reports/ux/telemetry/` and uses an `aiohttp` background client to batch-upload payloads to the analytics ingestion endpoint every 5 minutes (or immediately when the session ends).
Rationale: Matches the specification snippet that expects `session_{timestamp}.json` exports, keeps offline play functional, and leverages existing async dependencies without blocking the main loop. Batched uploads reduce request overhead while honoring the 15-minute freshness SLA.
Alternatives considered: Direct synchronous uploads on every event (risked frame hitches); integrating a third-party SDK (Sentry, Mixpanel) that would violate data residency constraints and complicate COPPA compliance.

## Visual Regression Harness

Decision: Adopt `pytest-regressions` with the image regression plugin to capture rendered Pygame surfaces for the main menu, settings, HUD, and dialogue screens at target resolutions.
Rationale: Plugin integrates with existing `pytest` tooling, stores golden images for automated comparison, and supports tolerance thresholds for minor rendering variance. Facilitates automated checks for FR-004 without custom harnesses.
Alternatives considered: Rolling a bespoke pixel diff utility (higher maintenance) or using snapshot libraries tied to web frameworks (e.g., Playwright), which do not fit the Pygame rendering pipeline.

## Cooperative Flow Definition

Decision: Document explicit 1–3 player flows covering host creation, local drop-in/out, and tutorial handoff, then author acceptance tests that exercise menu navigation → lobby setup → in-game state transitions with stubbed network latency.
Rationale: Ensures P1 constitution gate compliance and aligns with user stories demanding parity for cooperative parties. Provides deterministic scenarios for QA to measure the ≤30s onboarding metric.
Alternatives considered: Treating co-op as out-of-scope for this UX pass (would block readiness gate); deferring flows to networking team (risks mismatched UX expectations).

## Deterministic QA Baselines

Decision: Standardize seeded configurations via `config/test_profiles/ux_beta.yaml`, locking menu navigation scripts and tutorial completion macros, and publish baseline telemetry snapshots in `reports/ux/baselines/` for comparison.
Rationale: Guarantees reproducibility for the Independent Tests defined in the spec and satisfies P2 expectations for seeds and artifacts.
Alternatives considered: Relying on ad-hoc manual runs (non-deterministic) or reusing combat/performance seeds (do not cover UI paths).

## Integration Contracts & DI Registration

Decision: Introduce `ITelemetryCollector`, `ISettingsPersistence`, and `IAccessibilityProfileService` interfaces under `core/dependency_injection/interfaces`, register implementations in `master_container.py`, and emit events through the existing `core.events` bus for telemetry and feedback submissions.
Rationale: Keeps systems loosely coupled per constitution, allows mocking in tests, and supplies explicit DI touchpoints to document in the plan.
Alternatives considered: Directly instantiating concrete classes inside UI modules (breaks DI layering) or overloading existing save-system services (risks tight coupling and regression).

## Performance & Accessibility Instrumentation

Decision: Embed FPS and input latency probes using the existing `performance.telemetry_baseline` utilities, log accessibility toggles alongside metrics, and wire alerts when frame time exceeds 16ms or when accessibility variance is detected.
Rationale: Offers measurable hooks to satisfy P4 gate and success criteria SC-002/SC-006, reusing infrastructure already trusted by performance engineering.
Alternatives considered: Building a standalone profiler (duplication) or postponing instrumentation until after beta (leaves budget risk unmonitored).

## Documentation & Traceability Targets

Decision: Update or create the following documents as part of delivery—`docs/design/ui/design_system_v1.md`, `docs/technical/ui/responsive_layout_guide.md`, `docs/technical/accessibility/colorblind_support.md`, `docs/technical/tools/feedback_system_architecture.md`, and beta portal guides—plus append change summaries to `docs/next_steps_2025_10_22.md` and the release roadmap.
Rationale: Completes P5 gate by enumerating stakeholders’ reference material and ensures changes are traceable for creative director sign-off.
Alternatives considered: Documenting only in the feature spec (insufficient for cross-team consumption) or deferring updates to the beta launch checklist (would cause drift and violate constitution).

# Implementation Plan: UX/UI Beta Testing Readiness

**Branch**: `002-ux-beta-readiness` | **Date**: 2025-10-22 | **Spec**: specs/002-ux-beta-readiness/spec.md
**Input**: Feature specification from `specs/002-ux-beta-readiness/spec.md`

## Summary

Prepare the beta-ready UX/UI experience by consolidating telemetry capture, accessibility tooling, resilient settings persistence, and responsive layouts so QA and external testers can validate flows across desktop resolutions with auditable metrics.

## Technical Context

**Language/Version**: Python 3.10+ (Pygame CE stack)  
**Primary Dependencies**: pygame-ce, pygame-gui, aiohttp, jsonschema, pytest-regressions image plugin  
**Storage**: Local JSON/YAML configs plus session exports under `reports/ux/telemetry` with batched uploads  
**Testing**: pytest, pytest-cov, pytest-regressions image snapshots  
**Target Platform**: Desktop (Windows/macOS/Linux) with controller + keyboard parity  
**Project Type**: Desktop game (single project repository)  
**Performance Goals**: Maintain 60 FPS UI rendering; ≤30s from main menu to gameplay; telemetry export in ≤15 minutes  
**Constraints**: WCAG 2.1 AA compliance, COPPA consent logging, offline-safe settings fallback  
**Scale/Scope**: Beta cohort ≈100 testers across age 8–15 with multi-device coverage

## Constitution Check

_GATE: Must pass before Phase 0 research. Re-check after Phase 1 design._

- [x] **P1 – Cooperative Experience Integrity**: Co-op host/drop-in/out flows documented via acceptance tests covering menu → lobby → gameplay transitions.
- [x] **P2 – Deterministic Systems & QA Baselines**: Seeded UX beta profile and telemetry baselines defined in `config/test_profiles/ux_beta.yaml` and `reports/ux/baselines/`.
- [x] **P3 – Architecture Integration Contracts**: DI interfaces (`ITelemetryCollector`, `ISettingsPersistence`, `IAccessibilityProfileService`) registered with event-driven contracts.
- [x] **P4 – Performance & Accessibility Budget**: FPS/input latency probes plus accessibility variance logging wired to performance telemetry hooks.
- [x] **P5 – Documentation & Traceability**: Target documentation set enumerated (design system, accessibility guides, beta portal updates, roadmap changelog).

## Project Structure

### Documentation (this feature)

```text
specs/002-ux-beta-readiness/
├── plan.md              # Implementation planning (this file)
├── research.md          # Phase 0 research consolidation
├── data-model.md        # Phase 1 entity definitions
├── quickstart.md        # Phase 1 onboarding & runbook
├── contracts/           # Phase 1 API/event contracts
└── tasks.md             # Generated via /speckit.tasks (Phase 2)
```

### Source Code (repository root)

```text
src/kaiju_guardians/
├── core/
│   ├── events/
│   ├── gameloop/
│   └── state/
├── ui/
│   ├── menus/
│   ├── hud/
│   └── themes/
├── gameplay/
│   ├── tutorial/
│   └── objectives/
├── rendering/
│   └── accessibility/
├── save_system/
│   └── settings_manager.py
├── qa/
└── telemetry/ux/        # NEW: UX session metrics collectors & exporters

tests/
├── unit/ui/
├── unit/save_system/
├── unit/telemetry/
└── integration/ux/
```

**Structure Decision**: Extend existing single-project layout; introduce `telemetry/ux/` module, expand `ui/menus` and `ui/themes` for accessibility modes, and align tests under `tests/unit` + `tests/integration` mirrors.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
| --------- | ---------- | ------------------------------------ |
| _None_    | -          | -                                    |

## Status Log

- **2025-10-25 – Consent Flow Update**
  - Guardian evidence workflow now records UTC timestamps, hashes guardian identity/contact, and sanitises metadata prior to writing artifacts (`src/kaiju_guardians/beta/consent/guardian_verification.py`).
  - Unit coverage asserts the new digests and UTC requirements for enrollment approvals (`tests/unit/p0/beta/test_beta_enrollment_service__unit__v1.py`).
  - Consent evidence directory bootstrapped with guidance README to host hashed artifacts (`reports/ux/uploads/coppa/guardian_consents/README.md`).
  - Tasks T131–T133 completed and logged in `specs/002-ux-beta-readiness/fleeting_notes_tasks.md` with supporting test commands.
  - Verified via `python -m pytest tests/unit/p0/beta/test_beta_enrollment_service__unit__v1.py -q` and `python -m pytest tests/integration/beta/test_consent_pipeline__integration__v1.py -q`.
  - Follow-up resolved: COPPA retention/revocation policies captured in `docs/technical/privacy/coppa_compliance.md` (T138 complete).
- **2025-10-25 – Balance/Design Alignment**
  - Combat design leads confirmed revised damage behaviour is UI-neutral and does not require additional UX documentation.
  - Logged the decision in `docs/next_steps_2025_10_22.md` under the beta portal privacy notes and captured completion in `specs/002-ux-beta-readiness/fleeting_notes_tasks.md`.

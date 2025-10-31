# I. Introduction

The puropose of this file is to maintain a temporary checkpoint log that tracks all prerequisite items, dependencies, and action items that must be completed before advancing to the next sequential step in the tasks.md workflow, ensuring no critical requirements are overlooked and maintaining clear progress visibility throughout the task execution process.

## A. Unresolved Issues

### T034 – Marker suites emit deprecated websockets warnings

- **Status**: Known low-priority issue. The integration/visual/performance marker runs succeed, but Python 3.13 surfaces deprecation warnings from `websockets` 14.x (`WebSocketServerProtocol` and the `legacy` shim). No functional regressions observed.
- **Next step**: Track upstream upgrade guidance and plan a dependency bump (or local shim) before the warnings graduate to errors. Capture this follow-up under the Phase 2 tooling backlog.
- **Interim plan**: Continue running marker suites as needed; acknowledge warnings in CI until the dependency is updated.

## B. Next Steps

### Immediate follow-ups

- [ ] Schedule a full `python -m pytest -m integration` sweep once the websockets upgrade plan is in place, so the warning noise is resolved before nightly runs.
- [ ] Capture dashboard evidence (screenshots or exports) for the latest feedback/telemetry submissions and attach them to the QA tracker alongside manifest paths.
- [ ] Optional: rerun `python -m pytest -m visual --image-regression` with the SDL dummy driver after any asset baseline refresh (`python scripts/visual/capture_visual_baselines.py`).

### Nice-to-haves / on-demand

- [ ] Spot-check the motion preview UI in the live build to ensure shader and motion controller wiring still behaves as documented.
- [ ] When accessibility assets change, regenerate the visual baselines (T087–T089) and rerun the visual suite to guard against regressions.
- [ ] Keep an eye on the shared event log (`reports/ux/telemetry/test_run_events.log`) during future telemetry iterations to confirm new instrumentation remains structured.

## C. Future Steps

- Monitor the `websockets` roadmap and schedule a dependency bump (or patch) before the deprecated APIs are removed.
- Plan a documentation refresh cycle aligning the dashboard SOP with the newly published telemetry/feedback guides.
- Revisit Phase 6 consent telemetry injection (T134) now that US3 instrumentation is stable.
- all values meet the spec, i marked T161 as being completed. please continue with

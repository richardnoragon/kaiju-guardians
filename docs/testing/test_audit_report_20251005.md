# Kaiju Guardians Test Audit — October 5, 2025

## Overview

- Completed Step 3 dependency injection audit by migrating every Python test module into a priority-aware folder hierarchy (`tests/<type>/<priority>/<component>`).
- Catalogued 47 active test modules across unit, integration, performance, and end-to-end suites with consistent naming (`test_<component>__<test_type>__v1.py`).
- Executed `python -m pytest` on Windows 11 / Python 3.13.5 after the migration; collection now succeeds but 7 error clusters and 103 failing cases persist (unchanged behavioural regressions).
- Produced new metrics baseline to drive remediation planning, including priority distribution, top failure themes, and estimated effort per gap.

## Test Inventory Summary

| Test Type   | Priority | Modules | Notes                                             |
| ----------- | -------- | ------- | ------------------------------------------------- |
| Unit        | P0       | 12      | Core DI, combat, character, save system           |
| Unit        | P1       | 9       | Multiplayer, rendering, zone controls             |
| Unit        | P2       | 7       | Audio, puzzles, UI                                |
| Integration | P0       | 7       | Combat, DI/event system, multiplayer, save system |
| Integration | P1       | 3       | Character, puzzles, zones                         |
| Integration | P2       | 1       | Audio                                             |
| Performance | P0       | 1       | Event system latency/throughput                   |
| Performance | P1       | 2       | Combat, save system perf                          |
| Performance | P2       | 3       | Audio, configuration, zones                       |
| End-to-End  | P0       | 2       | Comprehensive & simplified scenario harness       |

Total tracked modules: **47**

## Execution Results (2025-10-05)

| Metric                | Value   |
| --------------------- | ------- |
| Total collected tests | 703     |
| Passed                | 632     |
| Failed                | 103     |
| Errors                | 7       |
| Warnings              | 37      |
| Runtime               | 59.17 s |

> **Environment**: Windows 11, Python 3.13.5, pytest 8.3.5 (strict mode), pygame + asyncio plugins enabled.

## Failure & Error Clusters

| Severity | Area                       | Representative Failures                                                                   | Primary Cause                                                                                      | Immediate Fix Recommendation                                                                                                                |
| -------- | -------------------------- | ----------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| P0       | Dependency Injection       | `tests/unit/p0/core/test_core_service_registry__unit__v1.py` resolving `IEventDispatcher` | Legacy `ServiceRegistry` no longer wired into `MasterContainer`; tests still target deprecated API | Add compatibility shim or retarget fixtures to `MasterContainer` entry points; estimate 2 engineer-days                                     |
| P0       | Async Multiplayer Fixtures | `tests/unit/p1/multiplayer/test_multiplayer_multiplayer_manager__unit__v1.py`             | Fixtures return `async_generator` objects without `@pytest_asyncio.fixture` or awaiting            | Convert fixtures to async fixtures with `@pytest_asyncio.fixture`, wrap managers with `async with`; ~3 days shared between multiplayer + QA |
| P0       | Event System Integration   | `tests/integration/p0/core/events/...`                                                    | Fixture returns async generator container; handlers expect structured objects                      | Refactor DI-backed fixtures to yield ready-to-use container instances; align with new event dispatcher API; ~3 days                         |
| P0       | Combat Integration         | `tests/integration/p0/combat/test_combat_combat_system__integration__v1.py`               | Abstract combat participants missing implementations after refactor                                | Provide concrete mock implementations or builder utilities; align with new combat factory; ~2 days                                          |
| P1       | Rendering System           | `tests/unit/p1/rendering/test_rendering_rendering_system__unit__v1.py`                    | Mock `pygame.Surface` objects incompatible with blit operations                                    | Replace with real `pygame.Surface` test doubles or stubbed surfaces; ~1 day                                                                 |
| P1       | Zone Manager               | `tests/unit/p1/zones/test_zones_zone_manager__unit__v1.py`                                | New zone workflow returns active instance; assertion expects `None`                                | Update assertions for new API semantics; ~0.5 day                                                                                           |
| P1       | Performance Benchmarks     | `tests/performance/p0/events/...`, `tests/performance/p1/save_system/...`                 | Benchmarks assume legacy thresholds                                                                | Rebaseline metrics with current engine performance; ~2 days with telemetry                                                                  |

## Coverage Gaps & Missing Workflows

| Gap                                                            | Impact                                    | Missing Coverage                                                             | Severity | Recommended Action                                                                 | ETA      | Owner             |
| -------------------------------------------------------------- | ----------------------------------------- | ---------------------------------------------------------------------------- | -------- | ---------------------------------------------------------------------------------- | -------- | ----------------- |
| Character input actions (`InputAction.JUMP`) missing from enum | Blocks player controller regression tests | Add enum entries + behavioural tests in `tests/unit/p0/character_system/...` | P0       | Update enum + controller tests; pair with design to confirm bindings               | 1 day    | Character Systems |
| Save system metadata verification failing (Godzilla owner)     | Save/load integrity risk                  | Need fixtures to seed canonical metadata before load                         | P0       | Extend integration fixtures to hydrate baseline save slots                         | 1.5 days | Save System       |
| Puzzle system lacks negative edge-case coverage                | Hard puzzle regressions undetected        | No tests for invalid difficulty, procedural seeding                          | P1       | Add new test module `test_puzzles_edge_cases__unit__v1.py` under `unit/p2/puzzles` | 2 days   | Puzzle Team       |
| UI system integration absent                                   | UI regressions unguarded                  | No integration/performance tests post rendering overhaul                     | P1       | Create `tests/integration/p1/ui/` suite covering HUD + overlays                    | 3 days   | UI Team           |
| Audio performance thresholds outdated                          | False negatives in perf suite             | Benchmarks pinned to pre-optimization values                                 | P2       | Recalibrate baseline using latest profiler capture                                 | 1 day    | Audio             |

## Configuration & Tooling Status

- `pyproject.toml` continues to govern discovery; no changes required for priority subfolders.
- Added `__init__.py` namespace markers to every priority folder to ensure Python import stability post-migration.
- Existing automation scripts referencing legacy paths (e.g., `scripts/setup/create_directories.py`) require updates to honour the new hierarchy.

## Recommended Next Steps

1. Patch DI fixtures (`ServiceRegistry` vs `MasterContainer`) and re-run P0 suites (`tests/unit/p0`, `tests/integration/p0`).
2. Update async fixtures (multiplayer + event system) to resolve generator misuse.
3. Rebaseline combat mocks and rendering test doubles to restore deterministic outcomes.
4. Capture new performance telemetry to reset thresholds before enabling perf gates.
5. Backfill gap coverage (puzzle edge cases, UI workflows) once critical regressions stabilise.

---

Prepared by: GitHub Copilot (AI QA Assistant)

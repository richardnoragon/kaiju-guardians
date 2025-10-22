# Research Summary – Critical Failure Remediation Plan Implementation

## Decision 1: Legacy Adapter Diagnostics Format

- **Decision**: Emit dependency graph diagnostics as JSON files under `reports/di/service_graph_<timestamp>.json`.
- **Rationale**: JSON aligns with existing DI tooling, supports automated diffing, and compresses well for archival.
- **Alternatives considered**: Markdown summaries (insufficient for tooling); Graphviz DOT exports (useful for visuals but larger and harder to diff).

## Decision 2: Telemetry Sampling Cadence

- **Decision**: Capture 30 Temple of Titans runs per telemetry refresh and compute P50/P90/P99 metrics stored in `reports/performance/zones/<date>/`.
- **Rationale**: Matches Step 4 roadmap guidance, provides statistically meaningful baselines, and keeps capture time manageable.
- **Alternatives considered**: 10-run samples (too noisy); continuous streaming (overkill for remediation timeline).

## Decision 3: Warning Triage Threshold

- **Decision**: Enforce ≤5 active warnings post-remediation with remaining items documented as tickets linked in QA report.
- **Rationale**: Provides measurable improvement while acknowledging unavoidable deprecations; aligns with SC-005.
- **Alternatives considered**: Zero-warning policy (unrealistic in sprint window); severity-weighted scoring (adds overhead without extra clarity).

## Decision 4: Cooperative Verification Workflow

- **Decision**: Use paired fixtures to execute 1-player and 3-player paths for legacy DI, multiplayer, and zone suites during the final matrix run.
- **Rationale**: Confirms parity demanded by constitution and surfaces regression deltas across cooperative scales.
- **Alternatives considered**: Single-player-only smoke tests (miss multi-player bugs); ad-hoc QA runs (lacks repeatability).

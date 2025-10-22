# Data Model – Critical Failure Remediation Plan Implementation

## Legacy Service Adapter

| Field                 | Type           | Description                                                | Validation                                                    |
| --------------------- | -------------- | ---------------------------------------------------------- | ------------------------------------------------------------- |
| `adapter_id`          | UUID           | Unique identifier for diagnostics and logging correlation. | Required; UUIDv4.                                             |
| `legacy_registration` | Dict[str, Any] | Original service registration call metadata.               | Must include `service_name`, `lifetime`.                      |
| `resolved_binding`    | Dict[str, Any] | Mapping to MasterContainer binding details.                | Must include `binding_name`, `scope`.                         |
| `diagnostics_enabled` | bool           | Flags whether adapter emits JSON diagnostics.              | Default `False`; must remain deterministic via config toggle. |
| `warnings`            | List[str]      | Captured compatibility warnings for QA review.             | Each warning ≤256 chars.                                      |

### Relationships & Links (Adapter)

- Associates with **QA Remediation Report** entries for auditing adapter migrations.
- Emits diagnostics stored under `reports/di/service_graph_<timestamp>.json`.

## Multiplayer Configuration Profile

| Field               | Type           | Description                                       | Validation                                                      |
| ------------------- | -------------- | ------------------------------------------------- | --------------------------------------------------------------- |
| `session_id`        | UUID           | Identifies multiplayer test session.              | Required; UUIDv4.                                               |
| `base_config`       | Dict[str, Any] | Schema-validated baseline config payload.         | Must match `config/multiplayer/multiplayer_config.schema.json`. |
| `host_override`     | Optional[str]  | Optional host override provided by async fixture. | If set, validate IPv4/IPv6 or hostname ≤255 chars.              |
| `port_override`     | Optional[int]  | Optional port override.                           | If set, 1–65535 range.                                          |
| `protocol_override` | Optional[str]  | Optional protocol override.                       | If set, must be `tcp` or `udp`.                                 |
| `source_fixture`    | str            | Fixture or factory name generating the profile.   | Required; matches namespace path.                               |

### Relationships & Links (Multiplayer)

- Consumed by multiplayer manager tests and runtime constructors.
- Validation results recorded in **QA Remediation Report** diagnostics.

## Telemetry Baseline Record

| Field           | Type             | Description                                                          | Validation                                             |
| --------------- | ---------------- | -------------------------------------------------------------------- | ------------------------------------------------------ |
| `zone_id`       | str              | Identifier for zone (e.g., `temple_of_titans`).                      | Required; kebab-case.                                  |
| `capture_date`  | date             | Date telemetry captured.                                             | Must be within 30 days of QA sign-off.                 |
| `runs`          | int              | Number of telemetry runs recorded.                                   | Must equal 30.                                         |
| `metrics`       | Dict[str, float] | Aggregated metrics keyed by statistic (e.g., `completion_rate_p90`). | Each entry includes P50, P90, P99 keys; tolerance ±5%. |
| `source_report` | str              | Relative path to artifact within `reports/performance/zones/`.       | Must exist in repo.                                    |

### Relationships & Links (Telemetry)

- Referenced by zone integration and performance suites for assertions.
- Linked in QA remediation report for traceability.

## QA Remediation Report

| Field                  | Type      | Description                                                          | Validation                                           |
| ---------------------- | --------- | -------------------------------------------------------------------- | ---------------------------------------------------- |
| `report_id`            | UUID      | Unique identifier per remediation cycle.                             | Required; UUIDv4.                                    |
| `cycle_date`           | date      | Date of QA verification completion.                                  | Must match artifact directory date.                  |
| `clusters_closed`      | List[str] | Cluster identifiers resolved (e.g., `cluster_1_di`).                 | Must include all four roadmap clusters.              |
| `automation_artifacts` | List[str] | Paths to Run Tests, Lint Code, Validate Structure, Run Game outputs. | Each path must exist under `reports/qa/2025-10-09/`. |
| `outstanding_warnings` | int       | Count of remaining warnings after triage.                            | Must be ≤5 paired with ticket references.            |
| `tickets`              | List[str] | Linked follow-up ticket IDs for deferred items.                      | Required if `outstanding_warnings` > 0.              |

### Relationships & Links (QA Report)

- Aggregates diagnostics from other entities for final Step 4 verification.
- Referenced in roadmap update summary and quickstart checklist.

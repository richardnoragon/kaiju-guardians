# Quickstart – Critical Failure Remediation Plan Implementation

1. **Prepare environment**

   - Activate project virtualenv and ensure dependencies from `requirements-dev.txt` are installed.
   - Export `SPECIFY_FEATURE=001-critical-remediation-plan` to align tooling.

2. **Run legacy adapter suite**

   - Execute `pytest tests/unit/p0/core/test_core_service_registry__unit__v1.py --maxfail=1 -q`.
   - Confirm container mode defaults to the adapter path. Override with `KJ_DI_CONTAINER_MODE=master` when validating the MasterContainer-only flow.
   - With `KJ_DIAG_ENABLE=1`, run `python scripts/diagnostics/export_legacy_adapter_diagnostics.py --adapter-id <uuid>` to emit `reports/di/service_graph_<timestamp>.json` and capture the checksum printed by the CLI.
   - Re-run with `KJ_DIAG_ENABLE=0`; the CLI surfaces the disabled state and leaves prior artifacts untouched for auditors.
   - (Optional) Append `--emit-remote` to call the internal diagnostics API and archive the returned `reportPath` for the remediation checklist.

3. **Validate multiplayer configuration overrides**

   - Run `pytest tests/unit/p1/multiplayer/test_multiplayer_multiplayer_manager__unit__v1.py -q`.
   - Invoke `python scripts/validation/validate_multiplayer_config.py --include-overrides --output-dir reports` to emit `reports/qa/multiplayer/configuration/multiplayer_config_<timestamp>.json` along with checksum metadata.
   - Provide a custom payload with `--config <path>` when validating fixture-generated overrides; the CLI enforces `config/multiplayer/multiplayer_config.schema.json`.

4. **Verify event handler fixtures**

   - Execute `pytest tests/integration/p0/core/events/ -q` to exercise sync and async doubles.
   - Run `python scripts/validation/scan_event_handler_fixtures.py --strict` and ensure zero violations; persist the JSON output to `reports/qa/2025-10-09/final/handler_validation.json` for auditors.
   - If a third-party fixture requires a waiver, supply `--waiver <path>` and update `docs/technical/architecture/event_handler_fixtures.md` with the approval reference.

5. **Refresh zone telemetry**

   - Run `python scripts/performance/collect_zone_metrics.py --zone temple_of_titans --runs 30 --output reports/performance/zones/2025-10-09/`.
   - Update test baselines and confirm `pytest tests/integration/p1/zones/ tests/performance/p0/zones/ --durations=25` passes.

6. **Execute full QA matrix**

   - `python -m pytest` (Run Tests task)
   - `pylint src/kaiju_guardians` (Lint Code task)
   - `python scripts/validation/validate_all.py` (Validate Structure task)
   - `python -m kaiju_guardians --debug --windowed` (Run Game smoke)

7. **Archive artifacts**
   - Use the artifact helper to copy task outputs to `reports/qa/2025-10-09/final/`, generating `checksums.txt` and updating `warnings.json`.
   - Update roadmap section (pending governance approval) and QA remediation report with pass/fail notes and ticket links.

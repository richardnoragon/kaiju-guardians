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

   **Cooperative Multiplayer Workflows**:

   The adapter-backed DI container supports cooperative multiplayer scenarios (1-3 players) with deterministic seed-based initialization and automatic solo fallback.

   **Cooperative Seeds**:

   - Generate deterministic multiplayer sessions using `--coop-seed <seed>` flag
   - Seed format: 8-character alphanumeric (e.g., `ABC12345`)
   - Identical seeds across clients ensure synchronized DI state
   - Example: `python scripts/diagnostics/export_legacy_adapter_diagnostics.py --adapter-id <uuid> --coop-seed ABC12345`

   **Participant Drop-In/Out**:

   - Drop-in: Players joining after session start receive snapshot of current adapter state
   - Drop-out: Players leaving do not disrupt remaining participants; services remain registered
   - Session continues with remaining player count (3 → 2 → 1)
   - Diagnostic artifacts track participant changes with timestamps

   **Solo Fallback**:

   - When last cooperative player disconnects, session automatically reverts to solo mode
   - Adapter preserves diagnostic and telemetry artifacts from cooperative phase
   - Solo player retains all progress from cooperative session
   - Fallback occurs within 100ms with no visible interruption
   - Example verification: `pytest tests/integration/p0/core/test_cooperative_drop_in_out_fallback__integration__v1.py`

   **Testing Cooperative Flows**:

   ```powershell
   # Test 1-player (solo)
   pytest tests/integration/p0/core/test_cooperative_adapter_parity__integration__v1.py -k "test_1_player"

   # Test 2-player cooperative
   pytest tests/integration/p0/core/test_cooperative_adapter_parity__integration__v1.py -k "test_2_player"

   # Test 3-player cooperative (max)
   pytest tests/integration/p0/core/test_cooperative_adapter_parity__integration__v1.py -k "test_3_player"

   # Test drop-in/out transitions
   pytest tests/integration/p0/core/test_cooperative_drop_in_out_fallback__integration__v1.py
   ```

   **Expected Artifacts**:

   - `reports/di/service_graph_coop_<seed>_<timestamp>.json` (cooperative sessions)
   - `reports/di/participant_transition_<timestamp>.json` (drop-in/out events)
   - `reports/telemetry/coop_fallback_<timestamp>.json` (solo fallback metrics)

3. **Validate multiplayer configuration overrides**

   - Run `pytest tests/unit/p1/multiplayer/test_multiplayer_multiplayer_manager__unit__v1.py -q`.
   - Invoke `python scripts/validation/validate_multiplayer_config.py --include-overrides --output-dir reports` to emit `reports/qa/multiplayer/configuration/multiplayer_config_<timestamp>.json` along with checksum metadata.
   - Provide a custom payload with `--config <path>` when validating fixture-generated overrides; the CLI enforces `config/multiplayer/multiplayer_config.schema.json`.

4. **Verify event handler fixtures**

   - Execute `pytest tests/integration/p0/core/events/ -q` to exercise sync and async doubles.
   - Run `python scripts/validation/scan_event_handler_fixtures.py --strict` and ensure zero violations; persist the JSON output to `reports/qa/2025-10-09/final/handler_validation.json` for auditors.
   - If a third-party fixture requires a waiver, supply `--waiver <path>` and update `docs/technical/architecture/event_handler_fixtures.md` with the approval reference.

5. **Refresh zone telemetry**

   **Purpose**: Capture fresh performance baselines for regression detection and Step 4 closure.

   **Telemetry Collection**:

   ```powershell
   # Collect 30-run telemetry for Temple of Titans
   python scripts/performance/collect_zone_metrics.py `
       --zone temple_of_titans `
       --runs 30 `
       --output reports/performance/zones/2025-10-09/
   ```

   **Expected Output**:

   - Artifact: `reports/performance/zones/2025-10-09/telemetry_temple_of_titans_<date>.json`
   - Checksum: `telemetry_temple_of_titans_<date>.json.sha256`
   - Console displays P50/P90/P99 percentiles for key metrics

   **Baseline Update**:

   1. Review captured telemetry metrics
   2. Copy P90 values to `tests/data/performance/zones/temple_of_titans_baseline.json`
   3. Set tolerance windows (±5% recommended)
   4. Document baseline update date and source report

   **Validation**:

   ```powershell
   # Run integration and performance tests with updated baselines
   pytest tests/integration/p1/zones/ tests/performance/p0/zones/ --durations=25
   ```

   **Success Criteria**:

   - All tests pass with updated baselines
   - Metrics within ±5% tolerance windows
   - No performance regressions detected
   - Telemetry artifact and checksum saved

6. **Execute full QA matrix**

   **Purpose**: Validate remediation implementation across all automation gates.

   **Test Suite** (Run Tests):

   ```powershell
   # Full test suite execution
   python -m pytest
   ```

   - **Expected**: All tests pass or only waived failures
   - **Artifacts**: Capture test results to `reports/qa/2025-10-09/final/test_results.xml`
   - **Success Criteria**: Zero unwaived failures, warnings ≤5

   **Lint Check** (Lint Code):

   ```powershell
   # Run pylint on source code
   pylint src/kaiju_guardians --output-format=text | Tee-Object -FilePath reports/qa/2025-10-09/final/lint_output.txt
   ```

   - **Expected**: No errors, warnings within threshold
   - **Artifacts**: Save lint output for auditors
   - **Success Criteria**: Lint score ≥8.0/10, no blocking issues

   **Structure Validation** (Validate Structure):

   ```powershell
   # Validate project structure and naming
   python scripts/validation/validate_all.py | Tee-Object -FilePath reports/qa/2025-10-09/final/validation_output.txt
   ```

   - **Expected**: All validation checks pass
   - **Artifacts**: Validation report with pass/fail status
   - **Success Criteria**: Zero structural violations

   **Game Smoke Test** (Run Game):

   ```powershell
   # Run game in debug windowed mode for smoke testing
   python -m kaiju_guardians --debug --windowed 2>&1 | Tee-Object -FilePath reports/qa/2025-10-09/final/game_smoke_output.txt
   ```

   - **Expected**: Game launches, main menu displays, no crashes
   - **Artifacts**: Capture startup logs and debug output
   - **Success Criteria**: Clean startup, all systems initialize, no errors
   - **Manual Verification**: Click through main menu, start game, pause, exit

   **Parallel Execution** (Optional):

   ```powershell
   # Run automation tasks via Makefile
   make test lint validate
   ```

7. **Archive artifacts**

   **Purpose**: Consolidate QA artifacts for governance review and Step 4 sign-off.

   **Artifact Collection**:
   Gather outputs from QA matrix execution:

   - `test_results.xml` - Test suite results
   - `lint_output.txt` - Lint checker output
   - `validation_output.txt` - Structure validation results
   - `game_smoke_output.txt` - Game startup logs
   - `telemetry_temple_of_titans_<date>.json` - Zone performance telemetry
   - `service_graph_<timestamp>.json` - DI diagnostics (from Step 2)
   - `multiplayer_config_<timestamp>.json` - Multiplayer validation (from Step 3)
   - `handler_validation.json` - Event handler validation (from Step 4)

   **Checksum Generation**:

   ```powershell
   # Generate checksums for all artifacts
   Get-ChildItem reports/qa/2025-10-09/final/*.{json,txt,xml} | ForEach-Object {
       $hash = (Get-FileHash $_.FullName -Algorithm SHA256).Hash
       "$hash  $($_.Name)" | Out-File -Append -FilePath reports/qa/2025-10-09/final/checksums.txt
   }
   ```

   **Warning Triage**:

   ```powershell
   # Generate warning triage summary (Task T044)
   python scripts/qa/triage_warnings.py `
       --test-output reports/qa/2025-10-09/final/test_results.xml `
       --lint-output reports/qa/2025-10-09/final/lint_output.txt `
       --output reports/qa/2025-10-09/final/warnings.json
   ```

   **QA Remediation Report**:

   ```powershell
   # Generate final verification report (Task T041)
   python scripts/qa/generate_remediation_report.py `
       --cycle-date 2025-10-09 `
       --artifacts-dir reports/qa/2025-10-09/final `
       --warnings <count> `
       --tickets KG-123,KG-456 `
       --output reports/qa/2025-10-09/verification.json
   ```

   **Roadmap Update**:

   - Update `docs/development/analysis/roadmap_update_summary.md` Step 4 section
   - Document remediation status for all four clusters
   - Link to verification report and artifacts
   - Capture governance approval once obtained

   **Final Checklist**:

   - [ ] All QA matrix tasks executed and passed
   - [ ] Telemetry baselines refreshed and validated
   - [ ] Artifacts archived in `reports/qa/2025-10-09/final/`
   - [ ] Checksums generated for all artifacts
   - [ ] Warning count ≤5 or tickets linked for deferrals
   - [ ] QA remediation report generated
   - [ ] Roadmap Step 4 section updated
   - [ ] Ready for governance approval

   **Success Criteria**:

   - Zero unwaived test failures
   - Lint score ≥8.0/10
   - Structure validation passes
   - Game smoke test succeeds
   - Warning count ≤5
   - All artifacts checksummed
   - Remediation report complete

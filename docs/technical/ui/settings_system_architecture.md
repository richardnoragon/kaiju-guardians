# Settings System Architecture

## Purpose and Scope

- Document the interplay between the settings persistence layer and the UX telemetry capture stack introduced in tasks T030/T031.
- Highlight diagnostic surfaces that help designers verify that changes to settings propagate through the UX dashboards.

## Core Services

- `SettingsManager` persists player-facing settings with checksum validation, rotating backups, and event history.
- `SessionTracker` records gameplay session metadata and exports session files to `reports/ux/telemetry`.
- `TelemetryExporter` handles JSON export, maintaining directory hygiene and timestamped artifacts.
- `UXTelemetryCollector` aggregates live UX signals (menu interactions, tutorial pacing, etc.) and relays them to the exporter.
- All services are registered in `MasterContainer` with singleton lifetime so they share state across the UI flow.

## Registration Flow

1. `MasterContainer._register_settings_and_telemetry_services()` wires the services together during container bootstrap.
2. The exporter is constructed first so downstream services can flush metrics immediately.
3. `SessionTracker` is supplied to the exporter for session-level metadata linking.
4. `UXTelemetryCollector` receives the exporter, tracker, and a factory for `SettingsManager` so it can query settings context when bundling events.
5. `SettingsManager` registers a change listener that forwards every persistence event to the container logger for audit traces.

## Event Surfaces

- `SettingsManager` emits structured events (`config_loaded`, `save_completed`, `listener_added`, `backup_created`, `restore_attempt`) that are appended to its event history and logged via the container.
- `SessionTracker` raises `session_started`, `menu_transition_recorded`, `settings_change_recorded`, `tutorial_completion_recorded`, `satisfaction_prompt_recorded`, and `session_finished`; these are captured by `_on_session_event` inside the container and logged for debugging.
- `UXTelemetryCollector` synthesises events (menu transitions, settings deltas, tutorial completions, satisfaction prompts) with metric payloads that the exporter writes to disk.
- Combined logging ensures designers can reconstruct a full timeline by correlating console logs with the telemetry artifacts.

### Menu and Settings Telemetry Events

| Event                          | Origin           | Description                                                                                                                               |
| ------------------------------ | ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `menu_transition_recorded`     | `SessionTracker` | Captures the navigation action (`target`), originating view, result view, duration, and callback metadata.                                |
| `settings_change_recorded`     | `SessionTracker` | Stores before/after snapshots for the affected settings category alongside the changed attribute and outcome (`value`, `reset`, `error`). |
| `tutorial_completion_recorded` | `SessionTracker` | Records the tutorial duration in milliseconds for onboarding validation.                                                                  |
| `satisfaction_prompt_recorded` | `SessionTracker` | Logs when satisfaction prompts fire and whether a response was collected, updating `satisfaction_rating` when provided.                   |
| `overlay_toggled`              | `DebugOverlay`   | Documents debug HUD visibility changes so QA can correlate FPS/input latency captures with telemetry exports.                             |

## Main Menu Wiring Overview

The beta navigation stack wires menu actions to the telemetry and settings services in a predictable sequence:

```text
MainMenu.button_pressed
  -> GameModeRuntime.launch_* (story / arcade / tutorial / settings)
   -> SettingsManager.load_settings()  # primes runtime snapshot
   -> UXTelemetryCollector.start_session() if needed
   -> SessionTracker.menu_transition_recorded
  -> (settings only) SettingsMenu.show() -> SettingsManager.save_settings() + SessionTracker.settings_change_recorded
   -> (tutorial) TutorialSequence.run() -> record_tutorial_completion()
```

Key wiring notes:

- The runtime caches the active `SettingsMenu` instance so `MainMenu` can surface it via `get_settings_menu()`, ensuring the same telemetry collector observes both navigation and settings deltas.
- Integration tests (`tests/integration/ux/test_menu_navigation__integration__v1.py` and `test_settings_persistence__integration__v1.py`) attach the shared `record_test_event` logger to the menu callbacks. This writes step-by-step breadcrumbs to `reports/ux/telemetry/test_run_events.log`, allowing designers to cross-reference UI events with exported telemetry metrics.
- Settings persistence flows (`SettingsMenu` → `SettingsManager.save_settings`) immediately update the active profile and emit `settings_change_recorded`, which the exporter serialises alongside the session snapshot for troubleshooting.

## Data Integrity and Recovery

- Every write to `SettingsManager` produces a checksum and a rotated backup. If corruption is detected on load, the manager attempts to restore from the newest viable backup before escalating.
- Telemetry exports are atomic per file; the exporter writes to a temporary file and renames on completion, preventing partial data writes.
- The output directory (`reports/ux/telemetry`) is created during container bootstrap to guarantee the exporter has a valid target.

## Diagnostics Workflow

- To inspect recent settings activity, call `SettingsManager.get_event_history()` or read the container logs filtered by `Settings event`.
- Telemetry artifacts are timestamped `session_<UTC_ISO>.json`. Designers can diff adjacent files to verify the impact of settings tweaks on UX metrics.
- Each telemetry artifact now includes `menu_transitions`, `settings_change_events`, and `satisfaction_prompt_events` arrays so investigators can correlate UI interactions, before/after snapshots, and survey responses without replaying a session.
- When reproducing issues, keep the `reports/ux/telemetry` directory and the Settings event log together; they form a coherent audit trail.

## Extension Points

- Additional telemetry collectors can follow the same registration pattern: resolve `TelemetryExporter`, subscribe to `SessionTracker`, and register optional settings listeners for richer context.
- Settings migrations can hook into `SettingsManager.add_change_listener` to reformat legacy keys while reusing the existing backup strategy.
- Consider shipping a lightweight CLI that summarises telemetry batches and highlights settings deltas for QA once the dataset grows.

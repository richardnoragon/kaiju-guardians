# Motion Reduction Guide

## Feature Summary

Motion reduction enables accessibility reviewers to dampen camera movement, particle intensity, and animation speed. The implementation is centralised in `rendering/motion_controller.py` and exposes three discrete levels: `off`, `reduced` (0.6x), and `minimal` (0.35x). Every change is recorded through `MotionControllerEvent` so automation and manual QA can reconcile runtime adjustments.

## Runtime Flow

1. `GameModeRuntime` instantiates a shared `MotionController` and binds it to the accessibility profile service when the settings menu opens.
2. The accessibility tab toggles the controller via the motion reduction dropdown. Selecting a new level emits `level_changed` with previous/current states and the associated scale factor.
3. Subsystems subscribe to the controller through `add_listener`, receiving callbacks whenever reduction levels change. The same listener IDs are used for teardown to avoid dangling references during scene transitions.
4. Telemetry snapshots include the active reduction level, allowing exports to report whether motion mitigation was active during gameplay.

## Testing Strategy

- Unit tests in `tests/unit/rendering/accessibility/test_profile_service__unit__v1.py` confirm profile persistence and telemetry hooks when levels change.
- Integration coverage is provided by `tests/integration/ux/test_accessibility_runtime_toggles__integration__v1.py`, which validates dropdown interactions, telemetry snapshots, and runtime state transitions.
- Visual regressions capture related accessibility context alongside colorblind baselines to highlight the accessibility state when frames were generated.

## Troubleshooting

- If motion reduction appears to have no effect, confirm listeners are registered via `MotionController.get_event_history()` and that the most recent event includes the expected `factor` value.
- Validate that `SettingsManager` persisted the new level by reloading the accessibility profile and checking `motion_reduction_level`.
- Use the event log (`reports/ux/telemetry/test_run_events.log`) to correlate automated test runs with controller state changes; integration tests record listener counts and export file paths for traceability.

## Operational Checklist

- [ ] Document new listeners that depend on motion reduction to keep teardown logic accurate.
- [ ] Refresh integration tests when adding levels or adjusting scale factors.
- [ ] Capture telemetry exports after major changes to ensure snapshots include the expected level.

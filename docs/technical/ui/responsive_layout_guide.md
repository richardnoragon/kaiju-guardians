# Responsive Layout Guide

## Target Resolutions

The UX beta milestone guarantees deterministic layouts at the following desktop resolutions:

- 1280×720 (baseline validation target)
- 1920×1080 (standard full HD)
- 2560×1440 (mid-tier high DPI monitors)
- 3840×2160 (4K reference)

The visual regression suite `tests/visual/test_resolution_layouts__visual__v1.py` renders the main menu at each resolution and compares frames against baselines stored alongside the test (`tests/visual/test_resolution_layouts__visual__v1/resolution_layout_<width>x<height>.png`). Any pixel drift above the configured threshold (1.5%) will fail the test, ensuring responsive anchors remain within spec.

## Layout Strategy

1. `MainMenu` constructs panels using proportional offsets (`resolution[0] // 2`, etc.) so primary navigation stays centered regardless of display size.
2. Tabbed panes and placeholder overlays are sized relative to the active resolution. UI elements rely on `pygame_gui` layout updates processed during the render loop to maintain consistent spacing.
3. Text scaling operates independently of resolution. Accessibility tests (`test_text_scaling__visual__v1.py`) assert that typographic adjustments preserve padding and alignment when combined with resolution shifts.

## Baseline Management

- Run `python scripts/visual/capture_visual_baselines.py` (or `python -m pytest tests/visual/test_resolution_layouts__visual__v1.py --image-regression --force-regen`) after making layout or theme changes. This regenerates baseline PNGs for every resolution.
- Capture events (`resolution_visual_frame_captured`) are logged in `reports/ux/telemetry/test_run_events.log` with the frame shape and resolution, providing traceability for CI triage.
- Store regenerated baselines in version control alongside the related change so reviewers can inspect diffs.

## Manual Verification Checklist

- [ ] Launch the build using `--profile ux_beta` and manually inspect each resolution to validate animation pacing and focus states.
- [ ] Exercise accessibility toggles while resizing to confirm layout reflows gracefully with larger fonts and shaders.
- [ ] Document any temporary layout deviations in `docs/beta/known_issues.md` so beta coordinators can communicate workarounds.

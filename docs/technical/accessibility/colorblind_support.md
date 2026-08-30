# Colorblind Support

## Overview

The accessibility profile exposes colorblind filtering that mirrors the Beta design targets while maintaining telemetry traceability. Runtime rendering uses adaptive shader transforms that remap RGB channels before surfaces reach the final blit stage. The implementation is designed for deterministic output so visual regression baselines can be captured and reviewed in CI.

## Colorblind Modes

| Mode         | Description                                                                 | Notes                                       |
| ------------ | --------------------------------------------------------------------------- | ------------------------------------------- |
| Off          | Pass-through rendering; used for baseline comparisons.                      | Default profile setting.                    |
| Protanopia   | Red-weak simulation that preserves relative luminance in UI elements.       | Uses Brettel/Vienot coefficients.           |
| Deuteranopia | Green-weak simulation tuned for menu readability.                           | Matches accessibility QA palette.           |
| Tritanopia   | Blue-weak simulation with emphasis on accent preservation.                  | Validated against UX art direction targets. |
| Monochrome   | Full grayscale conversion for testers requiring maximum contrast stability. | Shares event logging with other modes.      |

All transforms are defined in `colorblind_shaders.py` and can be invoked through `ColorblindShader` or the functional helpers `apply_color_transform` and `apply_palette_transform`. Each transform records structured events so diagnostics can be correlated with telemetry exports.

## Runtime Usage

1. The accessibility profile service owns a `ColorblindShader` instance and keeps it in sync with profile updates. When colorblind mode changes, the shader event log records `shader_mode_changed` alongside before/after modes.
2. UI surfaces that require palette verification should use `ColorblindShader.apply_surface(surface)` to produce transformed copies. The helper leverages `pygame.surfarray` with NumPy for predictable results.
3. Accessibility toggles in the settings menu dispatch profile updates immediately. `GameModeRuntime` binds the updated profile to the telemetry collector so exported sessions include an accessibility snapshot for each change.

## Testing and Baselines

- Visual regression baselines live alongside the test (`tests/visual/test_accessibility_modes__visual__v1/accessibility_mode_<mode>.png`). Refresh them with `python scripts/visual/capture_visual_baselines.py` or `python -m pytest -m visual --image-regression` after shader updates.
- The test harness logs `accessibility_mode_visual_frame_captured` events (mode and frame shape) to `reports/ux/telemetry/test_run_events.log`, making it easy to trace when baselines were regenerated.
- Use `scripts/validation/validate_wcag_contrast.py --theme high-contrast` whenever palette adjustments occur; the script verifies WCAG 2.1 AA thresholds and highlights any failing pairs.

## Operational Checklist

- [ ] Confirm shader event history is exported with telemetry payloads when reviewers toggle modes.
- [ ] Refresh visual baselines (`pytest --image-regression --force-regen`) when shader coefficients or sample palettes change.
- [ ] Attach contrast validation output to QA sign-off records after each accessibility iteration.
- [ ] Update this guide when new modes or shader optimisations are introduced.

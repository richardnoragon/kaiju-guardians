# UI Rendering Optimization Overview

## Baseline Metrics

- Latest baseline:
  `reports/ux/baselines/ui_render_baseline_20251031T143637Z.json`
- Capture command:
  - `python -m scripts.performance.collect_ux_baselines --presets`
    `settings_menu --runs 30 --frames 240 --warmup-frames 60 --resolutions`
    `1280x720 1920x1080 --headless`
- Key outcomes (settings menu):
  - 1280x720 mean frame time: 0.66 ms, p95: 2.03 ms, over-budget: 0%
  - 1920x1080 mean frame time: 2.03 ms, p95: 3.88 ms, rare spikes at 0.42%
- Event coverage: `settings_menu_initialized`, `settings_menu_teardown_start`,
  and `settings_menu_teardown_complete` emit resource counts so cleanup
  regressions surface immediately.

## CI Performance Trend Workflow

- Workflow: `.github/workflows/ux_verification.yml`
  - Performance matrix leg runs
    `scripts.performance.profile_ui_rendering` for the settings menu at
    1280x720 and 1920x1080.
  - New step executes `scripts.performance.generate_trend_report` to compare
    the captured profile against the latest baseline and write a summary to
    `reports/ux/performance/trends/`.
  - Artifact `performance-trend-<run_id>` now packages the profile output,
    trend report, and the baselines folder for downstream comparison dashboards.
- Events recorded during CI:
  - `performance_trend_summary` logs baseline versus current averages, p95, and
    over-budget deltas per resolution to
    `reports/ux/telemetry/test_run_events.log` for rapid triage.

## Troubleshooting Checklist

1. Confirm the baseline referenced in the trend report matches the intended
   release snapshot.
2. Inspect the trend JSON for large positive deltas; anything above +1.5 ms on
   average suggests a regression.
3. Review `test_run_events.log` and search for `performance_trend_summary` to
   see serialized metrics emitted during CI.
4. Re-run `collect_ux_baselines.py` locally if the baseline needs refreshing;
   commit both the JSON and README updates in `reports/ux/baselines/`.

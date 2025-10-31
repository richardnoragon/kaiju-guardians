# UX Baseline Metrics

Store canonical measurement snapshots used to compare future telemetry runs.

- Contents: `*.json` or `*.csv` datasets capturing onboarding timing, menu navigation counts, and accessibility toggles.
- Producers: `scripts/performance/collect_ux_baselines.py` and manual QA capture playbooks.
- Retention: Keep the latest green baseline plus the previous release for regression analysis; archive older sets elsewhere.
- Validation: Each file should include metadata keys `profile`, `build`, and `captured_at` to satisfy reporting scripts.

## Latest Capture (2025-10-31)

- File: `ui_render_baseline_20251031T143637Z.json` (`settings_menu` preset at 1280x720 and 1920x1080)
- Collection command: `python -m scripts.performance.collect_ux_baselines --presets settings_menu --runs 30 --frames 240 --warmup-frames 60 --resolutions 1280x720 1920x1080 --headless`
- Highlights: Mean frame time 0.66 ms at 1280x720 and 2.03 ms at 1920x1080 with 0% over-budget frames across 30 runs per resolution
- Diagnostics: Event stream records `settings_menu_initialized`, `settings_menu_teardown_start`, and `settings_menu_teardown_complete` with resource release counts for teardown troubleshooting
- Guardrails: `tests/performance/p0/ux/test_ui_rendering_performance__performance__v1.py` asserts the stored baseline remains within the 16.67 ms frame budget

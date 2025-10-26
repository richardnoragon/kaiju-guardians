# UX Baseline Metrics

Store canonical measurement snapshots used to compare future telemetry runs.

- Contents: `*.json` or `*.csv` datasets capturing onboarding timing, menu navigation counts, and accessibility toggles.
- Producers: `scripts/performance/collect_ux_baselines.py` and manual QA capture playbooks.
- Retention: Keep the latest green baseline plus the previous release for regression analysis; archive older sets elsewhere.
- Validation: Each file should include metadata keys `profile`, `build`, and `captured_at` to satisfy reporting scripts.

# UX Performance Observations

## 2025-10-31 – Phase 7A Profiling Sessions

### Main Menu (T161)

- Run command: `./venv/Scripts/python.exe scripts/performance/profile_ui_rendering.py --preset main_menu`
- Artifacts: `reports/ux/performance/ui_profile_main_menu_20251031T100631Z.json`, `reports/ux/performance/ui_profile_main_menu_20251031T114234Z.json`
- Findings: Initial baseline run showed overruns at 3840×2160 (18.33% frames > 16.67 ms) and 5120×1440 (8.33%). Latest pass after cache/adaptive cadence work lands all targets at 0% over-budget with 3840×2160 averaging 9.33 ms and 5120×1440 averaging 9.81 ms; event stream remains `menu_initialized` only.
- Follow-up: Monitor during HUD optimisation to ensure shared cadence helpers stay aligned.

### Settings Menu (T162)

- Initial attempt (without venv) raised `No module named 'pygame'`; reran inside the project venv before collecting metrics.
- Run command: `./venv/Scripts/python.exe scripts/performance/profile_ui_rendering.py --preset settings_menu`
- Artifacts: `reports/ux/performance/ui_profile_settings_menu_20251031T101404Z.json`, `reports/ux/performance/ui_profile_settings_menu_20251031T114558Z.json`, `reports/ux/performance/ui_profile_settings_menu_20251031T115555Z.json`
- Findings: Early capture exhibited severe overruns at 4K/ultrawide (≥83% > budget). Intermediate cache priming dropped overruns to ~2% at the worst case. Final opaque-surface cache lands all targets at 0% over-budget with 3840×2160 averaging 8.76 ms and 5120×1440 averaging 8.82 ms; latest event history shows only `settings_menu_initialized`.
- Follow-up: Keep an eye on dropdown rebuild costs once HUD (T166) introduces shared theme assets.

### HUD Overlay (T163)

- Run command: `./venv/Scripts/python.exe scripts/performance/profile_ui_rendering.py --preset hud`
- Artifacts: `reports/ux/performance/ui_profile_hud_20251031T101424Z.json`, `reports/ux/performance/ui_profile_hud_20251031T120959Z.json`
- Findings: Latest run after HUD caching/event logging keeps every resolution within budget with 0% over-budget frames (e.g., 3840×2160 avg 5.40 ms, 5120×1440 avg 5.71 ms); event stream now records `hud_initialized` snapshots for troubleshooting.
- Follow-up: Watch for future HUD metric spikes once gameplay wiring drives frequent value updates.

### Tutorial Entry Placeholder (T164)

- Run command: `./venv/Scripts/python.exe scripts/performance/profile_ui_rendering.py --preset tutorial_entry`
- Artifacts: `reports/ux/performance/ui_profile_tutorial_entry_20251031T102215Z.json`
- Findings: All tested resolutions stay below budget (≤9.15 ms avg); tutorial placeholder emits `button_pressed`, `callback_unhandled`, and `view_changed` events per cycle, confirming diagnostics coverage.
- Follow-up: Documented placeholder activation pipeline for T165 planning; no immediate performance blockers flagged.

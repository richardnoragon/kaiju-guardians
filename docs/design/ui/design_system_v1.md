# UI Design System v1

The UX beta build uses a lightweight design system focused on predictable navigation, telemetry traceability, and component reuse across the main menu and settings surfaces. This page collects the active component catalog, their telemetry hooks, and the canonical screenshots sourced from the automated visual baselines so designers and engineers can keep UX increments in sync with verification outputs.

## Component Catalog

| Component                  | Source                                                                       | Description                                                                                             | Telemetry / Diagnostics                                                                                                                                                                     | Visual Baseline                                                                                     |
| -------------------------- | ---------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| `MainMenu` root panel      | `src/kaiju_guardians/ui/menus/main_menu.py`                                  | Gradient-backed landing shell that hosts primary actions and status messaging.                          | Emits `menu_initialized`, `menu_shown`, `button_pressed`, `view_changed`; integration test `tests/integration/ux/test_menu_navigation__integration__v1.py` captures callback history.       | `tests/visual/test_resolution_layouts__visual__v1/resolution_layout_1920x1080.png`                  |
| Primary navigation button  | `main_menu.py` (`_build_navigation_buttons`)                                 | Shared button template for Story, Arcade, Settings, Tutorial, Quit actions.                             | Each press records `button_pressed` with `action` metadata; failures surface through `callback_failed`.                                                                                     | `tests/visual/test_resolution_layouts__visual__v1/resolution_layout_1280x720.png`                   |
| Placeholder modal          | `main_menu.py` (`_show_placeholder_panel`)                                   | Informational modal displayed while story/arcade/tutorial loaders are pending.                          | Logs `placeholder_shown` and `placeholder_dismissed`; surfaced in event log via `record_test_event`.                                                                                        | `tests/visual/test_resolution_layouts__visual__v1/resolution_layout_2560x1440.png`                  |
| Settings tab scaffold      | `src/kaiju_guardians/ui/menus/settings_menu.py` (`_build_tabs`)              | Tabbed layout hosting Video, Audio, Accessibility, Controls, Gameplay panes with per-tab reset buttons. | Telemetry records `settings_menu_initialized`, `settings_change_recorded`, `reset_completed`; integration coverage in `tests/integration/ux/test_settings_persistence__integration__v1.py`. | `tests/visual/test_resolution_layouts__visual__v1/resolution_layout_3840x2160.png`                  |
| Accessibility live preview | `settings_menu.py` (`_bind_accessibility_controls`)                          | Applies colorblind shaders, text scaling, and motion reduction in real time with undo support.          | Emits `accessibility_preview_applied`, `accessibility_preview_reverted`, `accessibility_snapshot_recorded`; visuals validated in `tests/visual/test_accessibility_modes__visual__v1.py`.    | `tests/visual/test_accessibility_modes__visual__v1/accessibility_mode_protanopia.png`               |
| Text scaling selector      | `src/kaiju_guardians/ui/themes/text_scaling.py` (`TextScalingController`)    | Runtime multiplier for UI font metrics supporting 100%–200% presets.                                    | Records `text_scale_changed` and `text_scale_reverted`; unit coverage in `tests/unit/ui/test_text_scaling__unit__v1.py`.                                                                    | `tests/visual/test_text_scaling__visual__v1/text_scaling_150.png`                                   |
| High contrast theme        | `src/kaiju_guardians/ui/themes/high_contrast_theme.py` (`HighContrastTheme`) | WCAG AA compliant palette overriding the base beta theme.                                               | Logs `high_contrast_enabled`, `high_contrast_disabled`; visual assertions in `tests/visual/test_accessibility_modes__visual__v1.py`.                                                        | `tests/visual/test_accessibility_modes__visual__v1/accessibility_mode_monochrome.png`               |
| Debug overlay (F9)         | `src/kaiju_guardians/ui/hud/debug_overlay.py` (`DebugOverlay`)               | Heads-up panel exposing frame timing, input latency probes, and active device metadata.                 | Emits `debug_overlay_toggled`, `debug_overlay_sampled`; integration hooks in `tests/integration/ux/test_telemetry_export__integration__v1.py`.                                              | `tests/visual/test_text_scaling__visual__v1/text_scaling_100.png` (overlay region)                  |
| Satisfaction prompt        | `src/kaiju_guardians/ui/hud/satisfaction_prompt.py` (`SatisfactionPrompt`)   | Post-mission feedback widget collecting star ratings and free-form comments.                            | Logs `satisfaction_prompt_shown`, `satisfaction_prompt_submitted`; exercised in `tests/integration/ux/test_feedback_submission__integration__v1.py`.                                        | Baseline capture pending; reference the Screenshot Index for interim manual steps.                  |
| Feedback menu              | `src/kaiju_guardians/ui/menus/feedback_menu.py` (`FeedbackMenu`)             | In-game feedback form with category picker, summary input, and screenshot trigger.                      | Emits `feedback_form_opened`, `feedback_form_submitted`, `feedback_attachment_added`; coverage in `tests/integration/ux/test_feedback_submission__integration__v1.py`.                      | Baseline capture pending; track via Screenshot Index checklist.                                     |
| Pause menu shell           | `src/kaiju_guardians/ui/menus/pause_menu.py`                                 | Lightweight pause overlay providing resume, settings, and quit actions.                                 | Emits `pause_menu_shown`, `pause_menu_hidden`; telemetry mirrored in `tests/integration/ux/test_menu_navigation__integration__v1.py`.                                                       | Shares layout with `resolution_layout_1920x1080.png` (pause overlay verification TODO noted below). |

> **Capture backlog**: The satisfaction prompt, feedback menu, and pause overlay reuse existing layout scaffolding but still need dedicated PNG baselines. Use the commands in the Screenshot Index to capture and store them under `tests/visual/` before promoting to mainline.

## Main Menu Navigation Flow

```text
[Root Panel]
  |-- Story Mode ----> GameModeRuntime.launch_story_mode()
  |                     |-- SessionTracker.session_started
  |                     '-- GameState.LOADING -> GameState.IN_GAME
  |
  |-- Arcade Mode ---> GameModeRuntime.launch_arcade_mode()
  |                     '-- shares telemetry session, emits menu_transition_recorded
  |
  |-- Settings ------> GameModeRuntime.open_settings_menu()
  |                     |-- SettingsMenu.show()
  |                     '-- Settings change events recorded on interaction
  |
  '-- Tutorial ------> GameModeRuntime.launch_tutorial()
                        |-- TutorialSequence.run()
                        '-- UXTelemetryCollector.record_tutorial_completion
```

Every button press drives a `MenuAction` callback and produces a `menu_transition_recorded` event in the telemetry session. The integration tests pipe the callback history into `record_test_event` so the shared log (`reports/ux/telemetry/test_run_events.log`) mirrors manual reproduction steps.

### Navigation State Table

| View State                    | Entry Condition                                                          | Exit Trigger                                                               | Telemetry Signals                                                                   | Diagnostic Notes                                                        |
| ----------------------------- | ------------------------------------------------------------------------ | -------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| `root`                        | Menu shown via `MainMenu.show()` or back navigation                      | Story/Arcade/Tutorial callbacks returning `True`, ESC pressed from overlay | `menu_shown`, `button_pressed`, `menu_transition_recorded`                          | Event history includes `view_changed` for every transition.             |
| `settings`                    | `GameModeRuntime.open_settings_menu()` returns a `SettingsMenu` instance | ESC/Return button, `SettingsMenu.hide()`                                   | `menu_transition_recorded`, `settings_menu_initialized`, `settings_change_recorded` | Telemetry snapshots include before/after payloads per category.         |
| `story`/`arcade` placeholders | Callback returned `False` or loader unavailable                          | ESC/back button                                                            | `callback_unhandled`, placeholder HTML copy rendered                                | Use placeholder panels to capture missing integrations during beta.     |
| `tutorial` placeholder        | Tutorial loader pending but button selected                              | ESC/back button or successful tutorial completion                          | `tutorial_state_ready`, `tutorial_completed`, `record_tutorial_completion`          | Tutorial events replayable via `GameModeRuntime.get_tutorial_events()`. |

### Event Logging Hooks

- **Main Menu**: Emits structured `MainMenuEvent` entries (`menu_initialized`, `button_pressed`, `view_changed`, telemetry failures) and forwards them to `record_test_event` during automated runs.
- **Settings Menu**: Logs `value_changed`, `value_saved`, `reset_completed`, and telemetry `record_settings_change` invocations for every UI interaction.
- **Runtime**: `GameModeRuntime` caches tutorial outcomes and exposes settings/timer snapshots so QA can correlate log entries with exported telemetry files.

Refer to `tests/integration/ux/test_menu_navigation__integration__v1.py` for examples of invoking the menu programmatically while capturing the shared troubleshooting log.

## Screenshot Index

- `tests/visual/test_resolution_layouts__visual__v1/*.png` — canonical layout baselines for the main menu and settings menu across 1280×720 through 3840×2160.
- `tests/visual/test_accessibility_modes__visual__v1/*.png` — accessibility preview captures for each colorblind mode and the monochrome fallback.
- `tests/visual/test_text_scaling__visual__v1/*.png` — text scaling verification frames showing typography adjustments at 100%, 125%, 150%, and 200%.
- Capture commands:
  - `pytest tests/visual/test_accessibility_modes__visual__v1.py --maxfail=1`
  - `pytest tests/visual/test_text_scaling__visual__v1.py --maxfail=1`
- Pending captures:
  - Use the in-game debug overlay plus `F12` screenshot shortcut to capture the satisfaction prompt once `tests/integration/ux/test_feedback_submission__integration__v1.py` completes.
  - Add a dedicated `tests/visual/test_feedback_menu__visual__v1/` baseline once the feedback UI capture helper ships; store outputs under `tests/visual/test_feedback_menu__visual__v1/` for parity with other suites.

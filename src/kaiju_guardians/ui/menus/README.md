# UI Menus

Holds menu controllers and layout logic for UX beta milestones.

## Main Menu Event Catalog

| Event Name                                | Origin                                 | Description                                                   |
| ----------------------------------------- | -------------------------------------- | ------------------------------------------------------------- |
| `menu_initialized`                        | `MainMenu.__init__`                    | Main menu constructed and baseline panels created.            |
| `background_loaded`                       | `_build_background`                    | Background asset loaded from disk successfully.               |
| `menu_shown` / `menu_hidden`              | `visible` setter                       | Visibility toggled on the root panel.                         |
| `button_pressed`                          | `_on_action_invoked`                   | A UI button dispatched its callback.                          |
| `callback_handled` / `callback_unhandled` | `_on_action_invoked`                   | Callback result converted to handled/not-handled state.       |
| `callback_error`                          | `_on_action_invoked`                   | Callback raised an exception; details stored for diagnostics. |
| `view_changed`                            | `_show_placeholder`, `_return_to_main` | Placeholder or root view transitions completed.               |
| `escape_to_main_menu`                     | `_handle_back_navigation`              | ESC/BACKSPACE navigation returned to the root menu.           |

Event payloads mirror `MainMenuEvent.to_dict()` and include the active view plus
any event-specific keys.

## Settings Menu Event Catalog

| Event Name                   | Origin/Trigger                  | Description                                                                              |
| ---------------------------- | ------------------------------- | ---------------------------------------------------------------------------------------- |
| `settings_menu_initialized`  | `SettingsMenu.__init__`         | Menu constructed, tabs wired, and initial values synced from `SettingsManager`.          |
| `menu_shown` / `menu_hidden` | `visible` setter                | Root panel visibility toggled for the entire settings surface.                           |
| `tab_selected`               | `_activate_tab` via tab buttons | User navigated to a different tab; payload includes the selected category.               |
| `value_changed`              | `_apply_setting`                | A widget produced a new value prior to persistence; payload notes category/attribute.    |
| `value_saved`                | `_apply_setting`                | Validation and persistence succeeded through `SettingsManager.save_settings`.            |
| `save_failed`                | `_apply_setting`                | Validation or disk persistence failed; UI re-syncs from disk snapshot for consistency.   |
| `reset_invoked`              | `_reset_category`               | Per-tab reset button pressed; payload identifies the category being restored.            |
| `reset_completed`            | `_reset_category`               | Defaults restored successfully and controls refreshed.                                   |
| `reset_failed`               | `_reset_category`               | Reset encountered a validation or persistence error; payload carries the exception text. |

Use `SettingsMenu.get_event_history()` for chronological snapshots when
investigating unexpected UI state or persistence behaviour.

## Game Mode Loader Event Catalog

| Event Name                                  | Description                                                                   |
| ------------------------------------------- | ----------------------------------------------------------------------------- |
| `listener_registered` / `listener_removed`  | Event listener list mutated for telemetry or debugging hooks.                 |
| `loader_registered` / `loader_unregistered` | Loader overrides added or removed via the registration API.                   |
| `loader_invoked`                            | A loader callable was resolved (default or override) and is about to execute. |
| `loader_completed`                          | Loader finished without exception and returned a handled flag.                |
| `loader_failed`                             | Loader raised an exception; stack trace logged and handled flag forced false. |

Use `kaiju_guardians.gameplay.game_modes.loaders.get_event_history()` to inspect
runtime activity when diagnosing beta navigation issues.

The default story, arcade, and tutorial loaders now delegate to
`GameModeRuntime`, which synchronizes settings persistence, telemetry session
management, and game state transitions before returning control to the main
loop. Tests can inject bespoke runtime behaviour with
`configure_runtime_factory` when simulating launch outcomes.

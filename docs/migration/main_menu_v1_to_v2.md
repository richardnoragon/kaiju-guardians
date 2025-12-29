# Migration Guide: MainMenu to MainMenuV2

**Migration Start Date**: 2025-12-24  
**Deprecation Version**: 1.x (current)  
**Removal Version**: 2.0.0  
**Status**: Active Migration

## Overview

This guide covers the migration from the legacy `MainMenu` class to the new `MainMenuV2` implementation, which provides improved UX, WCAG 2.1 AA accessibility compliance, and better beta testing readiness.

## Quick Migration

For most use cases, the migration is straightforward:

### Before (Deprecated)

```python
from kaiju_guardians.ui.menus.main_menu import MainMenu, MenuAction

menu = MainMenu(
    resolution=(1280, 720),
    callbacks={
        MenuAction.STORY: my_story_callback,
        MenuAction.SETTINGS: my_settings_callback,
    }
)
```

### After (Recommended)

```python
from kaiju_guardians.ui.menus import MainMenuV2, MenuAction, GameMode

menu = MainMenuV2(
    resolution=(1280, 720),
    callbacks={
        MenuAction.STORY: my_story_callback,
        MenuAction.SETTINGS: my_settings_callback,
    }
)
```

## Import Changes

| Old Import                                                  | New Import                                                               |
| ----------------------------------------------------------- | ------------------------------------------------------------------------ |
| `from kaiju_guardians.ui.menus.main_menu import MainMenu`   | `from kaiju_guardians.ui.menus import MainMenuV2`                        |
| `from kaiju_guardians.ui.menus.main_menu import MenuAction` | `from kaiju_guardians.ui.menus import MenuAction`                        |
| `from kaiju_guardians.ui.menus import MainMenu`             | `from kaiju_guardians.ui.menus import MainMenu` (now aliases MainMenuV2) |

### Backward Compatibility Aliases

The package `__init__.py` now provides these aliases:

- `MainMenu` → Points to `MainMenuV2` (for new code)
- `MainMenuLegacy` → Original `MainMenu` (deprecated, for transitional code)
- `MenuActionLegacy` → Original `MenuAction` enum

## API Differences

### New Features in MainMenuV2

1. **Game Mode Selection Panel**

   - `GameMode.STORY_SINGLE` - Single-player story mode
   - `GameMode.STORY_COOP` - Co-op story mode
   - `GameMode.ARCADE` - Arcade mode
   - `GameMode.TUTORIAL` - Tutorial mode

2. **Character Selection**

   - `menu.selected_character` - Get selected character ID
   - `menu.selected_character_index` - Get selection index
   - Left/Right arrow navigation for character browsing

3. **New MenuActions**

   - `MenuAction.STORY_COOP` - Co-op story mode action
   - `MenuAction.CHARACTER_SELECT` - Character selection action
   - `MenuAction.START_GAME` - Start game action

4. **Menu Views**

   - `MenuView.ROOT` - Main menu view
   - `MenuView.MODE_SELECT` - Mode selection view
   - `MenuView.CHARACTER_SELECT` - Character selection view
   - `MenuView.SETTINGS` - Settings view
   - `MenuView.PLACEHOLDER` - Placeholder view

5. **Session Metrics**

   ```python
   metrics = menu.get_session_metrics()
   # Returns: {
   #     "session_start_time": float,
   #     "current_view": str,
   #     "selected_mode": str | None,
   #     "event_count": int,
   #     "last_action": str | None,
   #     "motion_reduction_active": bool,
   # }
   ```

6. **New Properties**
   - `menu.selected_mode` - Currently selected game mode
   - `menu.selected_character` - Currently selected character ID
   - `menu.selected_character_index` - Character selection index

### Method Changes

| MainMenu (v1)                   | MainMenuV2                      | Notes                         |
| ------------------------------- | ------------------------------- | ----------------------------- |
| `get_button(action)`            | `get_button(action)`            | Same API                      |
| N/A                             | `get_mode_button(mode)`         | New: Get button for game mode |
| `get_event_history()`           | `get_event_history()`           | Same API                      |
| N/A                             | `get_session_metrics()`         | New: Get session analytics    |
| `register_callback(action, cb)` | `register_callback(action, cb)` | Same API                      |
| `reset()`                       | `reset()`                       | Same API                      |
| `show()`                        | `show()`                        | Same API                      |
| `hide()`                        | `hide()`                        | Same API                      |

### Event Changes

MainMenuV2 uses `MainMenuV2Event` instead of `MainMenuEvent`:

```python
# Event structure is the same
event.name       # Event name
event.timestamp  # Unix timestamp
event.view       # Current view when event occurred
event.details    # Event-specific details dict
event.to_dict()  # Convert to dictionary
```

New event names in MainMenuV2:

- `character_selected` - When character selection changes
- `focus_changed` - When keyboard focus moves
- `motion_reduction_changed` - When accessibility setting changes

## Testing Migration

### Update Test Imports

```python
# Old
from kaiju_guardians.ui.menus.main_menu import MainMenu, MenuAction

# New
from kaiju_guardians.ui.menus import MainMenuV2, MenuAction, GameMode

# For mode button tests
def _press_mode_button(menu: MainMenuV2, mode: GameMode) -> None:
    button = menu.get_mode_button(mode)
    # ... press event
```

### Update Test Assertions

```python
# Old - pressing STORY action directly
_press_button(menu, MenuAction.STORY)

# New - pressing mode button for story
_press_mode_button(menu, GameMode.STORY_SINGLE)
assert menu.selected_mode == GameMode.STORY_SINGLE
```

## Deprecation Warnings

When using the deprecated `MainMenu` class, you'll see:

```
DeprecationWarning: MainMenu is deprecated and will be removed in version 2.0.
Please migrate to MainMenuV2. See docs/migration/main_menu_v1_to_v2.md
```

To suppress warnings temporarily during migration:

```python
import warnings
with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    menu = MainMenuLegacy(resolution=(1280, 720))
```

## Accessibility Improvements in V2

MainMenuV2 includes built-in accessibility features:

1. **WCAG 2.1 AA Compliance**

   - Focus indicators on all interactive elements
   - Keyboard navigation (Tab, Arrow keys, Enter)
   - Screen reader hints on buttons

2. **Motion Reduction (WCAG 2.3.3)**

   - Automatic detection of system preferences
   - Configurable animation durations
   - `menu.get_session_metrics()["motion_reduction_active"]`

3. **Touch Target Sizes (WCAG 2.5.8)**
   - 44px minimum touch targets
   - Proper spacing between interactive elements

## Timeline

| Date       | Milestone                                         |
| ---------- | ------------------------------------------------- |
| 2025-12-24 | Migration started, MainMenuV2 promoted to primary |
| 2025-12-24 | Deprecation warnings added to MainMenu            |
| TBD        | MainMenu moved to legacy/ archive                 |
| 2.0.0      | MainMenu removed from codebase                    |

## Support

For migration assistance:

- Review the test file `tests/unit/ui/menus/test_main_menu_v2__unit__v1.py`
- Check integration tests in `tests/integration/ux/test_menu_navigation__integration__v1.py`
- File issues on GitHub with the `migration` label

## Files Affected by Migration

### Modified

- `src/kaiju_guardians/ui/menus/__init__.py` - Updated exports
- `src/kaiju_guardians/ui/menus/main_menu.py` - Added deprecation warnings
- `tests/unit/ui/menus/test_main_menu__unit__v1.py` - Updated for v1 legacy
- `tests/integration/ux/test_menu_navigation__integration__v1.py` - Uses MainMenuV2

### Created

- `tests/unit/ui/menus/test_main_menu_v2__unit__v1.py` - V2 unit tests
- `docs/migration/main_menu_v1_to_v2.md` - This migration guide

### To Be Archived (Future)

- `src/kaiju_guardians/ui/menus/main_menu.py` → `legacy/ui/menus/main_menu.py`
- `tests/unit/ui/menus/test_main_menu__unit__v1.py` → `legacy/tests/test_main_menu__unit__v1.py`

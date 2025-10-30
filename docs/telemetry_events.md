# Telemetry Events Documentation

This document describes all telemetry events tracked in the Kaiju Guardians application for troubleshooting and UX analysis.

## Settings Menu Events

### Menu Lifecycle Events

#### `settings_menu_initialized`
Emitted when the settings menu is first created.

**Fields:**
- `name`: "settings_menu_initialized"
- `active_tab`: Initial active tab (default: "video")
- `categories`: List of available setting categories

**Example:**
```json
{
  "name": "settings_menu_initialized",
  "active_tab": "video",
  "categories": ["video", "audio", "accessibility", "controls", "gameplay"]
}
```

#### `menu_shown`
Emitted when the settings menu becomes visible.

**Fields:**
- `name`: "menu_shown"
- `active_tab`: Currently active tab when menu was shown

#### `menu_hidden`
Emitted when the settings menu is hidden.

**Fields:**
- `name`: "menu_hidden"
- `active_tab`: Currently active tab when menu was hidden

### Tab Navigation Events

#### `tab_selected`
Emitted when user switches to a different settings tab.

**Fields:**
- `name`: "tab_selected"
- `tab`: Name of the newly selected tab

**Example:**
```json
{
  "name": "tab_selected",
  "tab": "accessibility"
}
```

### Settings Change Events

#### `value_changed`
Emitted when a settings value is modified (before persistence).

**Fields:**
- `name`: "value_changed"
- `category`: Settings category (e.g., "accessibility", "video")
- `attribute`: Specific setting changed (e.g., "colorblind_mode")
- `value`: New value

**Example:**
```json
{
  "name": "value_changed",
  "category": "accessibility",
  "attribute": "colorblind_mode",
  "value": "protanopia"
}
```

#### `value_saved`
Emitted when a settings change is successfully persisted to disk.

**Fields:**
- `name`: "value_saved"
- `category`: Settings category
- `attribute`: Specific setting changed
- `value`: Value that was saved

#### `save_failed`
Emitted when settings persistence fails.

**Fields:**
- `name`: "save_failed"
- `category`: Settings category
- `attribute`: Specific setting that failed to save
- `value`: Value that failed to save

**Troubleshooting:**
- Check disk space
- Verify file permissions on saves/settings directory
- Check settings validation errors

### Reset Events

#### `reset_invoked`
Emitted when user clicks a reset button for a settings category.

**Fields:**
- `name`: "reset_invoked"
- `category`: Category being reset

#### `reset_completed`
Emitted when settings reset completes successfully.

**Fields:**
- `name`: "reset_completed"
- `category`: Category that was reset

#### `reset_failed`
Emitted when settings reset fails.

**Fields:**
- `name`: "reset_failed"
- `category`: Category that failed to reset
- `error`: Error message

**Troubleshooting:**
- Check validation errors
- Verify settings file integrity
- Review error message for specific cause

### Undo Events

#### `undo_attempted`
Emitted when user attempts to undo but no history is available.

**Fields:**
- `name`: "undo_attempted"
- `success`: false
- `reason`: "empty_history"

#### `undo_completed`
Emitted when undo operation completes successfully.

**Fields:**
- `name`: "undo_completed"
- `category`: Category of setting that was reverted
- `attribute`: Specific setting that was reverted
- `restored_value`: Value that was restored

**Example:**
```json
{
  "name": "undo_completed",
  "category": "accessibility",
  "attribute": "text_scale",
  "restored_value": 100
}
```

#### `undo_failed`
Emitted when undo operation fails to persist.

**Fields:**
- `name`: "undo_failed"
- `category`: Category of setting that failed to revert
- `attribute`: Specific setting that failed to revert

**Troubleshooting:**
- Check disk space
- Verify file permissions
- Review settings validation

## Telemetry Collector Events

### Settings Change Tracking

The telemetry collector records detailed settings changes with before/after snapshots for UX analysis.

#### SettingsChangeEvent

**Fields:**
- `category`: Settings category
- `attribute`: Specific attribute changed
- `change_type`: Type of change ("value", "reset", "error", "undo")
- `occurred_at`: ISO 8601 timestamp
- `before_value`: Value before change
- `after_value`: Value after change
- `snapshot_before`: Full category state before change
- `snapshot_after`: Full category state after change

**Change Types:**

1. **"value"**: User changed a single setting value
2. **"reset"**: User reset a category to defaults
3. **"error"**: Setting change failed and was reverted
4. **undo"**: User undid a previous change

**Example:**
```json
{
  "category": "accessibility",
  "attribute": "colorblind_mode",
  "change_type": "value",
  "occurred_at": "2025-10-30T11:15:30Z",
  "before_value": "off",
  "after_value": "deuteranopia",
  "snapshot_before": {
    "colorblind_mode": "off",
    "text_scale": 100,
    "high_contrast_mode": false,
    "motion_reduction": false
  },
  "snapshot_after": {
    "colorblind_mode": "deuteranopia",
    "text_scale": 100,
    "high_contrast_mode": false,
    "motion_reduction": false
  }
}
```

### Accessibility Profile Snapshots

When accessibility settings change, the telemetry collector automatically updates the `accessibility_profile_snapshot` field in the session metric. This provides a complete picture of the user's accessibility configuration for the session.

**Fields:**
- `colorblind_mode`: Current colorblind shader mode
- `text_scale`: Current text scaling percentage
- `high_contrast_mode`: Whether high contrast is enabled
- `motion_reduction`: Whether motion reduction is enabled
- Additional accessibility settings as configured

**Example:**
```json
{
  "accessibility_profile_snapshot": {
    "colorblind_mode": "protanopia",
    "text_scale": 125,
    "high_contrast_mode": true,
    "motion_reduction": false,
    "subtitles_enabled": true,
    "subtitle_size": "large"
  }
}
```

## Session Export Format

Telemetry sessions are exported to JSON files with the following structure:

```json
{
  "session_id": "uuid",
  "tester_id": "uuid",
  "accessibility_profile_id": "uuid",
  "start_timestamp": "2025-10-30T11:00:00Z",
  "duration_seconds": 300,
  "tutorial_completion_time_ms": 45000,
  "menu_navigation_clicks": 15,
  "error_recovery_events": [...],
  "settings_change_events": [
    {
      "category": "accessibility",
      "attribute": "colorblind_mode",
      "change_type": "value",
      "occurred_at": "2025-10-30T11:05:00Z",
      "before_value": "off",
      "after_value": "protanopia",
      "snapshot_before": {...},
      "snapshot_after": {...}
    }
  ],
  "accessibility_profile_snapshot": {
    "colorblind_mode": "protanopia",
    "text_scale": 125,
    "high_contrast_mode": false,
    "motion_reduction": false
  },
  "satisfaction_rating": 4,
  "export_path": "session_<uuid>.json",
  "system_snapshot": {
    "cpu": "mid",
    "input": "controller"
  }
}
```

## Keyboard Shortcuts

### Undo: Ctrl+Z (Cmd+Z on Mac)

Reverts the most recent settings change. Emits `undo_completed` event on success or `undo_attempted` with `success: false` if no history is available.

## Troubleshooting Guide

### Settings Not Saving

**Symptoms:** `save_failed` events in logs

**Checks:**
1. Verify disk space available
2. Check file permissions on `saves/settings/` directory
3. Review validation errors in logs
4. Check for conflicting processes locking the settings file

### Undo Not Working

**Symptoms:** `undo_attempted` with `success: false`

**Checks:**
1. Verify changes were successfully saved (look for `value_saved` events)
2. Check if history limit (50 changes) was exceeded
3. Verify no manual file modifications occurred

### Telemetry Not Recording

**Checks:**
1. Verify telemetry collector is initialized with the settings menu
2. Check output directory exists and is writable
3. Review batch interval settings (default: 15 minutes)
4. Call `flush()` explicitly if immediate export is needed

### Accessibility Settings Not Updating UI

**Symptoms:** Settings change but UI doesn't reflect the change

**Checks:**
1. Look for `value_changed` followed by `value_saved` events
2. Verify instant preview is working (should see immediate UI update)
3. Check for validation errors preventing the change
4. Review control binding for the specific setting

## Integration Notes

### Using Telemetry in Settings Menu

```python
from kaiju_guardians.telemetry.ux.collector import UXTelemetryCollector
from kaiju_guardians.ui.menus.settings_menu import SettingsMenu

# Initialize with telemetry
menu = SettingsMenu(
    resolution=(1920, 1080),
    settings_manager=settings_manager,
    telemetry=telemetry_collector,
)

# Changes are automatically tracked
# Undo is available via menu.undo_last_change() or Ctrl+Z
```

### Recording Settings Changes Manually

```python
collector.record_settings_change(
    category="accessibility",
    attribute="text_scale",
    change_type="value",
    before_value=100,
    after_value=150,
    snapshot_before={"text_scale": 100, "colorblind_mode": "off"},
    snapshot_after={"text_scale": 150, "colorblind_mode": "off"},
)
```

## Version History

- **2025-10-30**: Added settings change tracking, undo support, and accessibility profile snapshots
  - New events: `undo_attempted`, `undo_completed`, `undo_failed`
  - New telemetry: `SettingsChangeEvent`, `accessibility_profile_snapshot`
  - New features: Ctrl+Z undo, change history tracking

# Menu System Specifications v2

**Version**: 2.0.0  
**Last Updated**: 2025-10-22  
**Status**: Implementation Complete  
**Phase**: 2.1 Menu System Optimization

## Overview

This document specifies the redesigned menu system for Kaiju Guardians, including the Main Menu, Pause Menu, and Settings Menu. All menus follow the Design System v2 guidelines and prioritize accessibility, responsiveness, and user experience.

## Architecture

### Component Hierarchy

```
Menu System
├── MainMenuV2
│   ├── TitlePanel
│   ├── ModeSelectionPanel
│   ├── CharacterPreviewPanel
│   ├── QuickSettingsPanel
│   └── NavigationHints
├── PauseMenuV2
│   ├── HeaderPanel
│   ├── ActionButtonsPanel
│   ├── QuickSettingsPanel
│   ├── CharacterStatsPanel
│   └── ConfirmationDialog
└── SettingsMenuV2
    ├── SidebarPanel (Category Tabs)
    ├── ContentPanel
    │   ├── VideoSettingsPanel
    │   ├── AudioSettingsPanel
    │   ├── AccessibilitySettingsPanel
    │   ├── ControlsSettingsPanel
    │   └── GameplaySettingsPanel
    ├── FooterPanel (Actions)
    └── UnsavedChangesDialog
```

### Event System

All menus emit events through enums:

- `MenuAction` - Main menu actions
- `PauseMenuAction` - Pause menu actions
- `SettingsMenuV2Event` - Settings menu events

---

## Main Menu v2

### File Location

`src/kaiju_guardians/ui/menus/main_menu_v2.py`

### Features

1. **Game Mode Selection**

   - Story Mode (Single Player)
   - Story Mode (Co-op)
   - Arcade Mode
   - Tutorial

2. **Character Preview**

   - Animated character display
   - Character stats overview
   - Selection carousel

3. **Quick Settings Access**

   - Tab key toggle
   - Volume, brightness shortcuts
   - Accessibility quick toggles

4. **Navigation**
   - Keyboard: Arrow keys, Enter, Escape, Tab
   - Controller: D-pad, A/B buttons, bumpers
   - Mouse: Full click support

### Visual Layout

```
┌─────────────────────────────────────────────────────────────┐
│                         KAIJU GUARDIANS                      │
│                    Earth's Protectors                        │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│   ┌──────────────────┐        ┌──────────────────────┐      │
│   │  STORY MODE      │        │                      │      │
│   │  ○ Single Player │        │   [Character        │      │
│   │  ○ Co-op         │        │    Preview]         │      │
│   ├──────────────────┤        │                      │      │
│   │  ARCADE MODE     │        │   Stats: ATK DEF SPD │      │
│   ├──────────────────┤        │                      │      │
│   │  TUTORIAL        │        └──────────────────────┘      │
│   ├──────────────────┤                                       │
│   │  SETTINGS        │        ┌──────────────────────┐      │
│   ├──────────────────┤        │  Quick Settings      │      │
│   │  EXIT            │        │  [Hidden by default] │      │
│   └──────────────────┘        └──────────────────────┘      │
│                                                              │
├─────────────────────────────────────────────────────────────┤
│  [A] Select   [B] Back   [Tab] Settings   [←→] Character    │
└─────────────────────────────────────────────────────────────┘
```

### Accessibility

- WCAG 2.1 AA compliant
- 4px focus ring (color: #F0B428)
- Minimum 48px touch targets
- Screen reader announcements
- Reduced motion support

---

## Pause Menu v2

### File Location

`src/kaiju_guardians/ui/menus/pause_menu_v2.py`

### Features

1. **Quick Actions**

   - Resume Game
   - Settings
   - Return to Main Menu
   - Quit to Desktop

2. **Inline Quick Settings**

   - Master Volume slider
   - Music/SFX Volume
   - Brightness adjustment

3. **Game State Display**

   - Current zone/level
   - Character stats
   - Objective progress

4. **Confirmation Dialogs**
   - Quit confirmation
   - Unsaved progress warning

### Visual Layout

```
┌─────────────────────────────────────────────────────────────┐
│  ▌▌ PAUSED                                    Zone: Temple  │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│        ┌────────────────────────────────────────┐           │
│        │           RESUME GAME                   │           │
│        ├────────────────────────────────────────┤           │
│        │           QUICK SETTINGS ▼              │           │
│        │  ┌──────────────────────────────────┐  │           │
│        │  │  Master   ████████████░░░░  80%  │  │           │
│        │  │  Music    ██████████░░░░░░  70%  │  │           │
│        │  │  SFX      ████████████░░░░  80%  │  │           │
│        │  └──────────────────────────────────┘  │           │
│        ├────────────────────────────────────────┤           │
│        │           FULL SETTINGS                 │           │
│        ├────────────────────────────────────────┤           │
│        │           MAIN MENU                     │           │
│        ├────────────────────────────────────────┤           │
│        │           QUIT GAME                     │           │
│        └────────────────────────────────────────┘           │
│                                                              │
├─────────────────────────────────────────────────────────────┤
│  [A] Select   [B] Resume   [↑↓] Navigate                     │
└─────────────────────────────────────────────────────────────┘
```

### Performance

- Target: ≤0.5s response time
- Instant pause on keypress
- No frame drops during transition

---

## Settings Menu v2

### File Location

`src/kaiju_guardians/ui/menus/settings/settings_menu_v2.py`

### Module Structure

```
settings/
├── __init__.py                    # Module exports
├── base_settings_panel.py         # Abstract base class
├── video_settings_panel.py        # Video/display settings
├── audio_settings_panel.py        # Audio/volume settings
├── accessibility_settings_panel.py # Accessibility options
├── controls_settings_panel.py     # Input/key bindings
├── gameplay_settings_panel.py     # Game behavior settings
└── settings_menu_v2.py            # Main settings menu
```

### Categories

#### 1. Video Settings

| Setting          | Type     | Default    | Range/Options                  |
| ---------------- | -------- | ---------- | ------------------------------ |
| Resolution       | Dropdown | 1920x1080  | System-detected                |
| Display Mode     | Dropdown | Fullscreen | Windowed/Fullscreen/Borderless |
| VSync            | Toggle   | On         | On/Off                         |
| FPS Limit        | Slider   | 60         | 30-240                         |
| Quality Preset   | Dropdown | High       | Low/Medium/High/Ultra/Custom   |
| Texture Quality  | Dropdown | High       | Low/Medium/High/Ultra          |
| Shadow Quality   | Dropdown | High       | Low/Medium/High/Ultra          |
| Particle Density | Dropdown | High       | Low/Medium/High/Ultra          |
| Anti-Aliasing    | Dropdown | SMAA       | Off/FXAA/SMAA/MSAA 2x/4x       |
| Brightness       | Slider   | 50         | 0-100                          |
| Gamma            | Slider   | 50         | 0-100                          |

#### 2. Audio Settings

| Setting       | Type     | Default | Range/Options       |
| ------------- | -------- | ------- | ------------------- |
| Master Volume | Slider   | 80      | 0-100               |
| Music Volume  | Slider   | 70      | 0-100               |
| SFX Volume    | Slider   | 80      | 0-100               |
| Voice Volume  | Slider   | 90      | 0-100               |
| Audio Device  | Dropdown | Default | System-detected     |
| Spatial Audio | Toggle   | On      | On/Off              |
| Dynamic Range | Dropdown | Off     | Off/Low/Medium/High |

#### 3. Accessibility Settings

| Setting             | Type     | Default          | Range/Options                          |
| ------------------- | -------- | ---------------- | -------------------------------------- |
| Colorblind Mode     | Dropdown | Off              | Off/Deuteranopia/Protanopia/Tritanopia |
| Text Size           | Dropdown | Medium           | Small/Medium/Large/Extra Large         |
| UI Scale            | Slider   | 100%             | 75-200%                                |
| High Contrast       | Toggle   | Off              | On/Off                                 |
| Motion Reduction    | Dropdown | Off              | Off/Reduced/Minimal                    |
| Subtitles           | Toggle   | On               | On/Off                                 |
| Subtitle Size       | Dropdown | Medium           | Small/Medium/Large/Extra Large         |
| Subtitle Background | Dropdown | Semi-Transparent | None/Semi-Transparent/Opaque           |
| Speaker Labels      | Toggle   | On               | On/Off                                 |
| Audio Cues          | Toggle   | Off              | On/Off                                 |
| Screen Reader       | Toggle   | Off              | On/Off                                 |
| Focus Indicators    | Toggle   | On               | On/Off                                 |

#### 4. Controls Settings

| Setting           | Type     | Default          | Range/Options                        |
| ----------------- | -------- | ---------------- | ------------------------------------ |
| Controller Type   | Dropdown | Keyboard & Mouse | Auto-detected                        |
| Control Preset    | Dropdown | Default          | Default/Alternate/Left-Handed/Custom |
| Mouse Sensitivity | Slider   | 50               | 10-100                               |
| Stick Sensitivity | Slider   | 50               | 10-100                               |
| Deadzone          | Slider   | 15%              | 0-50%                                |
| Invert X Axis     | Toggle   | Off              | On/Off                               |
| Invert Y Axis     | Toggle   | Off              | On/Off                               |
| Vibration         | Toggle   | On               | On/Off                               |

**Default Key Bindings:**
| Action | Primary | Secondary |
|--------|---------|-----------|
| Move Up | W | Up Arrow |
| Move Down | S | Down Arrow |
| Move Left | A | Left Arrow |
| Move Right | D | Right Arrow |
| Jump | Space | - |
| Dash | Left Shift | - |
| Attack | J | - |
| Special Attack | K | - |
| Block/Parry | L | - |
| Ultimate | U | - |
| Interact | E | - |
| Inventory | I | - |
| Map | M | - |
| Pause | Escape | - |

#### 5. Gameplay Settings

| Setting        | Type     | Default | Range/Options                              |
| -------------- | -------- | ------- | ------------------------------------------ |
| Difficulty     | Dropdown | Normal  | Story/Easy/Normal/Hard/Nightmare/Custom    |
| Enemy Damage   | Slider   | 100%    | 25-200%                                    |
| Player Damage  | Slider   | 100%    | 25-200%                                    |
| Aim Assist     | Toggle   | Off     | On/Off                                     |
| Auto Heal      | Toggle   | Off     | On/Off                                     |
| HUD Style      | Dropdown | Full    | Full/Minimal/Immersive/Custom              |
| Health Bar     | Toggle   | On      | On/Off                                     |
| Minimap        | Toggle   | On      | On/Off                                     |
| Damage Numbers | Toggle   | On      | On/Off                                     |
| HUD Opacity    | Slider   | 100%    | 25-100%                                    |
| Tutorials      | Toggle   | On      | On/Off                                     |
| Hints          | Toggle   | On      | On/Off                                     |
| Auto-Save      | Dropdown | Normal  | Off/Frequent/Normal/Infrequent/Checkpoints |
| Co-op Mode     | Toggle   | Off     | On/Off                                     |
| Friendly Fire  | Toggle   | Off     | On/Off                                     |
| Language       | Dropdown | English | 10 languages                               |

### Footer Actions

1. **Reset Defaults** - Reset current category to defaults
2. **Close** - Close without saving (warns if unsaved)
3. **Revert** - Undo all unsaved changes
4. **Apply** - Save changes without closing
5. **Save & Close** - Save and close menu

### Persistence

All settings persist via `SettingsManager`:

- JSON storage in `saves/settings.json`
- Automatic backup rotation (3 backups)
- Validation on load
- Migration support for version changes

---

## Keyboard Navigation

### Global Keys

| Key        | Action                        |
| ---------- | ----------------------------- |
| Escape     | Back/Close                    |
| Enter      | Confirm/Select                |
| Tab        | Next element / Quick settings |
| Shift+Tab  | Previous category             |
| Arrow Keys | Navigate within panel         |
| F1         | Help overlay                  |

### Focus System

- Visual focus ring: 4px width, #F0B428 color
- Tab order follows visual layout
- Focus trapping within dialogs
- Focus memory when switching tabs

---

## Responsive Design

### Breakpoints

| Name      | Resolution | Adjustments                     |
| --------- | ---------- | ------------------------------- |
| Minimum   | 1280x720   | Reduced margins, smaller fonts  |
| Standard  | 1920x1080  | Default layout                  |
| High DPI  | 2560x1440  | Scaled UI elements              |
| 4K        | 3840x2160  | 2x scale factor                 |
| Ultrawide | 2560x1080+ | Centered content with max-width |

### Layout Adaptations

- Sidebar collapses to icons at narrow widths
- Panel content uses scrollable container
- Font sizes scale with resolution
- Touch targets remain ≥48px

---

## Testing Requirements

### Functional Tests

- [ ] All settings persist across sessions
- [ ] Settings apply immediately where possible
- [ ] Revert restores original values
- [ ] Reset applies defaults correctly
- [ ] Unsaved changes dialog appears correctly

### Accessibility Tests

- [ ] Full keyboard navigation works
- [ ] Focus indicators visible
- [ ] Screen reader announcements work
- [ ] Color contrast meets WCAG AA
- [ ] Reduced motion respects preference

### Performance Tests

- [ ] Menu opens in <0.5s
- [ ] No frame drops during navigation
- [ ] Settings save in <100ms
- [ ] Memory usage stable

---

## Implementation Status

| Component                  | Status      | Notes                                 |
| -------------------------- | ----------- | ------------------------------------- |
| MainMenuV2                 | ✅ Complete | Implemented with all features         |
| PauseMenuV2                | ✅ Complete | Quick settings + confirmations        |
| SettingsMenuV2             | ✅ Complete | All 5 category panels                 |
| VideoSettingsPanel         | ✅ Complete | Quality presets working               |
| AudioSettingsPanel         | ✅ Complete | Real-time volume preview              |
| AccessibilitySettingsPanel | ✅ Complete | Full WCAG support                     |
| ControlsSettingsPanel      | ✅ Complete | Key rebinding with conflict detection |
| GameplaySettingsPanel      | ✅ Complete | Difficulty presets + HUD options      |

---

## Related Documents

- [Design System v2](design_system_v2.md)
- [UX Audit Report](../../reports/ux_audit_report.md)
- [Responsive Layouts](../../technical/ui/responsive_layouts.md)

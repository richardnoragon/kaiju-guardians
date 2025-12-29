# VIS-005: Spacing Normalization Audit Report

**Generated**: 2025-12-23T19:09:26.422839+00:00

## Design System v2.0 Spacing Scale

| Token | Value | Use Case |
|-------|-------|----------|
| xs | 4px | Fine spacing, icon gaps |
| sm | 8px | Small padding, compact elements |
| md | 12px | Default element spacing |
| lg | 16px | Standard padding |
| xl | 24px | Section spacing |
| 2xl | 32px | Large section gaps |
| 3xl | 48px | Page-level spacing |

## Summary

- **Files Scanned**: 52
- **Total Findings**: 40
- **HIGH Severity**: 0
- **MEDIUM Severity**: 0
- **LOW Severity**: 40

## Findings by Category

| Category | Count |
|----------|-------|
| spacing | 31 |
| position | 8 |
| offset | 1 |

## Findings by File

| File | Findings |
|------|----------|
| src\kaiju_guardians\ui\menus\settings\video_settings_panel.py | 9 |
| src\kaiju_guardians\ui\menus\settings_menu.py | 6 |
| src\kaiju_guardians\ui\menus\settings\controls_settings_panel.py | 5 |
| src\kaiju_guardians\ui\menus\settings\gameplay_settings_panel.py | 4 |
| src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 3 |
| src\kaiju_guardians\ui\components\label.py | 2 |
| src\kaiju_guardians\ui\core\ui_component_base.py | 2 |
| src\kaiju_guardians\ui\feedback\feedback_menu.py | 2 |
| src\kaiju_guardians\ui\components\button.py | 1 |
| src\kaiju_guardians\ui\components\health_bar.py | 1 |
| src\kaiju_guardians\ui\factories\component_factory.py | 1 |
| src\kaiju_guardians\ui\hud\game_hud.py | 1 |
| src\kaiju_guardians\ui\menus\pause_menu_v2.py | 1 |
| src\kaiju_guardians\ui\menus\settings\audio_settings_panel.py | 1 |
| src\kaiju_guardians\ui\menus\settings\settings_menu_v2.py | 1 |

## Detailed Findings

### HIGH Severity

No HIGH severity findings.

### MEDIUM Severity

No MEDIUM severity findings.

## Recommendations

1. **Create Spacing Constants Module**: Define `src/kaiju_guardians/ui/core/spacing.py` with standard values
2. **Update Theme System**: Extend `get_spacing()` to support all design tokens
3. **Refactor Components**: Replace hardcoded values with theme-based spacing
4. **Add Linting Rule**: Consider adding a custom lint rule to detect non-standard spacing


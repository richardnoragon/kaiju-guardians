# Visual Consistency Audit Report

**Audit ID**: VCA-20251223-141251
**Generated**: 2025-12-23T14:12:51.726650
**Version**: 1.0.0

---

## Executive Summary

| Metric | Value |
|--------|-------|
| Components Audited | 23 |
| Total Findings | 357 |
| Overall Compliance | 31.7% |

### Findings by Severity

| Severity | Count | Action Required |
|----------|-------|-----------------|
| 🔴 Critical | 0 | Must fix before release |
| 🟠 High | 1 | Fix before beta |
| 🟡 Medium | 210 | Fix before release |
| 🔵 Low | 146 | Nice to have |
| ⚪ Info | 0 | Informational |

---

## Component Compliance Scores

| Component | File | Score | Status |
|-----------|------|-------|--------|
| label | src\kaiju_guardians\ui\components\label.py | 0.0% | ✅ |
| panel | src\kaiju_guardians\ui\components\panel.py | 0.0% | ✅ |
| main_menu | src\kaiju_guardians\ui\menus\main_menu.py | 0.0% | ✅ |
| main_menu_v2 | src\kaiju_guardians\ui\menus\main_menu_v2.py | 0.0% | ✅ |
| settings_menu | src\kaiju_guardians\ui\menus\settings_menu.py | 0.0% | ✅ |
| debug_overlay | src\kaiju_guardians\ui\hud\debug_overlay.py | 0.0% | ❌ |
| dialogue_manager | src\kaiju_guardians\ui\dialogue\dialogue_manager.py | 0.0% | ✅ |
| text_scaling | src\kaiju_guardians\ui\themes\text_scaling.py | 0.0% | ✅ |
| dialogue_box | src\kaiju_guardians\ui\dialogue\dialogue_box.py | 5.6% | ✅ |
| dialogue_choice | src\kaiju_guardians\ui\dialogue\dialogue_choice.py | 6.9% | ✅ |
| high_contrast_theme | src\kaiju_guardians\ui\themes\high_contrast_theme.py | 8.7% | ✅ |
| subtitle_overlay | src\kaiju_guardians\ui\dialogue\subtitle_overlay.py | 12.5% | ✅ |
| default_theme | src\kaiju_guardians\ui\themes\default_theme.py | 13.8% | ✅ |
| game_hud_v2 | src\kaiju_guardians\ui\hud\game_hud_v2.py | 26.0% | ✅ |
| health_bar | src\kaiju_guardians\ui\components\health_bar.py | 47.1% | ✅ |
| pause_menu | src\kaiju_guardians\ui\menus\pause_menu.py | 57.1% | ✅ |
| game_hud | src\kaiju_guardians\ui\hud\game_hud.py | 60.0% | ✅ |
| beta_theme | src\kaiju_guardians\ui\themes\beta_theme.py | 60.0% | ✅ |
| pause_menu_v2 | src\kaiju_guardians\ui\menus\pause_menu_v2.py | 63.6% | ❌ |
| button | src\kaiju_guardians\ui\components\button.py | 66.7% | ✅ |
| feedback_menu | src\kaiju_guardians\ui\menus\feedback_menu.py | 100.0% | ✅ |
| satisfaction_prompt | src\kaiju_guardians\ui\hud\satisfaction_prompt.py | 100.0% | ✅ |
| responsive_layouts | src\kaiju_guardians\ui\themes\responsive_layouts.py | 100.0% | ✅ |

---

## Detailed Findings

### Accessibility

#### 🟡 VCA-0028: pause_menu_v2 (line 337)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\pause_menu_v2.py`
- **Issue**: Touch target 130x45px below 48px minimum
- **Recommendation**: Increase to at least 48x48px
- **Reference**: [docs/design/ui/design_system_v2.md#accessibility-standards](docs/design/ui/design_system_v2.md#accessibility-standards)
- **Effort**: 30 minutes

#### 🟡 VCA-0029: pause_menu_v2 (line 346)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\pause_menu_v2.py`
- **Issue**: Touch target 130x45px below 48px minimum
- **Recommendation**: Increase to at least 48x48px
- **Reference**: [docs/design/ui/design_system_v2.md#accessibility-standards](docs/design/ui/design_system_v2.md#accessibility-standards)
- **Effort**: 30 minutes

#### 🟡 VCA-0034: debug_overlay

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\debug_overlay.py`
- **Issue**: Interactive component missing accessible_role
- **Recommendation**: Add accessible_role (e.g., 'button', 'slider')
- **Reference**: [docs/design/ui/design_system_v2.md#accessibility-standards](docs/design/ui/design_system_v2.md#accessibility-standards)
- **Effort**: 15 minutes

#### 🟠 VCA-0033: debug_overlay

- **Severity**: HIGH
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\debug_overlay.py`
- **Issue**: Interactive component missing accessible_name
- **Recommendation**: Add accessible_name parameter for screen readers
- **Reference**: [docs/design/ui/design_system_v2.md#accessibility-standards](docs/design/ui/design_system_v2.md#accessibility-standards)
- **Effort**: 30 minutes

### Animation

#### 🟡 VCA-0009: health_bar

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\components\health_bar.py`
- **Issue**: Animations may not respect motion reduction preference
- **Recommendation**: Add check for reduced motion preference
- **Reference**: [docs/design/ui/design_system_v2.md#motion-reduction](docs/design/ui/design_system_v2.md#motion-reduction)
- **Effort**: 1 hour

#### 🟡 VCA-0016: main_menu

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\main_menu.py`
- **Issue**: Animations may not respect motion reduction preference
- **Recommendation**: Add check for reduced motion preference
- **Reference**: [docs/design/ui/design_system_v2.md#motion-reduction](docs/design/ui/design_system_v2.md#motion-reduction)
- **Effort**: 1 hour

#### 🟡 VCA-0019: main_menu_v2

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\main_menu_v2.py`
- **Issue**: Animations may not respect motion reduction preference
- **Recommendation**: Add check for reduced motion preference
- **Reference**: [docs/design/ui/design_system_v2.md#motion-reduction](docs/design/ui/design_system_v2.md#motion-reduction)
- **Effort**: 1 hour

#### 🟡 VCA-0030: pause_menu_v2

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\pause_menu_v2.py`
- **Issue**: Animations may not respect motion reduction preference
- **Recommendation**: Add check for reduced motion preference
- **Reference**: [docs/design/ui/design_system_v2.md#motion-reduction](docs/design/ui/design_system_v2.md#motion-reduction)
- **Effort**: 1 hour

#### 🟡 VCA-0106: dialogue_box

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: Animations may not respect motion reduction preference
- **Recommendation**: Add check for reduced motion preference
- **Reference**: [docs/design/ui/design_system_v2.md#motion-reduction](docs/design/ui/design_system_v2.md#motion-reduction)
- **Effort**: 1 hour

#### 🟡 VCA-0133: dialogue_choice

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Animations may not respect motion reduction preference
- **Recommendation**: Add check for reduced motion preference
- **Reference**: [docs/design/ui/design_system_v2.md#motion-reduction](docs/design/ui/design_system_v2.md#motion-reduction)
- **Effort**: 1 hour

#### 🟡 VCA-0135: dialogue_manager

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_manager.py`
- **Issue**: Animations may not respect motion reduction preference
- **Recommendation**: Add check for reduced motion preference
- **Reference**: [docs/design/ui/design_system_v2.md#motion-reduction](docs/design/ui/design_system_v2.md#motion-reduction)
- **Effort**: 1 hour

#### 🟡 VCA-0142: subtitle_overlay

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\subtitle_overlay.py`
- **Issue**: Animations may not respect motion reduction preference
- **Recommendation**: Add check for reduced motion preference
- **Reference**: [docs/design/ui/design_system_v2.md#motion-reduction](docs/design/ui/design_system_v2.md#motion-reduction)
- **Effort**: 1 hour

#### 🟡 VCA-0355: high_contrast_theme

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Animations may not respect motion reduction preference
- **Recommendation**: Add check for reduced motion preference
- **Reference**: [docs/design/ui/design_system_v2.md#motion-reduction](docs/design/ui/design_system_v2.md#motion-reduction)
- **Effort**: 1 hour

### Border Style

#### 🔵 VCA-0025: pause_menu_v2 (line 512)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\pause_menu_v2.py`
- **Issue**: Border radius 8px not in design system
- **Recommendation**: Use design token value: 9px
- **Reference**: [docs/design/ui/design_system_v2.md#border-system](docs/design/ui/design_system_v2.md#border-system)
- **Effort**: 10 minutes

#### 🔵 VCA-0026: pause_menu_v2 (line 513)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\pause_menu_v2.py`
- **Issue**: Border radius 8px not in design system
- **Recommendation**: Use design token value: 9px
- **Reference**: [docs/design/ui/design_system_v2.md#border-system](docs/design/ui/design_system_v2.md#border-system)
- **Effort**: 10 minutes

#### 🔵 VCA-0080: game_hud_v2 (line 273)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Border radius 8px not in design system
- **Recommendation**: Use design token value: 9px
- **Reference**: [docs/design/ui/design_system_v2.md#border-system](docs/design/ui/design_system_v2.md#border-system)
- **Effort**: 10 minutes

#### 🔵 VCA-0081: game_hud_v2 (line 283)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Border radius 4px not in design system
- **Recommendation**: Use design token value: 3px
- **Reference**: [docs/design/ui/design_system_v2.md#border-system](docs/design/ui/design_system_v2.md#border-system)
- **Effort**: 10 minutes

#### 🔵 VCA-0082: game_hud_v2 (line 317)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Border radius 8px not in design system
- **Recommendation**: Use design token value: 9px
- **Reference**: [docs/design/ui/design_system_v2.md#border-system](docs/design/ui/design_system_v2.md#border-system)
- **Effort**: 10 minutes

#### 🔵 VCA-0083: game_hud_v2 (line 402)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Border radius 2px not in design system
- **Recommendation**: Use design token value: 3px
- **Reference**: [docs/design/ui/design_system_v2.md#border-system](docs/design/ui/design_system_v2.md#border-system)
- **Effort**: 10 minutes

#### 🔵 VCA-0084: game_hud_v2 (line 417)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Border radius 8px not in design system
- **Recommendation**: Use design token value: 9px
- **Reference**: [docs/design/ui/design_system_v2.md#border-system](docs/design/ui/design_system_v2.md#border-system)
- **Effort**: 10 minutes

#### 🔵 VCA-0085: game_hud_v2 (line 630)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Border radius 8px not in design system
- **Recommendation**: Use design token value: 9px
- **Reference**: [docs/design/ui/design_system_v2.md#border-system](docs/design/ui/design_system_v2.md#border-system)
- **Effort**: 10 minutes

#### 🔵 VCA-0086: game_hud_v2 (line 680)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Border radius 1px not in design system
- **Recommendation**: Use design token value: 3px
- **Reference**: [docs/design/ui/design_system_v2.md#border-system](docs/design/ui/design_system_v2.md#border-system)
- **Effort**: 10 minutes

#### 🔵 VCA-0087: game_hud_v2 (line 706)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Border radius 4px not in design system
- **Recommendation**: Use design token value: 3px
- **Reference**: [docs/design/ui/design_system_v2.md#border-system](docs/design/ui/design_system_v2.md#border-system)
- **Effort**: 10 minutes

#### 🔵 VCA-0088: game_hud_v2 (line 726)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Border radius 4px not in design system
- **Recommendation**: Use design token value: 3px
- **Reference**: [docs/design/ui/design_system_v2.md#border-system](docs/design/ui/design_system_v2.md#border-system)
- **Effort**: 10 minutes

#### 🔵 VCA-0129: dialogue_choice (line 622)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Border radius 12px not in design system
- **Recommendation**: Use design token value: 10px
- **Reference**: [docs/design/ui/design_system_v2.md#border-system](docs/design/ui/design_system_v2.md#border-system)
- **Effort**: 10 minutes

#### 🔵 VCA-0130: dialogue_choice (line 652)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Border radius 4px not in design system
- **Recommendation**: Use design token value: 3px
- **Reference**: [docs/design/ui/design_system_v2.md#border-system](docs/design/ui/design_system_v2.md#border-system)
- **Effort**: 10 minutes

#### 🔵 VCA-0131: dialogue_choice (line 669)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Border radius 4px not in design system
- **Recommendation**: Use design token value: 3px
- **Reference**: [docs/design/ui/design_system_v2.md#border-system](docs/design/ui/design_system_v2.md#border-system)
- **Effort**: 10 minutes

#### 🔵 VCA-0132: dialogue_choice (line 808)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Border radius 2px not in design system
- **Recommendation**: Use design token value: 3px
- **Reference**: [docs/design/ui/design_system_v2.md#border-system](docs/design/ui/design_system_v2.md#border-system)
- **Effort**: 10 minutes

### Color Palette

#### 🟡 VCA-0002: health_bar (line 194)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\components\health_bar.py`
- **Issue**: Color (76,175,80) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0003: health_bar (line 197)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\components\health_bar.py`
- **Issue**: Color (255,235,59) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0004: health_bar (line 200)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\components\health_bar.py`
- **Issue**: Color (244,67,54) is not in design system
- **Recommendation**: Consider using design token 'error_normal': (210, 60, 60)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0005: health_bar (line 297)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\components\health_bar.py`
- **Issue**: Color (50,50,50) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0006: health_bar (line 298)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\components\health_bar.py`
- **Issue**: Color (76,175,80) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0007: health_bar (line 299)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\components\health_bar.py`
- **Issue**: Color (100,100,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0012: panel (line 150)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\components\panel.py`
- **Issue**: Color (45,45,48) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0013: panel (line 155)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\components\panel.py`
- **Issue**: Color (100,100,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0014: main_menu (line 474)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\main_menu.py`
- **Issue**: Color (18,28,58) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0015: main_menu (line 475)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\main_menu.py`
- **Issue**: Color (64,30,84) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0017: main_menu_v2 (line 718)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\main_menu_v2.py`
- **Issue**: Color (18,28,58) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0018: main_menu_v2 (line 719)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\main_menu_v2.py`
- **Issue**: Color (64,30,84) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0021: pause_menu (line 76)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\pause_menu.py`
- **Issue**: Color (255,235,59) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0024: pause_menu_v2 (line 329)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\pause_menu_v2.py`
- **Issue**: Color (255,180,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0035: game_hud (line 81)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud.py`
- **Issue**: Color (30,30,30) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0037: game_hud_v2 (line 325)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (40,40,40) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0038: game_hud_v2 (line 327)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (60,30,30) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0039: game_hud_v2 (line 331)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (40,50,70) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0040: game_hud_v2 (line 336)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (60,60,60) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0041: game_hud_v2 (line 338)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (80,80,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0042: game_hud_v2 (line 340)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (100,150,220) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0043: game_hud_v2 (line 345)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (100,180,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0044: game_hud_v2 (line 347)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (60,60,80) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0045: game_hud_v2 (line 392)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (200,200,200) is not in design system
- **Recommendation**: Consider using design token 'text_secondary': (184, 196, 208)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0046: game_hud_v2 (line 410)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (100,200,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0047: game_hud_v2 (line 426)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0048: game_hud_v2 (line 433)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (100,100,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0049: game_hud_v2 (line 636)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (180,180,200) is not in design system
- **Recommendation**: Consider using design token 'text_secondary': (184, 196, 208)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0050: game_hud_v2 (line 643)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (150,150,170) is not in design system
- **Recommendation**: Consider using design token 'primary_disabled': (120, 140, 160)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0051: game_hud_v2 (line 663)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (255,200,50) is not in design system
- **Recommendation**: Consider using design token 'accent_normal': (240, 180, 40)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0052: game_hud_v2 (line 664)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (100,180,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0053: game_hud_v2 (line 665)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (150,100,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0054: game_hud_v2 (line 668)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (150,150,150) is not in design system
- **Recommendation**: Consider using design token 'text_muted': (120, 136, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0055: game_hud_v2 (line 673)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (100,200,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0056: game_hud_v2 (line 685)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (150,150,150) is not in design system
- **Recommendation**: Consider using design token 'text_muted': (120, 136, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0057: game_hud_v2 (line 686)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (240,240,255) is not in design system
- **Recommendation**: Consider using design token 'text_primary': (255, 255, 255)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0058: game_hud_v2 (line 704)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (40,40,50) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0059: game_hud_v2 (line 732)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (180,180,200) is not in design system
- **Recommendation**: Consider using design token 'text_secondary': (184, 196, 208)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0060: game_hud_v2 (line 767)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (255,200,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0061: game_hud_v2 (line 777)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (180,180,200) is not in design system
- **Recommendation**: Consider using design token 'text_secondary': (184, 196, 208)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0062: game_hud_v2 (line 868)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (40,50,60) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0063: game_hud_v2 (line 892)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (80,100,120) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0064: game_hud_v2 (line 898)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (200,200,220) is not in design system
- **Recommendation**: Consider using design token 'text_secondary': (184, 196, 208)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0065: game_hud_v2 (line 924)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (100,200,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0066: game_hud_v2 (line 929)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (150,220,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0067: game_hud_v2 (line 960)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (255,80,80) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0068: game_hud_v2 (line 961)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (255,200,50) is not in design system
- **Recommendation**: Consider using design token 'accent_normal': (240, 180, 40)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0069: game_hud_v2 (line 962)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (100,255,150) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0070: game_hud_v2 (line 963)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (100,180,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0071: game_hud_v2 (line 964)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (200,200,200) is not in design system
- **Recommendation**: Consider using design token 'text_secondary': (184, 196, 208)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0072: game_hud_v2 (line 1088)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (255,220,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0073: game_hud_v2 (line 1099)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (40,40,50) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0074: game_hud_v2 (line 1120)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (255,100,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0075: game_hud_v2 (line 1122)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (255,180,50) is not in design system
- **Recommendation**: Consider using design token 'accent_normal': (240, 180, 40)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0076: game_hud_v2 (line 1124)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (100,200,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0077: game_hud_v2 (line 1131)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (100,200,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0078: game_hud_v2 (line 1133)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (255,200,50) is not in design system
- **Recommendation**: Consider using design token 'accent_normal': (240, 180, 40)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0079: game_hud_v2 (line 1135)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Color (255,80,80) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0091: dialogue_box (line 131)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: Color (80,100,140) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0092: dialogue_box (line 138)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: Color (240,240,255) is not in design system
- **Recommendation**: Consider using design token 'text_primary': (255, 255, 255)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0093: dialogue_box (line 141)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: Color (255,200,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0094: dialogue_box (line 425)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: Color (60,70,90) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0095: dialogue_box (line 436)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: Color (200,200,220) is not in design system
- **Recommendation**: Consider using design token 'text_secondary': (184, 196, 208)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0096: dialogue_box (line 437)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: Color (255,230,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0097: dialogue_box (line 438)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: Color (100,150,200) is not in design system
- **Recommendation**: Consider using design token 'primary_disabled': (120, 140, 160)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0098: dialogue_box (line 439)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: Color (255,100,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0099: dialogue_box (line 440)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: Color (255,200,150) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0100: dialogue_box (line 441)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: Color (150,200,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0101: dialogue_box (line 442)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: Color (255,180,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0102: dialogue_box (line 446)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: Color (200,200,220) is not in design system
- **Recommendation**: Consider using design token 'text_secondary': (184, 196, 208)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0103: dialogue_box (line 456)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: Color (100,120,160) is not in design system
- **Recommendation**: Consider using design token 'text_muted': (120, 136, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0104: dialogue_box (line 746)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: Color (180,180,200) is not in design system
- **Recommendation**: Consider using design token 'text_secondary': (184, 196, 208)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0108: dialogue_choice (line 128)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (40,50,70) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0109: dialogue_choice (line 131)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (60,80,120) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0110: dialogue_choice (line 134)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (80,120,180) is not in design system
- **Recommendation**: Consider using design token 'primary_disabled': (120, 140, 160)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0111: dialogue_choice (line 137)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (50,50,60) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0112: dialogue_choice (line 140)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (80,60,60) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0113: dialogue_choice (line 144)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (240,240,255) is not in design system
- **Recommendation**: Consider using design token 'text_primary': (255, 255, 255)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0114: dialogue_choice (line 147)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (120,120,140) is not in design system
- **Recommendation**: Consider using design token 'text_muted': (120, 136, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0115: dialogue_choice (line 155)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (100,120,180) is not in design system
- **Recommendation**: Consider using design token 'primary_disabled': (120, 140, 160)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0116: dialogue_choice (line 156)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (100,180,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0117: dialogue_choice (line 157)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (180,80,80) is not in design system
- **Recommendation**: Consider using design token 'error_normal': (210, 60, 60)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0118: dialogue_choice (line 158)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (180,180,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0119: dialogue_choice (line 159)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (180,120,60) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0120: dialogue_choice (line 160)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (180,100,180) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0121: dialogue_choice (line 650)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (40,40,50) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0122: dialogue_choice (line 661)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (200,80,80) is not in design system
- **Recommendation**: Consider using design token 'error_normal': (210, 60, 60)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0123: dialogue_choice (line 663)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (80,150,200) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0124: dialogue_choice (line 756)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (120,160,220) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0125: dialogue_choice (line 769)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (150,150,170) is not in design system
- **Recommendation**: Consider using design token 'primary_disabled': (120, 140, 160)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0126: dialogue_choice (line 790)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (160,160,180) is not in design system
- **Recommendation**: Consider using design token 'primary_disabled': (120, 140, 160)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0127: dialogue_choice (line 806)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (120,100,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0128: dialogue_choice (line 813)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Color (120,100,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0137: subtitle_overlay (line 121)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\subtitle_overlay.py`
- **Issue**: Color (255,200,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0138: subtitle_overlay (line 127)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\subtitle_overlay.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0139: subtitle_overlay (line 134)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\subtitle_overlay.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0140: subtitle_overlay (line 261)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\subtitle_overlay.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0144: beta_theme (line 28)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\beta_theme.py`
- **Issue**: Color (50,130,230) is not in design system
- **Recommendation**: Consider using design token 'primary_hover': (40, 110, 210)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0145: beta_theme (line 34)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\beta_theme.py`
- **Issue**: Color (35,43,51) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0146: beta_theme (line 39)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\beta_theme.py`
- **Issue**: Color (250,190,60) is not in design system
- **Recommendation**: Consider using design token 'accent_normal': (240, 180, 40)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0147: beta_theme (line 40)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\beta_theme.py`
- **Issue**: Color (210,150,10) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0148: beta_theme (line 41)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\beta_theme.py`
- **Issue**: Color (140,120,90) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0149: beta_theme (line 42)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\beta_theme.py`
- **Issue**: Color (245,200,80) is not in design system
- **Recommendation**: Consider using design token 'accent_normal': (240, 180, 40)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0150: beta_theme (line 46)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\beta_theme.py`
- **Issue**: Color (20,198,150) is not in design system
- **Recommendation**: Consider using design token 'success_normal': (0, 170, 120)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0151: beta_theme (line 50)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\beta_theme.py`
- **Issue**: Color (235,90,90) is not in design system
- **Recommendation**: Consider using design token 'error_normal': (210, 60, 60)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0152: default_theme (line 36)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (70,130,180) is not in design system
- **Recommendation**: Consider using design token 'primary_hover': (40, 110, 210)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0153: default_theme (line 37)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (100,160,210) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0154: default_theme (line 38)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (50,110,160) is not in design system
- **Recommendation**: Consider using design token 'primary_normal': (30, 90, 180)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0155: default_theme (line 39)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (150,150,150) is not in design system
- **Recommendation**: Consider using design token 'text_muted': (120, 136, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0156: default_theme (line 40)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (90,150,200) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0157: default_theme (line 44)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (45,45,48) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0158: default_theme (line 45)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (55,55,58) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0159: default_theme (line 46)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (35,35,38) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0160: default_theme (line 47)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (60,60,63) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0161: default_theme (line 48)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (50,50,53) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0162: default_theme (line 54)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (240,240,240) is not in design system
- **Recommendation**: Consider using design token 'text_primary': (255, 255, 255)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0163: default_theme (line 55)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (150,150,150) is not in design system
- **Recommendation**: Consider using design token 'text_muted': (120, 136, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0164: default_theme (line 60)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (100,100,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0165: default_theme (line 61)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (120,120,120) is not in design system
- **Recommendation**: Consider using design token 'text_muted': (120, 136, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0166: default_theme (line 62)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (80,80,80) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0167: default_theme (line 63)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (70,70,70) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0168: default_theme (line 64)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (70,130,180) is not in design system
- **Recommendation**: Consider using design token 'primary_hover': (40, 110, 210)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0169: default_theme (line 68)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (76,175,80) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0170: default_theme (line 71)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (50,50,50) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0171: default_theme (line 75)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (33,150,243) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0172: default_theme (line 79)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (255,193,7) is not in design system
- **Recommendation**: Consider using design token 'accent_normal': (240, 180, 40)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0173: default_theme (line 82)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (244,67,54) is not in design system
- **Recommendation**: Consider using design token 'error_normal': (210, 60, 60)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0174: default_theme (line 86)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (76,175,80) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0175: default_theme (line 145)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (255,0,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0176: default_theme (line 152)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\default_theme.py`
- **Issue**: Color (255,0,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0177: high_contrast_theme (line 91)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0178: high_contrast_theme (line 96)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0179: high_contrast_theme (line 102)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,255,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0180: high_contrast_theme (line 103)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0181: high_contrast_theme (line 108)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0182: high_contrast_theme (line 109)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0183: high_contrast_theme (line 114)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0184: high_contrast_theme (line 115)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,200,0) is not in design system
- **Recommendation**: Consider using design token 'accent_normal': (240, 180, 40)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0185: high_contrast_theme (line 121)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (180,0,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0186: high_contrast_theme (line 126)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0187: high_contrast_theme (line 127)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,200,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0188: high_contrast_theme (line 342)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0189: high_contrast_theme (line 343)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (20,20,20) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0190: high_contrast_theme (line 344)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (10,10,10) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0191: high_contrast_theme (line 345)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (30,30,30) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0192: high_contrast_theme (line 346)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (10,10,10) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0193: high_contrast_theme (line 351)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (240,240,240) is not in design system
- **Recommendation**: Consider using design token 'text_primary': (255, 255, 255)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0194: high_contrast_theme (line 352)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (160,160,160) is not in design system
- **Recommendation**: Consider using design token 'primary_disabled': (120, 140, 160)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0195: high_contrast_theme (line 356)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,220,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0196: high_contrast_theme (line 357)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,240,80) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0197: high_contrast_theme (line 358)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (200,170,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0198: high_contrast_theme (line 359)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (120,100,40) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0199: high_contrast_theme (line 360)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,255,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0200: high_contrast_theme (line 363)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0201: high_contrast_theme (line 364)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (100,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0202: high_contrast_theme (line 365)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,200,200) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0203: high_contrast_theme (line 366)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (60,120,120) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0204: high_contrast_theme (line 367)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (150,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0205: high_contrast_theme (line 371)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,255,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0206: high_contrast_theme (line 372)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (200,200,200) is not in design system
- **Recommendation**: Consider using design token 'text_secondary': (184, 196, 208)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0207: high_contrast_theme (line 373)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (100,100,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0208: high_contrast_theme (line 374)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0209: high_contrast_theme (line 377)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0210: high_contrast_theme (line 378)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0211: high_contrast_theme (line 379)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,200,200) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0212: high_contrast_theme (line 380)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (60,120,120) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0213: high_contrast_theme (line 381)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0214: high_contrast_theme (line 384)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,100,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0215: high_contrast_theme (line 385)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,150,150) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0216: high_contrast_theme (line 387)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (120,60,60) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0217: high_contrast_theme (line 388)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,120,120) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0218: high_contrast_theme (line 391)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (100,255,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0219: high_contrast_theme (line 392)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (150,255,150) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0220: high_contrast_theme (line 393)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (50,200,50) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0221: high_contrast_theme (line 394)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (60,120,60) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0222: high_contrast_theme (line 395)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (120,255,120) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0223: high_contrast_theme (line 398)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,200,0) is not in design system
- **Recommendation**: Consider using design token 'accent_normal': (240, 180, 40)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0224: high_contrast_theme (line 399)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,220,80) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0225: high_contrast_theme (line 400)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (200,160,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0226: high_contrast_theme (line 401)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (120,100,40) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0227: high_contrast_theme (line 402)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,220,60) is not in design system
- **Recommendation**: Consider using design token 'accent_normal': (240, 180, 40)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0228: high_contrast_theme (line 413)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (240,240,240) is not in design system
- **Recommendation**: Consider using design token 'text_primary': (255, 255, 255)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0229: high_contrast_theme (line 414)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (230,230,230) is not in design system
- **Recommendation**: Consider using design token 'text_primary': (255, 255, 255)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0230: high_contrast_theme (line 416)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (235,235,235) is not in design system
- **Recommendation**: Consider using design token 'text_primary': (255, 255, 255)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0231: high_contrast_theme (line 419)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0232: high_contrast_theme (line 420)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0233: high_contrast_theme (line 421)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (30,30,30) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0234: high_contrast_theme (line 422)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (100,100,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0235: high_contrast_theme (line 423)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0236: high_contrast_theme (line 426)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,180) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0237: high_contrast_theme (line 427)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,220) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0238: high_contrast_theme (line 428)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,140) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0239: high_contrast_theme (line 429)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (100,100,160) is not in design system
- **Recommendation**: Consider using design token 'text_muted': (120, 136, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0240: high_contrast_theme (line 430)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,200) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0241: high_contrast_theme (line 433)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,100,150) is not in design system
- **Recommendation**: Consider using design token 'primary_pressed': (20, 70, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0242: high_contrast_theme (line 434)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,120,180) is not in design system
- **Recommendation**: Consider using design token 'primary_normal': (30, 90, 180)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0243: high_contrast_theme (line 435)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,80,120) is not in design system
- **Recommendation**: Consider using design token 'primary_pressed': (20, 70, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0244: high_contrast_theme (line 436)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (80,120,140) is not in design system
- **Recommendation**: Consider using design token 'text_muted': (120, 136, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0245: high_contrast_theme (line 437)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,110,160) is not in design system
- **Recommendation**: Consider using design token 'primary_normal': (30, 90, 180)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0246: high_contrast_theme (line 440)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0247: high_contrast_theme (line 441)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,180) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0248: high_contrast_theme (line 442)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (40,40,40) is not in design system
- **Recommendation**: Consider using design token 'background_hover': (24, 34, 42)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0249: high_contrast_theme (line 443)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (150,150,150) is not in design system
- **Recommendation**: Consider using design token 'text_muted': (120, 136, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0250: high_contrast_theme (line 444)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,100,150) is not in design system
- **Recommendation**: Consider using design token 'primary_pressed': (20, 70, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0251: high_contrast_theme (line 447)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,100,150) is not in design system
- **Recommendation**: Consider using design token 'primary_pressed': (20, 70, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0252: high_contrast_theme (line 448)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,100,150) is not in design system
- **Recommendation**: Consider using design token 'primary_pressed': (20, 70, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0253: high_contrast_theme (line 449)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,80,120) is not in design system
- **Recommendation**: Consider using design token 'primary_pressed': (20, 70, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0254: high_contrast_theme (line 450)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (80,120,140) is not in design system
- **Recommendation**: Consider using design token 'text_muted': (120, 136, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0255: high_contrast_theme (line 451)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,100,150) is not in design system
- **Recommendation**: Consider using design token 'primary_pressed': (20, 70, 150)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0256: high_contrast_theme (line 454)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (180,0,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0257: high_contrast_theme (line 455)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (200,0,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0258: high_contrast_theme (line 456)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (140,0,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0259: high_contrast_theme (line 457)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (160,80,80) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0260: high_contrast_theme (line 458)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (190,0,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0261: high_contrast_theme (line 461)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,120,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0262: high_contrast_theme (line 462)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,150,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0263: high_contrast_theme (line 463)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,100,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0264: high_contrast_theme (line 464)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (80,140,80) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0265: high_contrast_theme (line 465)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,130,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0266: high_contrast_theme (line 468)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (180,100,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0267: high_contrast_theme (line 469)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (200,120,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0268: high_contrast_theme (line 470)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (140,80,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0269: high_contrast_theme (line 471)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (160,120,80) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0270: high_contrast_theme (line 472)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (190,110,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0271: high_contrast_theme (line 482)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0272: high_contrast_theme (line 483)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (20,20,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0273: high_contrast_theme (line 484)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (10,10,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0274: high_contrast_theme (line 485)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (30,30,20) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0275: high_contrast_theme (line 486)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (10,10,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0276: high_contrast_theme (line 489)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,255,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0277: high_contrast_theme (line 490)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,255,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0278: high_contrast_theme (line 491)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (230,230,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0279: high_contrast_theme (line 492)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (150,150,50) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0280: high_contrast_theme (line 493)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,255,50) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0281: high_contrast_theme (line 497)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,255,200) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0282: high_contrast_theme (line 498)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (220,220,220) is not in design system
- **Recommendation**: Consider using design token 'text_secondary': (184, 196, 208)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0283: high_contrast_theme (line 499)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (140,140,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0284: high_contrast_theme (line 500)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,255,150) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0285: high_contrast_theme (line 503)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0286: high_contrast_theme (line 504)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (100,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0287: high_contrast_theme (line 505)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,200,200) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0288: high_contrast_theme (line 506)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (60,130,130) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0289: high_contrast_theme (line 507)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (150,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0290: high_contrast_theme (line 510)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,255,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0291: high_contrast_theme (line 512)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (200,200,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0292: high_contrast_theme (line 513)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (100,100,50) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0293: high_contrast_theme (line 514)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0294: high_contrast_theme (line 517)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0295: high_contrast_theme (line 518)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0296: high_contrast_theme (line 519)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,200,200) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0297: high_contrast_theme (line 520)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (60,130,130) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0298: high_contrast_theme (line 521)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0299: high_contrast_theme (line 524)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,100,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0300: high_contrast_theme (line 525)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,150,150) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0301: high_contrast_theme (line 527)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (130,70,70) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0302: high_contrast_theme (line 528)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,120,120) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0303: high_contrast_theme (line 531)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (100,255,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0304: high_contrast_theme (line 532)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (150,255,150) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0305: high_contrast_theme (line 533)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (50,200,50) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0306: high_contrast_theme (line 534)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (70,130,70) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0307: high_contrast_theme (line 535)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (120,255,120) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0308: high_contrast_theme (line 538)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,180,0) is not in design system
- **Recommendation**: Consider using design token 'accent_normal': (240, 180, 40)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0309: high_contrast_theme (line 539)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,200,80) is not in design system
- **Recommendation**: Consider using design token 'accent_normal': (240, 180, 40)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0310: high_contrast_theme (line 540)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (200,140,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0311: high_contrast_theme (line 541)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (130,100,40) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0312: high_contrast_theme (line 542)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,200,50) is not in design system
- **Recommendation**: Consider using design token 'accent_normal': (240, 180, 40)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0313: high_contrast_theme (line 552)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,0,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0314: high_contrast_theme (line 553)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,20,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0315: high_contrast_theme (line 554)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,10,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0316: high_contrast_theme (line 555)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (20,30,20) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🔵 VCA-0317: high_contrast_theme (line 556)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,10,0) is not in design system
- **Recommendation**: Consider using design token 'background_normal': (16, 24, 32)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0318: high_contrast_theme (line 559)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0319: high_contrast_theme (line 560)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (100,255,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0320: high_contrast_theme (line 561)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,230,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0321: high_contrast_theme (line 562)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (50,150,50) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0322: high_contrast_theme (line 563)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (50,255,50) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0323: high_contrast_theme (line 567)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (200,255,200) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🔵 VCA-0324: high_contrast_theme (line 568)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (220,220,220) is not in design system
- **Recommendation**: Consider using design token 'text_secondary': (184, 196, 208)
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 15 minutes

#### 🟡 VCA-0325: high_contrast_theme (line 569)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (100,140,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0326: high_contrast_theme (line 570)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (150,255,150) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0327: high_contrast_theme (line 573)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0328: high_contrast_theme (line 574)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (100,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0329: high_contrast_theme (line 575)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,200,200) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0330: high_contrast_theme (line 576)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (60,130,130) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0331: high_contrast_theme (line 577)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (150,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0332: high_contrast_theme (line 580)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0333: high_contrast_theme (line 582)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,200,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0334: high_contrast_theme (line 583)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (50,100,50) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0335: high_contrast_theme (line 584)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0336: high_contrast_theme (line 587)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0337: high_contrast_theme (line 588)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0338: high_contrast_theme (line 589)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,200,200) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0339: high_contrast_theme (line 590)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (60,130,130) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0340: high_contrast_theme (line 591)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (0,255,255) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0341: high_contrast_theme (line 594)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,100,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0342: high_contrast_theme (line 595)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,150,150) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0343: high_contrast_theme (line 597)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (130,70,70) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0344: high_contrast_theme (line 598)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,120,120) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0345: high_contrast_theme (line 601)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (100,255,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0346: high_contrast_theme (line 602)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (150,255,150) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0347: high_contrast_theme (line 603)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (50,200,50) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0348: high_contrast_theme (line 604)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (70,130,70) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0349: high_contrast_theme (line 605)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (120,255,120) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0350: high_contrast_theme (line 608)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,255,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0351: high_contrast_theme (line 609)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,255,100) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0352: high_contrast_theme (line 610)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (200,200,0) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0353: high_contrast_theme (line 611)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (130,130,50) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

#### 🟡 VCA-0354: high_contrast_theme (line 612)

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\high_contrast_theme.py`
- **Issue**: Color (255,255,80) not found in design system
- **Recommendation**: Add to design system or use existing token
- **Reference**: [docs/design/ui/design_system_v2.md#color-palette](docs/design/ui/design_system_v2.md#color-palette)
- **Effort**: 30 minutes

### Component State

#### 🟡 VCA-0001: button

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\components\button.py`
- **Issue**: Missing state handling for: NORMAL, HOVER, PRESSED, DISABLED, FOCUSED
- **Recommendation**: Implement visual feedback for all states
- **Reference**: [docs/design/ui/design_system_v2.md#component-states](docs/design/ui/design_system_v2.md#component-states)
- **Effort**: 1 hour

#### 🟡 VCA-0010: health_bar

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\components\health_bar.py`
- **Issue**: Missing state handling for: NORMAL, HOVER, PRESSED, DISABLED, FOCUSED
- **Recommendation**: Implement visual feedback for all states
- **Reference**: [docs/design/ui/design_system_v2.md#component-states](docs/design/ui/design_system_v2.md#component-states)
- **Effort**: 1 hour

#### 🟡 VCA-0011: label

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\components\label.py`
- **Issue**: Missing state handling for: NORMAL, HOVER, PRESSED, DISABLED, FOCUSED
- **Recommendation**: Implement visual feedback for all states
- **Reference**: [docs/design/ui/design_system_v2.md#component-states](docs/design/ui/design_system_v2.md#component-states)
- **Effort**: 1 hour

#### 🟡 VCA-0020: main_menu_v2

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\main_menu_v2.py`
- **Issue**: Missing state handling for: NORMAL, HOVER, DISABLED, FOCUSED
- **Recommendation**: Implement visual feedback for all states
- **Reference**: [docs/design/ui/design_system_v2.md#component-states](docs/design/ui/design_system_v2.md#component-states)
- **Effort**: 1 hour

#### 🟡 VCA-0023: pause_menu

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\pause_menu.py`
- **Issue**: Missing state handling for: NORMAL, HOVER, PRESSED, DISABLED, FOCUSED
- **Recommendation**: Implement visual feedback for all states
- **Reference**: [docs/design/ui/design_system_v2.md#component-states](docs/design/ui/design_system_v2.md#component-states)
- **Effort**: 1 hour

#### 🟡 VCA-0031: pause_menu_v2

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\pause_menu_v2.py`
- **Issue**: Missing state handling for: NORMAL, HOVER, PRESSED, DISABLED, FOCUSED
- **Recommendation**: Implement visual feedback for all states
- **Reference**: [docs/design/ui/design_system_v2.md#component-states](docs/design/ui/design_system_v2.md#component-states)
- **Effort**: 1 hour

#### 🟡 VCA-0032: settings_menu

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\settings_menu.py`
- **Issue**: Missing state handling for: NORMAL, HOVER, DISABLED, FOCUSED
- **Recommendation**: Implement visual feedback for all states
- **Reference**: [docs/design/ui/design_system_v2.md#component-states](docs/design/ui/design_system_v2.md#component-states)
- **Effort**: 1 hour

#### 🟡 VCA-0036: game_hud

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud.py`
- **Issue**: Missing state handling for: NORMAL, HOVER, PRESSED, DISABLED, FOCUSED
- **Recommendation**: Implement visual feedback for all states
- **Reference**: [docs/design/ui/design_system_v2.md#component-states](docs/design/ui/design_system_v2.md#component-states)
- **Effort**: 1 hour

#### 🟡 VCA-0090: game_hud_v2

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Missing state handling for: NORMAL, HOVER, PRESSED, DISABLED, FOCUSED
- **Recommendation**: Implement visual feedback for all states
- **Reference**: [docs/design/ui/design_system_v2.md#component-states](docs/design/ui/design_system_v2.md#component-states)
- **Effort**: 1 hour

#### 🟡 VCA-0107: dialogue_box

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: Missing state handling for: NORMAL, HOVER, PRESSED, DISABLED, FOCUSED
- **Recommendation**: Implement visual feedback for all states
- **Reference**: [docs/design/ui/design_system_v2.md#component-states](docs/design/ui/design_system_v2.md#component-states)
- **Effort**: 1 hour

#### 🟡 VCA-0134: dialogue_choice

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_choice.py`
- **Issue**: Missing state handling for: PRESSED, FOCUSED
- **Recommendation**: Implement visual feedback for all states
- **Reference**: [docs/design/ui/design_system_v2.md#component-states](docs/design/ui/design_system_v2.md#component-states)
- **Effort**: 1 hour

#### 🟡 VCA-0136: dialogue_manager

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_manager.py`
- **Issue**: Missing state handling for: NORMAL, HOVER, PRESSED, DISABLED, FOCUSED
- **Recommendation**: Implement visual feedback for all states
- **Reference**: [docs/design/ui/design_system_v2.md#component-states](docs/design/ui/design_system_v2.md#component-states)
- **Effort**: 1 hour

#### 🟡 VCA-0143: subtitle_overlay

- **Severity**: MEDIUM
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\subtitle_overlay.py`
- **Issue**: Missing state handling for: NORMAL, HOVER, PRESSED, DISABLED, FOCUSED
- **Recommendation**: Implement visual feedback for all states
- **Reference**: [docs/design/ui/design_system_v2.md#component-states](docs/design/ui/design_system_v2.md#component-states)
- **Effort**: 1 hour

### Spacing

#### 🔵 VCA-0008: health_bar (line 225)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\components\health_bar.py`
- **Issue**: spacing value 6px is not on 4px grid
- **Recommendation**: Use nearest value: 4px
- **Reference**: [docs/design/ui/design_system_v2.md#spacing-system](docs/design/ui/design_system_v2.md#spacing-system)
- **Effort**: 10 minutes

#### 🔵 VCA-0022: pause_menu (line 84)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\pause_menu.py`
- **Issue**: spacing value 75px is not on 4px grid
- **Recommendation**: Use nearest value: 64px
- **Reference**: [docs/design/ui/design_system_v2.md#spacing-system](docs/design/ui/design_system_v2.md#spacing-system)
- **Effort**: 10 minutes

#### 🔵 VCA-0105: dialogue_box (line 663)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\dialogue_box.py`
- **Issue**: margin value 15px is not on 4px grid
- **Recommendation**: Use nearest value: 16px
- **Reference**: [docs/design/ui/design_system_v2.md#spacing-system](docs/design/ui/design_system_v2.md#spacing-system)
- **Effort**: 10 minutes

### Typography

#### 🔵 VCA-0027: pause_menu_v2 (line 188)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\menus\pause_menu_v2.py`
- **Issue**: Font size 32px not in type scale
- **Recommendation**: Use design token: 28px
- **Reference**: [docs/design/ui/design_system_v2.md#typography](docs/design/ui/design_system_v2.md#typography)
- **Effort**: 10 minutes

#### 🔵 VCA-0089: game_hud_v2 (line 1275)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\hud\game_hud_v2.py`
- **Issue**: Font size 22px not in type scale
- **Recommendation**: Use design token: 20px
- **Reference**: [docs/design/ui/design_system_v2.md#typography](docs/design/ui/design_system_v2.md#typography)
- **Effort**: 10 minutes

#### 🔵 VCA-0141: subtitle_overlay (line 262)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\dialogue\subtitle_overlay.py`
- **Issue**: Font size 26px not in type scale
- **Recommendation**: Use design token: 24px
- **Reference**: [docs/design/ui/design_system_v2.md#typography](docs/design/ui/design_system_v2.md#typography)
- **Effort**: 10 minutes

#### 🔵 VCA-0356: text_scaling (line 52)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\text_scaling.py`
- **Issue**: Font size 8px not in type scale
- **Recommendation**: Use design token: 10px
- **Reference**: [docs/design/ui/design_system_v2.md#typography](docs/design/ui/design_system_v2.md#typography)
- **Effort**: 10 minutes

#### 🔵 VCA-0357: text_scaling (line 53)

- **Severity**: LOW
- **File**: `C:\Users\HP1\kaiju-guardians\src\kaiju_guardians\ui\themes\text_scaling.py`
- **Issue**: Font size 128px not in type scale
- **Recommendation**: Use design token: 48px
- **Reference**: [docs/design/ui/design_system_v2.md#typography](docs/design/ui/design_system_v2.md#typography)
- **Effort**: 10 minutes

---

## Prioritized Task List

| ID | Priority | Component | Issues | Effort | Description |
|----|----------|-----------|--------|--------|-------------|
| VPT-001 | 🟠 HIGH | debug_overlay | 1 | 30 minutes | Fix 1 high issues in debug_overlay |
| VPT-002 | 🟡 MEDIUM | button | 1 | 1.0 hours | Fix 1 medium issues in button |
| VPT-003 | 🟡 MEDIUM | health_bar | 6 | 4.0 hours | Fix 6 medium issues in health_bar |
| VPT-004 | 🟡 MEDIUM | label | 1 | 1.0 hours | Fix 1 medium issues in label |
| VPT-005 | 🟡 MEDIUM | panel | 1 | 30 minutes | Fix 1 medium issues in panel |
| VPT-006 | 🟡 MEDIUM | main_menu | 2 | 1.5 hours | Fix 2 medium issues in main_menu |
| VPT-007 | 🟡 MEDIUM | main_menu_v2 | 3 | 2.5 hours | Fix 3 medium issues in main_menu_v2 |
| VPT-008 | 🟡 MEDIUM | pause_menu | 2 | 1.5 hours | Fix 2 medium issues in pause_menu |
| VPT-009 | 🟡 MEDIUM | pause_menu_v2 | 5 | 3.5 hours | Fix 5 medium issues in pause_menu_v2 |
| VPT-010 | 🟡 MEDIUM | settings_menu | 1 | 1.0 hours | Fix 1 medium issues in settings_menu |
| VPT-011 | 🟡 MEDIUM | debug_overlay | 1 | 15 minutes | Fix 1 medium issues in debug_overlay |
| VPT-012 | 🟡 MEDIUM | game_hud | 1 | 1.0 hours | Fix 1 medium issues in game_hud |
| VPT-013 | 🟡 MEDIUM | game_hud_v2 | 22 | 1.4 days | Fix 22 medium issues in game_hud_v2 |
| VPT-014 | 🟡 MEDIUM | dialogue_box | 10 | 6.0 hours | Fix 10 medium issues in dialogue_box |
| VPT-015 | 🟡 MEDIUM | dialogue_choice | 12 | 7.0 hours | Fix 12 medium issues in dialogue_choice |
| VPT-016 | 🟡 MEDIUM | dialogue_manager | 2 | 2.0 hours | Fix 2 medium issues in dialogue_manager |
| VPT-017 | 🟡 MEDIUM | subtitle_overlay | 3 | 2.5 hours | Fix 3 medium issues in subtitle_overlay |
| VPT-018 | 🟡 MEDIUM | beta_theme | 2 | 1.0 hours | Fix 2 medium issues in beta_theme |
| VPT-019 | 🟡 MEDIUM | default_theme | 10 | 5.0 hours | Fix 10 medium issues in default_theme |
| VPT-020 | 🟡 MEDIUM | high_contrast_theme | 125 | 7.9 days | Fix 125 medium issues in high_contrast_theme |
| VPT-021 | 🔵 LOW | health_bar | 3 | 40 minutes | Fix 3 low issues in health_bar |
| VPT-022 | 🔵 LOW | panel | 1 | 15 minutes | Fix 1 low issues in panel |
| VPT-023 | 🔵 LOW | main_menu | 1 | 15 minutes | Fix 1 low issues in main_menu |
| VPT-024 | 🔵 LOW | main_menu_v2 | 1 | 15 minutes | Fix 1 low issues in main_menu_v2 |
| VPT-025 | 🔵 LOW | pause_menu | 1 | 10 minutes | Fix 1 low issues in pause_menu |
| VPT-026 | 🔵 LOW | pause_menu_v2 | 3 | 30 minutes | Fix 3 low issues in pause_menu_v2 |
| VPT-027 | 🔵 LOW | game_hud | 1 | 15 minutes | Fix 1 low issues in game_hud |
| VPT-028 | 🔵 LOW | game_hud_v2 | 32 | 7.2 hours | Fix 32 low issues in game_hud_v2 |
| VPT-029 | 🔵 LOW | dialogue_box | 7 | 1.7 hours | Fix 7 low issues in dialogue_box |
| VPT-030 | 🔵 LOW | dialogue_choice | 15 | 3.4 hours | Fix 15 low issues in dialogue_choice |
| VPT-031 | 🔵 LOW | subtitle_overlay | 4 | 55 minutes | Fix 4 low issues in subtitle_overlay |
| VPT-032 | 🔵 LOW | beta_theme | 6 | 1.5 hours | Fix 6 low issues in beta_theme |
| VPT-033 | 🔵 LOW | default_theme | 15 | 3.8 hours | Fix 15 low issues in default_theme |
| VPT-034 | 🔵 LOW | high_contrast_theme | 54 | 1.7 days | Fix 54 low issues in high_contrast_theme |
| VPT-035 | 🔵 LOW | text_scaling | 2 | 20 minutes | Fix 2 low issues in text_scaling |

---

## Next Steps

1. Address all CRITICAL findings immediately
2. Review HIGH priority items with UX Lead
3. Schedule MEDIUM priority fixes for next sprint
4. Add LOW priority items to backlog

---

*Report generated by Visual Consistency Auditor v1.0.0*
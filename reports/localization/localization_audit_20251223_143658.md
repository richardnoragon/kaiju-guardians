# Localization Preparation Audit Report

**Generated**: 2025-12-23T13:36:58Z
**Readiness Score**: 35.0%

## Executive Summary

| Metric | Value |
|--------|-------|
| Hardcoded Strings | 81 |
| Layout Issues | 11 |
| Font Issues | 14 |
| Readiness Score | 35.0% |

## Prioritized Recommendations

### [P0] Externalize high-priority hardcoded strings

**Category**: text_extraction
**Effort**: 100 minutes

Found 10 high-priority hardcoded strings that should be moved to localization files

**Action**: Run extract_ui_text.py and update source files

### [P0] Install CJK fonts

**Category**: font_support
**Effort**: 30 minutes

Missing fonts for East Asian language support

**Action**: Download and install Noto Sans CJK fonts

### [P1] Externalize medium-priority strings

**Category**: text_extraction
**Effort**: 150 minutes

Found 30 additional strings to externalize

**Action**: Review and externalize strings

## Hardcoded Strings

### HIGH Priority (10)

| Text | File | Line | Context |
|------|------|------|---------|
| `↑↓ Navigate  |  Enter Select  |  Esc Bac...` | src\kaiju_guardians\ui\menus\main_menu_v2.py | 614 | keyword:text |
| `Hold to confirm toggle` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 342 | keyword:label |
| `Dynamic range compression selection` | src\kaiju_guardians\ui\menus\settings\audio_settings_panel.py | 280 | keyword:label |
| `Auto-save frequency selection` | src\kaiju_guardians\ui\menus\settings\gameplay_settings_panel.py | 397 | keyword:label |
| `Confirm overwrite toggle` | src\kaiju_guardians\ui\menus\settings\gameplay_settings_panel.py | 409 | keyword:label |
| `Hi! Press the arrow keys to walk around!` | src\kaiju_guardians\gameplay\tutorial\tutorial_manager.py | 1091 | keyword:text |
| `Combat tutorial. Press Space bar or A bu...` | src\kaiju_guardians\gameplay\tutorial\tutorial_manager.py | 1165 | keyword:text |
| `Press Space to perform a basic attack` | src\kaiju_guardians\gameplay\tutorial\tutorial_manager.py | 1175 | keyword:text |
| `Press Shift to dodge and avoid enemy att...` | src\kaiju_guardians\gameplay\tutorial\tutorial_manager.py | 1202 | keyword:text |
| `Press SHIFT to dodge away!` | src\kaiju_guardians\gameplay\tutorial\tutorial_manager.py | 1203 | keyword:text |

### MEDIUM Priority (30)

| Text | File | Line | Context |
|------|------|------|---------|
| `Feedback content is required` | src\kaiju_guardians\ui\feedback\feedback_form.py | 546 | unknown |
| `Thank you for your feedback!` | src\kaiju_guardians\ui\feedback\feedback_form.py | 613 | unknown |
| `Colorblind mode selection` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 149 | keyword:label |
| `High contrast mode toggle` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 189 | keyword:label |
| `Motion reduction selection` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 202 | keyword:label |
| `Subtitle size selection` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 240 | keyword:label |
| `Subtitle background selection` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 253 | keyword:label |
| `Subtitle background opacity slider` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 268 | keyword:label |
| `Speaker identification toggle` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 280 | keyword:label |
| `Sound captions toggle` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 292 | keyword:label |
| `Navigation sounds toggle` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 329 | keyword:label |
| `Focus indicators toggle` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 369 | keyword:label |
| `Sound effects volume slider` | src\kaiju_guardians\ui\menus\settings\audio_settings_panel.py | 184 | keyword:label |
| `Audio output device selection` | src\kaiju_guardians\ui\menus\settings\audio_settings_panel.py | 255 | keyword:label |
| `Controller type selection` | src\kaiju_guardians\ui\menus\settings\controls_settings_panel.py | 220 | keyword:label |
| `Control preset selection` | src\kaiju_guardians\ui\menus\settings\controls_settings_panel.py | 232 | keyword:label |
| `Mouse sensitivity slider` | src\kaiju_guardians\ui\menus\settings\controls_settings_panel.py | 248 | keyword:label |
| `Stick sensitivity slider` | src\kaiju_guardians\ui\menus\settings\controls_settings_panel.py | 263 | keyword:label |
| `Damage numbers toggle` | src\kaiju_guardians\ui\menus\settings\gameplay_settings_panel.py | 331 | keyword:label |
| `Display resolution selection` | src\kaiju_guardians\ui\menus\settings\video_settings_panel.py | 169 | keyword:label |
| ... and 10 more | | | |

### LOW Priority (41)

| Text | File | Line | Context |
|------|------|------|---------|
| `Start Game` | src\kaiju_guardians\ui\__init__.py | 28 | keyword:text |
| `Form not initialized` | src\kaiju_guardians\ui\feedback\feedback_form.py | 538 | unknown |
| `Title is required` | src\kaiju_guardians\ui\feedback\feedback_form.py | 542 | unknown |
| `body` | src\kaiju_guardians\ui\themes\text_scaling.py | 210 | keyword:text |
| `Hello World` | src\kaiju_guardians\ui\themes\text_scaling.py | 217 | keyword:text |
| `Text size selection` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 162 | keyword:label |
| `UI scale slider` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 177 | keyword:label |
| `Screen shake toggle` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 214 | keyword:label |
| `Subtitles toggle` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 227 | keyword:label |
| `Audio cues toggle` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 305 | keyword:label |
| `Screen reader toggle` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 317 | keyword:label |
| `Input timing slider` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 357 | keyword:label |
| `Sticky keys toggle` | src\kaiju_guardians\ui\menus\settings\accessibility_settings_panel.py | 381 | keyword:label |
| `Master volume slider` | src\kaiju_guardians\ui\menus\settings\audio_settings_panel.py | 154 | keyword:label |
| `Music volume slider` | src\kaiju_guardians\ui\menus\settings\audio_settings_panel.py | 169 | keyword:label |
| `Voice volume slider` | src\kaiju_guardians\ui\menus\settings\audio_settings_panel.py | 199 | keyword:label |
| `Spatial audio toggle` | src\kaiju_guardians\ui\menus\settings\audio_settings_panel.py | 267 | keyword:label |
| `Deadzone slider` | src\kaiju_guardians\ui\menus\settings\controls_settings_panel.py | 278 | keyword:label |
| `Invert X axis toggle` | src\kaiju_guardians\ui\menus\settings\controls_settings_panel.py | 290 | keyword:label |
| `Invert Y axis toggle` | src\kaiju_guardians\ui\menus\settings\controls_settings_panel.py | 301 | keyword:label |
| ... and 21 more | | | |

## Layout Flexibility Issues

| Element | Language | Expansion | Severity | Recommendation |
|---------|----------|-----------|----------|----------------|
| apply_cfea419c | DE | 1.6x | MEDIUM | Verify layout handles expansion |
| close_bbfa773e | DE | 1.6x | MEDIUM | Verify layout handles expansion |
| dodge_fa62f1e6 | DE | 1.67x | MEDIUM | Verify layout handles expansion |
| gamma_cba508b1 | DE | 1.6x | MEDIUM | Verify layout handles expansion |
| godzilla_80a8323a | DE | 1.62x | MEDIUM | Verify layout handles expansion |
| minimap_03000e5d | DE | 1.57x | MEDIUM | Verify layout handles expansion |
| paused_cd5d07c9 | DE | 1.67x | MEDIUM | Verify layout handles expansion |
| save_efc007a3 | DE | 1.75x | MEDIUM | Verify layout handles expansion |
| summary_12b71c3e | DE | 1.57x | MEDIUM | Verify layout handles expansion |
| test_640ab2ba | DE | 1.75x | MEDIUM | Verify layout handles expansion |
| vsync_04688b46 | DE | 1.6x | MEDIUM | Verify layout handles expansion |

## Font Support Issues

### EN

**Missing Fonts**: Roboto, Inter, Open Sans
**Severity**: MEDIUM
**Recommendation**: Install: Roboto, Inter, Open Sans

### ES

**Missing Fonts**: Roboto, Inter, Open Sans
**Severity**: MEDIUM
**Recommendation**: Install: Roboto, Inter, Open Sans

### FR

**Missing Fonts**: Roboto, Inter, Open Sans
**Severity**: MEDIUM
**Recommendation**: Install: Roboto, Inter, Open Sans

### DE

**Missing Fonts**: Roboto, Inter, Open Sans
**Severity**: MEDIUM
**Recommendation**: Install: Roboto, Inter, Open Sans

### IT

**Missing Fonts**: Roboto, Inter, Open Sans
**Severity**: MEDIUM
**Recommendation**: Install: Roboto, Inter, Open Sans

### PT

**Missing Fonts**: Roboto, Inter, Open Sans
**Severity**: MEDIUM
**Recommendation**: Install: Roboto, Inter, Open Sans

### JA

**Missing Fonts**: Noto Sans JP, Noto Sans CJK JP, Source Han Sans JP
**Severity**: HIGH
**Recommendation**: Install: Noto Sans JP, Noto Sans CJK JP, Source Han Sans JP

### KO

**Missing Fonts**: Noto Sans KR, Noto Sans CJK KR, Source Han Sans KR
**Severity**: HIGH
**Recommendation**: Install: Noto Sans KR, Noto Sans CJK KR, Source Han Sans KR

### ZH

**Missing Fonts**: Noto Sans SC, Noto Sans CJK SC, Source Han Sans SC
**Severity**: HIGH
**Recommendation**: Install: Noto Sans SC, Noto Sans CJK SC, Source Han Sans SC

### ZH-TW

**Missing Fonts**: Noto Sans TC, Noto Sans CJK TC, Source Han Sans TC
**Severity**: MEDIUM
**Recommendation**: Install: Noto Sans TC, Noto Sans CJK TC, Source Han Sans TC

### AR

**Missing Fonts**: Noto Sans Arabic, Amiri, Tahoma
**Severity**: MEDIUM
**Recommendation**: Install: Noto Sans Arabic, Amiri, Tahoma

### HE

**Missing Fonts**: Noto Sans Hebrew, David, Arial Hebrew
**Severity**: MEDIUM
**Recommendation**: Install: Noto Sans Hebrew, David, Arial Hebrew

### RU

**Missing Fonts**: Roboto, Noto Sans, PT Sans
**Severity**: MEDIUM
**Recommendation**: Install: Roboto, Noto Sans, PT Sans

### TH

**Missing Fonts**: Noto Sans Thai, Tahoma
**Severity**: MEDIUM
**Recommendation**: Install: Noto Sans Thai, Tahoma

## Audit Metadata

```json
{
  "source_directories": [
    "C:\\Users\\HP1\\kaiju-guardians\\src\\kaiju_guardians\\ui",
    "C:\\Users\\HP1\\kaiju-guardians\\src\\kaiju_guardians\\gameplay\\tutorial",
    "C:\\Users\\HP1\\kaiju-guardians\\src\\kaiju_guardians\\characters\\ui",
    "C:\\Users\\HP1\\kaiju-guardians\\src\\kaiju_guardians\\combat"
  ],
  "target_languages": [
    "en",
    "es",
    "fr",
    "de",
    "ja"
  ],
  "localization_path": "C:\\Users\\HP1\\kaiju-guardians\\assets\\data\\localization"
}
```